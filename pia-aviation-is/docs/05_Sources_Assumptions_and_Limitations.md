# 05 - Sources, Assumptions and Limitations

## 1. Status of the data

The six modules (`raw_pia/PIA/Data/`) and the two author documents are the author's own compilation. They are labelled *realistic* in the README, which is how this project treats them: illustrative, not PIA records. A match with public figures on a headline item (operating profit 9.3bn, net loss 4.6bn) does not make the other lines real.

## 2. Public sources (`data/sources.csv`)

| ID | Used for |
|---|---|
| S1, S2 | EASA ban imposed 30 Jun 2020, lifted 29 Nov 2024 |
| S3 | Finance Ministry report: 2024 net loss Rs4.6bn; Rs26bn gain is ~Rs30bn non-cash deferred tax; Rs660bn debt moved to a holding company; finance cost Rs79bn to Rs10bn |
| S4 | FY2024 operating profit Rs9.3bn |
| S5 | H1 2025 profit; about Rs40bn a year revenue estimate for the bans |
| S6-S9 | Auction result, state stake and cash, exchange rate (Rs135bn = US$482m) |
| S10 | Management handover June 2026 |
| S11 | UK ban lifted July 2025 |

Not verified: the Business Case cites "(Web ID: 6)" in several places, which cannot be traced; those statements are treated as unsourced. FY2025 and FY2026 results were not available.

## 3. Assumptions (11 inputs in `data/parameters.csv`)

Eight are ASSUMED with low/base/high: contribution margin (0.20/0.30/0.40), A320 size factor (0.45/0.60/0.75), in-service share (0.50/0.70/0.90), lease cost per aircraft (0.5/0.8/1.2 bn a year), MRO epsilon (0.25/0.50/0.75), MRO running cost (0.2/0.3/0.5 bn), net route recovery (0.20/0.40/0.60), route contribution (0.25/0.35/0.50). None has a source. Three are SOURCED: the baseline, the Rs40bn estimate, the exchange rate.

## 4. Limitations

1. The data are illustrative; every conclusion about *PIA* is conditional on that.
2. The grounding-versus-cancellation test has 12 observations and a small, non-random delay log.
3. The 2026 bridge covers three levers over one year. It excludes demand, yield, fuel, FX and tax, and its baseline is the stale 2024 figure.
4. The Rs40bn revenue estimate is gross and the company's own; it is reported for the bans together, and the EU/UK split is not available.
5. The EASA rows in the grounding log are a route restriction; their cost basis is undocumented (28x spread per ban-day).
6. Delay costs with blank cells are lower bounds.
7. Two figures remain unresolved because the sources conflict: post-restructuring debt, and operational aircraft in 2024.

## 5. What this project does not claim

It does not say what PIA's 2026 result is, whether the sale price was right, or that the groundings did not cause the cancellations. It says what the six modules support, where they disagree with each other and with public sources, and how large each lever would have to be.

This is an independent student project. It is not affiliated with PIA, the Privatisation Commission or any bidder.
