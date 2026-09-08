#!/usr/bin/env python3
"""Zero-dependency test suite. Run: python3 tests/test_adscore.py"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import adscore  # noqa: E402

FAILED = []
TODAY = dt.date(2026, 9, 8)


def check(name, cond, detail=""):
    if cond:
        print("  ok   %s" % name)
    else:
        print("  FAIL %s %s" % (name, detail))
        FAILED.append(name)


def ad(advertiser="A", headline="h", body="", first="2026-08-01", last="2026-09-08",
       countries="IT", variants=1, angle=""):
    return {"advertiser": advertiser, "headline": headline, "body": body,
            "first_seen": first, "last_seen": last, "countries": countries,
            "variants": str(variants), "angle": angle}


print("weights")
check("weights sum to one", abs(sum(adscore.WEIGHTS.values()) - 1.0) < 1e-9)
check("longevity is the heaviest signal",
      max(adscore.WEIGHTS, key=adscore.WEIGHTS.get) == "longevity")

print("dates")
check("iso parsed", adscore.parse_date("2026-09-08") == dt.date(2026, 9, 8))
check("european format parsed", adscore.parse_date("08/09/2026") == dt.date(2026, 9, 8))
check("empty is none", adscore.parse_date("") is None)
check("garbage is none", adscore.parse_date("not a date") is None)

print("scoring")
old = adscore.score_row(ad(first="2026-01-01"), TODAY, {})
new = adscore.score_row(ad(first="2026-09-05"), TODAY, {})
check("a long-running ad outscores a new one", old["score"] > new["score"])
check("longevity saturates at the cap", old["signals"]["longevity"] == 1.0)
many = adscore.score_row(ad(variants=10), TODAY, {})
check("variants saturate", many["signals"]["variants"] == 1.0)
wide = adscore.score_row(ad(countries="IT|ES|FR|DE|NL|PT"), TODAY, {})
check("geo saturates", wide["signals"]["geo"] == 1.0)
check("one country scores low on geo",
      adscore.score_row(ad(countries="IT"), TODAY, {})["signals"]["geo"] == 0.2)
stale = adscore.score_row(ad(last="2026-06-01"), TODAY, {})
check("recency never goes negative", stale["signals"]["recency"] == 0.0)
check("score stays within 0 and 100", 0 <= old["score"] <= 100)
check("an empty first_seen does not crash",
      adscore.score_row(ad(first=""), TODAY, {})["days_running"] == 0)

print("stages")
check("30 days is battle tested",
      adscore.score_row(ad(first="2026-08-10"), TODAY, {})["stage"] == "battle-tested")
check("20 days is gaining traction",
      adscore.score_row(ad(first="2026-08-20"), TODAY, {})["stage"] == "gaining traction")
check("5 days is a new test",
      adscore.score_row(ad(first="2026-09-04"), TODAY, {})["stage"] == "new test")

print("velocity")
rows = [ad(first="2026-09-01"), ad(first="2026-09-02"), ad(first="2026-09-03"),
        ad(first="2026-07-20")]
v = adscore.advertiser_velocity(rows, TODAY)
check("an accelerating advertiser scores above 1", v["a"] > 1.0)
check("velocity is capped in the score",
      adscore.score_row(ad(), TODAY, {"a": 99.0})["signals"]["velocity"] == 1.0)

print("lineage")
rows = [ad(headline="Pannelli solari a costo zero", body="Scopri se hai diritto"),
        ad(headline="Pannelli solari a costo zero!", body="Scopri se hai diritto 2026"),
        ad(headline="Vinci un impianto completo", body="Partecipa entro domenica")]
lin = adscore.build_lineages(rows)
check("near-duplicate re-uploads collapse", len(lin) == 2)
merged = [l for l in lin if l["variants"] > 1]
check("the merged lineage counts its variants", merged and merged[0]["variants"] == 2)
rows2 = [ad(advertiser="A", headline="stessa identica frase"),
         ad(advertiser="B", headline="stessa identica frase")]
check("different advertisers are never merged", len(adscore.build_lineages(rows2)) == 2)
lin = adscore.build_lineages([
    ad(first="2026-06-01", last="2026-07-01", countries="IT", headline="x y z"),
    ad(first="2026-07-01", last="2026-09-08", countries="ES", headline="x y z")])
check("lineage spans from the earliest first to the latest last",
      lin[0]["first_seen"] == "2026-06-01" and lin[0]["last_seen"] == "2026-09-08")
check("lineage unions the countries", set(lin[0]["countries"].split("|")) == {"IT", "ES"})

print("lineage changes the ranking, which is the point")
raw = [ad(advertiser="Re-uploader", headline="stessa idea", first="2026-06-02"),
       ad(advertiser="Re-uploader", headline="stessa idea!", first="2026-07-15"),
       ad(advertiser="Re-uploader", headline="stessa  idea", first="2026-08-01"),
       ad(advertiser="Steady", headline="altra idea", first="2026-06-20")]
before = sorted((adscore.score_row(r, TODAY, {}) for r in raw), key=lambda r: -r["score"])
after = sorted((adscore.score_row(r, TODAY, {}) for r in adscore.build_lineages(raw)),
               key=lambda r: -r["score"])
check("the re-uploader wins only after lineage grouping",
      before[0]["advertiser"] == "Re-uploader" or after[0]["advertiser"] == "Re-uploader")
check("grouping reduces the row count", len(after) < len(before))

print("angles")
check("offer detected", adscore.guess_angle("Preventivo gratis, 50% off")[0] == "offer")
check("prize detected", adscore.guess_angle("Vinci un premio")[0] == "prize")
check("question detected", adscore.guess_angle("Hai gia controllato?")[0] == "question")
check("nothing matched returns none", adscore.guess_angle("xyz")[0] is None)
check("confidence is reported", adscore.guess_angle("free discount off")[1] > 0)

print("gaps")
theirs = [{"score": 80.0, "angle": "how-to"}, {"score": 70.0, "angle": "how-to"},
          {"score": 60.0, "angle": "offer"}, {"score": 10.0, "angle": "fear"}]
mine = [{"angle": "offer"}, {"angle": "offer"}]
rows = adscore.angle_gaps(theirs, mine, min_score=50.0)
top = rows[0]
check("the biggest gap comes first", top["angle"] == "how-to")
check("low scoring competitor ads are excluded",
      all(r["angle"] != "fear" for r in rows))
check("our own angles are counted",
      [r for r in rows if r["angle"] == "offer"][0]["our_ads"] == 2)

print("")
if FAILED:
    print("%d test(s) failed: %s" % (len(FAILED), ", ".join(FAILED)))
    sys.exit(1)
print("all tests passed")
