# The Winner Score

## Why a score and not a spend estimate

No public source publishes what a competitor spent on a creative. Not the Meta Ad
Library, not the Google Ads Transparency Center, not the paid tools. Every spend figure
you have ever seen in a competitor-intelligence product is a model output presented as a
measurement.

So do not estimate spend. Score the signals that are actually observable and that a
losing ad cannot fake for long.

## The five signals

| Signal | Weight | Reasoning | Saturates at |
|---|---|---|---|
| Longevity | 35% | Nobody keeps paying for an ad that loses money. Days running is the strongest public proxy for performance there is. | 90 days |
| Creative variants in the same lineage | 25% | You do not produce twelve versions of a loser. Variant count is a direct read on how much the advertiser believes in the concept. | 8 variants |
| Geographic spread | 20% | Winners get rolled out from one market to the next. A creative in six countries has already survived a review nobody publishes. | 5 countries |
| Advertiser velocity | 10% | New creatives in the last 30 days versus the 30 before. An accelerating advertiser is scaling budget. | 2x |
| Recency | 10% | Still live today, not last year's champion. Decays linearly over 30 days after the last sighting. | live today |

```
score = 0.35·longevity + 0.25·variants + 0.20·geo + 0.10·velocity + 0.10·recency
```

Each signal is normalised to 0-1 against its saturation point, so a creative running for
two years does not drown out everything else. Saturation, not linearity, is what keeps
the ranking readable.

## Stages

| Stage | Days running | What it means |
|---|---|---|
| Battle-tested | 30+ | Survived long enough that copying the concept is low risk |
| Gaining traction | 14-29 | Promising, worth watching, too early to build a campaign on |
| New test | under 14 | The competitor does not know if it works either |

Stage is more useful than score when deciding **what to copy**: a battle-tested ad at
score 60 is a safer bet than a new test at 75.

## Lineage grouping is not optional

Longevity is a lie without it.

An advertiser who re-uploads the same creative every fourteen days, because the account
is fragile or because they rotate creatives on a schedule, looks like three short tests.
They are running one concept that has survived six weeks. Group by advertiser and text
similarity before scoring, and the ranking changes: in the sample data shipped with this
skill, the top creative changes identity once lineages are built.

The grouping is deliberately conservative:

- **Never across advertisers.** Two companies running the same headline are competing,
  not iterating.
- **Token-set Jaccard on a normalised fingerprint**, threshold 0.72. Punctuation removed,
  digits collapsed to `#`, tokens deduplicated and sorted. That catches "costo zero" and
  "costo zero!" and "costo 0" and keeps two genuinely different offers apart.
- **Raise the threshold** on a corpus with formulaic copy, where many distinct ads share
  most of their words. Lower it on a corpus of long body text.

## Reading a score honestly

- The score is a **shortlist**, not a measurement. It ranks what deserves ten minutes of
  your attention out of two thousand creatives.
- Compare within a vertical and a market. A 60 in insurance and a 60 in fashion are not
  the same thing.
- A high score on a single-country creative usually means longevity alone. Check the
  signal breakdown before concluding anything.
- A brand-new advertiser scores badly by construction. That is correct: you cannot yet
  tell whether their creative works.
- The score says nothing about whether the concept fits **your** offer. It says the
  competitor kept paying for it.

## Tuning the weights

The weights are a starting point derived from lead-gen and direct-response campaigns.
Two adjustments worth making:

- **Short-cycle verticals** (events, seasonal offers, ticketing): lower longevity to 25%
  and raise recency to 20%. A 90-day-old ad means less when the whole cycle is 30 days.
- **Markets with few advertisers**: geographic spread stops discriminating. Drop it to
  10% and move the weight to variants.

Change them in `references/winner-score.md` and in `scripts/adscore.py` together, and
write down why. A weight nobody can explain becomes a number nobody trusts.
