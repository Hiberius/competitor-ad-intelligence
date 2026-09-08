# Where the data comes from, and what it cannot tell you

## Public sources

| Source | Covers | Access |
|---|---|---|
| Meta Ad Library | Every active ad on Facebook and Instagram, with a documented API for the political and issue categories and a public search interface for the rest | https://www.facebook.com/ads/library and the Ad Library API |
| Google Ads Transparency Center | Verified advertisers on Search, Display and YouTube | https://adstransparency.google.com |
| TikTok Creative Center | Top-performing ads by market and industry, with the platform's own engagement signals | https://ads.tiktok.com/business/creativecenter |
| LinkedIn Ads Library | Ads run by a company page in the last year | https://www.linkedin.com/ad-library |

Use the official APIs where they exist, and the public interfaces where they do not, at
a rate a human could plausibly produce. Read the terms of service of each source before
building anything automated on top of it: they differ, they change, and the consequence
of ignoring them lands on your account rather than on your script.

This skill deliberately ships **no collection code**. It is about what to do with a
corpus once you have one, by whatever means your terms allow.

## What the sources give you

- Creative: image or video, headline, body, sometimes the landing URL
- First seen and last seen dates
- The countries where the ad ran
- The advertiser identity, and for verified advertisers a verification status
- On Meta, for some categories: impressions ranges, spend ranges, demographics

## What they do not give you, ever

- **Spend**, outside the political and issue categories on Meta
- **Impressions**, same limitation
- **Performance**: CTR, conversion rate, cost per result
- **Reliable start dates for a rotated creative.** A re-upload resets the clock. This is
  the reason lineage grouping exists.
- **Anything about ads that already stopped**, unless you archived them yourself. This is
  the strongest argument for keeping your own archive: the historical series is the part
  nobody can buy back later.

## Archive, do not query

The corpus is the asset, not the query. Two consequences:

- **Store what you saw, with dates.** An ad that disappears should be marked ended, not
  deleted. Deleting it destroys the longevity series for that lineage, which is the
  highest-weight signal in the score.
- **Store the creative file, not the URL.** Ad image URLs expire. A library of dead links
  is a library of nothing.

## Reading creatives at scale

Display and video ads carry their message inside the image, so a text-only corpus is
blind to most of what a competitor is saying. Extracting the on-image text (including
right-to-left scripts, where naive extraction reverses the string) turns image ads into
searchable, comparable records.

The angle taxonomy this skill uses:

**offer, urgency, question, prize, curiosity, social proof, how-to, fear, novelty**

Nine categories is a deliberate choice: enough to be actionable in a creative brief,
few enough that two people classify the same ad the same way. `adscore.py gaps` uses a
keyword first pass to triage a corpus quickly; treat every low-confidence call as
unclassified and review it, because a wrong angle label produces a confidently wrong
gap analysis.

## The output that changes what you do

```bash
python3 scripts/adscore.py gaps competitors.csv --mine mine.csv
```

Angles working for competitors and absent from your own account. Not "here are their
ads", but "here is the thing you are not testing". That is the only competitor-analysis
output that reliably survives contact with a media plan.
