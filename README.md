# Competitor Ad Intelligence

**An Agent Skill for ranking competitors' ads without spend data. Nobody publishes what a
competitor spent, so this scores the signals a losing ad cannot fake: longevity, variant
count, geographic spread, advertiser velocity and recency. Plus the lineage grouping that
makes longevity honest.**

[![License: MIT](https://img.shields.io/badge/License-MIT-2ea44f.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)
![Zero dependencies](https://img.shields.io/badge/dependencies-0-6E56CF)

```bash
npx skills add Hiberius/competitor-ad-intelligence
```

---

## Every spend number you have seen is estimated

Not the Meta Ad Library, not the Google Ads Transparency Center, not the paid tools. So
score what is actually observable:

```
score = 0.35·longevity + 0.25·variants + 0.20·geo + 0.10·velocity + 0.10·recency
```

Nobody keeps paying for an ad that loses money, and nobody produces twelve versions of a
loser. Those two facts carry 60% of the weight.

## Group re-uploads first, or the ranking is wrong

```bash
python3 scripts/adscore.py lineage creatives.csv --out grouped.csv
```
```
9 creatives -> 7 lineages (2 re-uploads collapsed)
Longevity measured before this step would have understated the survivors.
```

Before grouping, the top creative in the sample corpus scores 78.1. After grouping, a
different advertiser takes the top spot at 84.4, because their three "separate" ads were
one concept that had been running for 99 days. An advertiser who rotates creatives on a
schedule looks like someone running short tests, and is not.

```bash
python3 scripts/adscore.py score grouped.csv --top 5
```
```
SCORE  ADVERTISER           HEADLINE                                    DAYS  VAR  GEO  STAGE
 84.4  SolarFast            Pannelli solari a costo zero                  99    3    5  battle-tested
 78.1  CasaVerde            Come funziona davvero il fotovoltaico        183    1    6  battle-tested
 46.3  VecchioSole          Preventivo gratis                             88    1    1  battle-tested
 38.9  SolarFast            Ultimi giorni per l incentivo                 20    1    2  gaining traction
 31.1  EnergiaPlus          Hai gia controllato la tua bolletta?          11    1    1  new test
```

## The output that changes a media plan

```bash
python3 scripts/adscore.py gaps competitors.csv --mine mine.csv
```
```
ANGLE            THEIRS    SHARE     OURS    SHARE     GAP
how-to                1      33%        0       0%     +33%
offer                 2      67%        2      67%      +0%
urgency               0       0%        1      33%     -33%

Working for them, absent from your account: how-to
```

Not "here are their ads". "Here is the thing you are not testing."

## Documentation

- [`SKILL.md`](SKILL.md) — the skill itself, what the agent reads
- [`references/winner-score.md`](references/winner-score.md) — every signal, its weight, its saturation point, the stage thresholds, and how to retune for short-cycle verticals
- [`references/sources-and-limits.md`](references/sources-and-limits.md) — the four public ad libraries, what each gives you, and the five things none of them will ever tell you

## Collection is out of scope

No scraping code ships here. Use each platform's official API where one exists and its
public interface where one does not, and read the terms of service first. This skill is
about what to do with a corpus once you have one.

## License

MIT. No network calls, no telemetry, no dependencies.
