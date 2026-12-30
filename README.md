<p><a href="#install"><picture><source media="(prefers-reduced-motion: reduce) and (max-width: 767px)" srcset=".github/cover-still-phone.webp"><source media="(prefers-reduced-motion: reduce)" srcset=".github/cover-still.webp"><source media="(max-width: 767px)" srcset=".github/cover-phone.webp"><img src=".github/cover.webp" width="100%" alt="Your rivals’ best ads. A magnifying glass over a wall of ads, on the one that has been running for 99 days."></picture></a></p>

# Competitor ad analysis: spot the ads that work

Nobody publishes what a competitor spends, so this skill looks at what they cannot fake: how long an ad has been running, in how many versions and in how many countries. Your AI agent gives you a ranking, and the ideas you have not tried yet.

<p><picture><source media="(max-width: 767px)" srcset=".github/steps-phone.webp"><img src=".github/steps.webp" width="100%" alt="Three steps: Give it the ads you collected from your competitors. It sees that three of them are the same idea, uploaded again. Time on air, versions and countries make the score."></picture></p>

```bash
npx skills add Hiberius/competitor-ad-intelligence
```

Works with Claude Code, Claude Desktop, Codex, Cursor and any agent that reads a `SKILL.md`. Python 3.8 or later, no dependencies, no network calls, 34 tests, MIT.

## Every spend number you have seen is estimated

Nobody publishes what a competitor spent on an ad, so every figure you see is a guess: in the
Meta Ad Library, in the Google Ads Transparency Center and in the paid tools.

So stop trying to measure spend and score what is actually observable, and what a losing
ad cannot fake for long:

```
score = 0.35·longevity + 0.25·variants + 0.20·geo + 0.10·velocity + 0.10·recency
```

Few companies pay for months for an ad that loses money, or make twelve versions of one.
Those two signals carry 60% of the weight.

## What it does

| Command | What you get |
|---|---|
| `lineage` | Groups re-uploads of the same concept by advertiser and text similarity, so longevity means something |
| `score` | The Winner Score, the five signal values behind it, and a stage: battle-tested, gaining traction, new test |
| `gaps` | Angles working for competitors and absent from your own account |

## How it works inside

<p><picture><source media="(max-width: 767px)" srcset=".github/how-phone.webp"><img src=".github/how.webp" width="100%" alt="Group first, score second. In that order the ranking inverts: ad libraries, your archive, lineage, winner score, stage, shortlist, angle gaps"></picture></p>

## Group re-uploads first, or the ranking is wrong

```bash
python3 scripts/adscore.py lineage templates/competitors.example.csv --out grouped.csv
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
python3 scripts/adscore.py score grouped.csv --top 5 --today 2026-09-08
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
python3 scripts/adscore.py gaps templates/competitors.example.csv \
  --mine templates/mine.example.csv --today 2026-09-08
```
```
ANGLE            THEIRS    SHARE     OURS    SHARE     GAP
how-to                1      50%        0       0%     +50%
offer                 1      50%        2      67%     -17%
urgency               0       0%        1      33%     -33%

Working for them, absent from your account: how-to
```

It names the thing they are testing and you are not.

## Archive, do not query

Mark disappeared ads as **ended**, never delete them: deleting
destroys the longevity series, which is 35% of the score. Store the creative **file**, not
the URL, because ad image URLs expire.

## Collection is out of scope

There is no scraping code here. Use each platform's official API where one exists and its
public interface where one does not, and read the terms of service first. This skill is
about what to do with a corpus once you have one.

## Install

One skill:

```bash
npx skills add Hiberius/competitor-ad-intelligence
```

Or all ten, from inside Claude Code:

```
/plugin marketplace add Hiberius/hiberius-skills
```

## Documentation

- [`SKILL.md`](SKILL.md): the skill itself, what the agent reads
- [`references/winner-score.md`](references/winner-score.md): every signal, its weight, its saturation point, the stage thresholds, how to retune
- [`references/sources-and-limits.md`](references/sources-and-limits.md): the four public ad libraries, what each gives you, and the five things none of them will

## Related skills

- **[cpa-profit-ops](https://github.com/Hiberius/cpa-profit-ops)**: what to do with the budget once you know what to test
- **[incrementality-testing](https://github.com/Hiberius/incrementality-testing)**: how to find out whether the new angle actually worked
- **[ad-comment-moderation](https://github.com/Hiberius/ad-comment-moderation)**: the competitors who show up in your own comments

## Works well with

- [Post generator](https://github.com/Hiberius/instagram-facebook-post-generator) learns your style from your website and keeps making Instagram and Facebook posts
- [CreativeLift AI](https://github.com/Hiberius/creativelift-ai) is a full platform that tests the versions of your ads on your own site

## Who makes this

[Generation L](https://generationl.agency/?utm_source=github&utm_campaign=competitor-ad-intelligence) is a lead generation agency in València, run by Christian Calabrò, in design and marketing since 2009. We draw the ads, build the pages and write the code. We plan, make and buy the campaigns too.

**[Get a proposal](https://generationl.agency/get-a-proposal?utm_source=github&utm_campaign=competitor-ad-intelligence)** or write to [christian@generationl.agency](mailto:christian@generationl.agency). Christian answers.

## Contributing

Issues and pull requests are welcome.

## License

MIT.
