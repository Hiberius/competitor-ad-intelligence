#!/usr/bin/env python3
"""adscore - rank competitor ads without spend data.

No public source publishes what a competitor spent on a creative. Every tool that
shows you a spend number is estimating one. So stop trying to measure spend and
measure the things that are observable and correlate with it: how long an ad has been
running, how many variants of it exist, how many countries it runs in, whether the
advertiser is accelerating, and whether it is still live.

  adscore.py lineage  creatives.csv --out grouped.csv   group re-uploads first
  adscore.py score    grouped.csv --top 20
  adscore.py gaps     grouped.csv --mine mine.csv

Pure standard library, Python 3.8+. No network, no dependencies.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
from collections import Counter, defaultdict

# Weights. They sum to 1.0 and the reasoning for each is in
# references/winner-score.md; change them there and here together.
WEIGHTS = {
    "longevity": 0.35,   # nobody keeps paying for an ad that loses money
    "variants": 0.25,    # you do not produce twelve versions of a loser
    "geo": 0.20,         # winners get rolled out from one market to the next
    "velocity": 0.10,    # an accelerating advertiser is scaling budget
    "recency": 0.10,     # still live today, not last year's champion
}

# Saturation points: the value at which a signal is already maximally convincing.
LONGEVITY_FULL_DAYS = 90
VARIANTS_FULL = 8
GEO_FULL = 5
VELOCITY_FULL = 2.0        # twice as many new ads as the previous period
RECENCY_DECAY_DAYS = 30

STAGE_BATTLE_TESTED = 30
STAGE_TRACTION = 14


def parse_date(value):
    value = (value or "").strip()
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%Y-%m-%dT%H:%M:%S"):
        try:
            return dt.datetime.strptime(value[:len(fmt) + 2].strip(), fmt).date()
        except ValueError:
            continue
    return None


def clamp(value, lo=0.0, hi=1.0):
    return max(lo, min(hi, value))


# --------------------------------------------------------------------------
# lineage: group re-uploads before measuring longevity
# --------------------------------------------------------------------------

WORD = re.compile(r"[^\w\s]", re.UNICODE)


def fingerprint(text):
    """Normalise ad text enough that a re-upload with a changed emoji collapses onto
    the original, and not so much that two different offers collide."""
    t = WORD.sub(" ", (text or "").lower())
    t = re.sub(r"\d+", "#", t)
    return " ".join(sorted(set(t.split())))


def similarity(a, b):
    """Jaccard over the fingerprint tokens. Cheap, deterministic, and good enough to
    catch the re-upload case, which is what breaks longevity."""
    sa, sb = set(a.split()), set(b.split())
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def build_lineages(rows, threshold=0.72):
    """Group creatives by advertiser and text similarity.

    Longevity is a lie without this step. An advertiser who re-uploads the same
    creative every 14 days looks like someone running three short tests, when they are
    actually running one ad that has survived six weeks.
    """
    by_advertiser = defaultdict(list)
    for r in rows:
        by_advertiser[(r.get("advertiser") or "").strip().lower()].append(r)

    lineages = []
    for advertiser, group in by_advertiser.items():
        buckets = []
        for r in group:
            fp = fingerprint("%s %s" % (r.get("headline", ""), r.get("body", "")))
            placed = False
            for b in buckets:
                if similarity(fp, b["fingerprint"]) >= threshold:
                    b["rows"].append(r)
                    placed = True
                    break
            if not placed:
                buckets.append({"fingerprint": fp, "rows": [r]})
        for i, b in enumerate(buckets):
            firsts = [d for d in (parse_date(x.get("first_seen")) for x in b["rows"]) if d]
            lasts = [d for d in (parse_date(x.get("last_seen")) for x in b["rows"]) if d]
            countries = set()
            for x in b["rows"]:
                countries.update(c.strip().upper()
                                 for c in (x.get("countries") or "").split("|") if c.strip())
            lineages.append({
                "lineage_id": "%s-%02d" % ((advertiser or "unknown")[:18].replace(" ", "_"), i + 1),
                "advertiser": b["rows"][0].get("advertiser", ""),
                "headline": b["rows"][0].get("headline", ""),
                "variants": len(b["rows"]),
                "first_seen": min(firsts).isoformat() if firsts else "",
                "last_seen": max(lasts).isoformat() if lasts else "",
                "countries": "|".join(sorted(countries)),
                "angle": b["rows"][0].get("angle", ""),
            })
    return lineages


# --------------------------------------------------------------------------
# scoring
# --------------------------------------------------------------------------

def score_row(row, today, velocity_by_advertiser):
    first = parse_date(row.get("first_seen"))
    last = parse_date(row.get("last_seen")) or today
    days_running = (last - first).days + 1 if first else 0
    days_since = (today - last).days

    countries = [c for c in (row.get("countries") or "").split("|") if c.strip()]
    variants = int(row.get("variants") or 1)
    velocity = velocity_by_advertiser.get((row.get("advertiser") or "").strip().lower(), 1.0)

    signals = {
        "longevity": clamp(days_running / LONGEVITY_FULL_DAYS),
        "variants": clamp(variants / VARIANTS_FULL),
        "geo": clamp(len(countries) / GEO_FULL),
        "velocity": clamp(velocity / VELOCITY_FULL),
        "recency": clamp(1 - days_since / RECENCY_DECAY_DAYS),
    }
    total = sum(signals[k] * WEIGHTS[k] for k in WEIGHTS)

    stage = ("battle-tested" if days_running >= STAGE_BATTLE_TESTED
             else "gaining traction" if days_running >= STAGE_TRACTION
             else "new test")

    return {
        "advertiser": row.get("advertiser", ""),
        "headline": (row.get("headline") or "")[:60],
        "angle": row.get("angle", ""),
        "days_running": days_running,
        "variants": variants,
        "countries": len(countries),
        "days_since_seen": days_since,
        "stage": stage,
        "score": round(total * 100, 1),
        "signals": {k: round(v, 3) for k, v in signals.items()},
    }


def advertiser_velocity(rows, today, window=30):
    """New creatives in the last window versus the window before it."""
    recent, previous = Counter(), Counter()
    for r in rows:
        first = parse_date(r.get("first_seen"))
        if not first:
            continue
        age = (today - first).days
        key = (r.get("advertiser") or "").strip().lower()
        if age <= window:
            recent[key] += 1
        elif age <= window * 2:
            previous[key] += 1
    out = {}
    for advertiser in set(recent) | set(previous):
        before = previous.get(advertiser, 0)
        now = recent.get(advertiser, 0)
        out[advertiser] = (now / before) if before else (2.0 if now else 1.0)
    return out


# --------------------------------------------------------------------------
# angle gaps
# --------------------------------------------------------------------------

ANGLES = ["offer", "urgency", "question", "prize", "curiosity",
          "social proof", "how-to", "fear", "novelty"]

ANGLE_HINTS = {
    "offer": ["free", "gratis", "discount", "%", "off", "sconto", "offre", "deal", "save"],
    "urgency": ["today", "now", "last", "ends", "hurry", "oggi", "subito", "ultimi", "limited"],
    "question": ["?", "do you", "are you", "hai", "sei", "avez", "vous"],
    "prize": ["win", "prize", "giveaway", "vinci", "premio", "gagnez"],
    "curiosity": ["secret", "nobody", "this is why", "segreto", "nessuno", "pourquoi"],
    "social proof": ["reviews", "customers", "trusted", "join", "clienti", "recensioni", "avis"],
    "how-to": ["how to", "guide", "steps", "come", "guida", "comment"],
    "fear": ["mistake", "risk", "avoid", "warning", "errore", "rischio", "attention"],
    "novelty": ["new", "introducing", "finally", "nuovo", "nouveau", "first"],
}


def guess_angle(text):
    """A keyword first pass, not a classifier. It exists so a corpus can be triaged
    quickly; every low-confidence call needs a human or a vision model."""
    t = (text or "").lower()
    hits = [(angle, sum(1 for k in keys if k in t)) for angle, keys in ANGLE_HINTS.items()]
    hits = [h for h in hits if h[1] > 0]
    if not hits:
        return None, 0.0
    hits.sort(key=lambda x: -x[1])
    top, n = hits[0]
    confidence = clamp(n / 3.0)
    if len(hits) > 1 and hits[1][1] == n:
        confidence *= 0.5
    return top, round(confidence, 2)


def angle_gaps(competitor_scored, mine, min_score=50.0):
    """Which angles are working for competitors and missing from your own mix."""
    winners = [r for r in competitor_scored if r["score"] >= min_score]
    theirs = Counter((r.get("angle") or "unclassified").lower() for r in winners)
    ours = Counter((r.get("angle") or "unclassified").lower() for r in mine)
    total_theirs = sum(theirs.values()) or 1
    total_ours = sum(ours.values()) or 1
    rows = []
    for angle in sorted(set(theirs) | set(ours)):
        their_share = theirs[angle] / total_theirs
        our_share = ours[angle] / total_ours
        rows.append({
            "angle": angle,
            "their_winners": theirs[angle],
            "their_share": round(their_share, 3),
            "our_ads": ours[angle],
            "our_share": round(our_share, 3),
            "gap": round(their_share - our_share, 3),
        })
    rows.sort(key=lambda r: -r["gap"])
    return rows


# --------------------------------------------------------------------------
# cli
# --------------------------------------------------------------------------

def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return [{(k or "").strip(): (v or "").strip() for k, v in r.items()}
                for r in csv.DictReader(fh)]


def write_csv(path, rows):
    if not rows:
        open(path, "w").close()
        return
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def today_from(args):
    return parse_date(args.today) if getattr(args, "today", None) else dt.date.today()


def cmd_lineage(args):
    rows = read_csv(args.source)
    lineages = build_lineages(rows, args.threshold)
    collapsed = len(rows) - len(lineages)
    print("%d creatives -> %d lineages (%d re-uploads collapsed)"
          % (len(rows), len(lineages), collapsed))
    if collapsed:
        print("Longevity measured before this step would have understated the survivors.")
    if args.out:
        write_csv(args.out, lineages)
        print("written to %s" % args.out)
    return 0


def cmd_score(args):
    rows = read_csv(args.source)
    today = today_from(args)
    velocity = advertiser_velocity(rows, today)
    scored = sorted((score_row(r, today, velocity) for r in rows),
                    key=lambda r: -r["score"])[:args.top]
    if args.json:
        print(json.dumps(scored, indent=2))
        return 0
    print("%5s  %-20s %-42s %5s %4s %4s  %s"
          % ("SCORE", "ADVERTISER", "HEADLINE", "DAYS", "VAR", "GEO", "STAGE"))
    for r in scored:
        print("%5.1f  %-20s %-42s %5d %4d %4d  %s"
              % (r["score"], r["advertiser"][:20], r["headline"][:42],
                 r["days_running"], r["variants"], r["countries"], r["stage"]))
    print("\nScore is a shortlist, not a measurement. No public source publishes spend;")
    print("these are the observable signals that correlate with it.")
    return 0


def cmd_gaps(args):
    today = today_from(args)
    competitor = read_csv(args.source)
    velocity = advertiser_velocity(competitor, today)
    scored = [score_row(r, today, velocity) for r in competitor]
    for s, r in zip(scored, competitor):
        s["angle"] = r.get("angle") or (guess_angle("%s %s" % (r.get("headline", ""),
                                                              r.get("body", "")))[0] or "")
    mine = read_csv(args.mine) if args.mine else []
    rows = angle_gaps(scored, mine, args.min_score)
    print("%-14s %8s %8s %8s %8s %7s" % ("ANGLE", "THEIRS", "SHARE", "OURS", "SHARE", "GAP"))
    for r in rows:
        print("%-14s %8d %7.0f%% %8d %7.0f%% %+7.0f%%"
              % (r["angle"], r["their_winners"], r["their_share"] * 100,
                 r["our_ads"], r["our_share"] * 100, r["gap"] * 100))
    missing = [r["angle"] for r in rows if r["gap"] > 0.10 and r["our_ads"] == 0]
    if missing:
        print("\nWorking for them, absent from your account: %s" % ", ".join(missing))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="adscore", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd")

    l = sub.add_parser("lineage", help="group re-uploads before measuring longevity")
    l.add_argument("source")
    l.add_argument("--threshold", type=float, default=0.72)
    l.add_argument("--out")
    l.set_defaults(func=cmd_lineage)

    s = sub.add_parser("score", help="rank creatives by Winner Score")
    s.add_argument("source")
    s.add_argument("--top", type=int, default=20)
    s.add_argument("--today", help="YYYY-MM-DD, for reproducible output")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_score)

    g = sub.add_parser("gaps", help="angles working for them and missing from your mix")
    g.add_argument("source")
    g.add_argument("--mine", help="CSV of your own live ads")
    g.add_argument("--min-score", type=float, default=50.0)
    g.add_argument("--today")
    g.set_defaults(func=cmd_gaps)

    args = p.parse_args(argv)
    if not getattr(args, "func", None):
        p.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
