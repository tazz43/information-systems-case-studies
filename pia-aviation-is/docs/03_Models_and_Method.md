# 03 - Models and Method

Three analyses, each chosen so its answer can be checked.

## 1. Availability from aircraft-days

For each quarter, the average number of grounded aircraft is the sum of grounding days inside the quarter divided by days in the quarter. Rules applied first: duplicates dropped (G05), the inverted PA-009 date repaired (G03), open rows closed at the as-of date 31 Dec 2024 (G07), and **regulatory rows excluded**, because an EU ban restricts routes rather than grounding a tail.

Availability by year (34 tails): **85.5% (2022), 86.7% (2023), 93.9% (2024)**. Peak simultaneous groundings: 12 counting every row, 8 counting physical groundings only.

## 2. Do groundings explain cancellations?

The earlier docs tell this story: groundings cause cancellations. The data can test it over the 12 quarters.

- Spearman rank correlation between average grounded aircraft and cancellation rate: **rho = 0.43**, permutation p = **0.167** (20,000 shuffles, n = 12). Pearson r-squared is 0.07.
- Cancellations step from about 4% (2022) to 12-17% (2023) and back to 1-3% (2024). Groundings do not step.
- 2023 Q3: 2.6 aircraft grounded, 16.5% cancelled. 2024 Q4: 2.6 aircraft grounded, 1.3% cancelled.

**Reading.** The logs cannot explain the 2023 plateau. That is a finding about the information system: cancellations have no reason code (doc 01, recommendation 2). It is not evidence that groundings do not matter; n = 12 is small and the delay log is a 0.4% sample of cancellations.

## 3. The 2026 bridge: a mechanism, not a target

Start from the 2024 underlying result (-4.6bn, sourced S3). Add three levers. Constants come from the data:

- Revenue per available aircraft-day: 2024 revenue PKR 239.7bn over 11,684 available aircraft-days = **PKR 20.5M**.
- C-check days per year (maintenance log): **308**.
- Technical and spare-parts grounding days per year (grounding log, 2022-24 average): **897**.

| Lever | Formula | Base |
|---|---|---:|
| Leased A320s (n = 5) | n x (in-service share x size factor x revenue per aircraft-day x 365 x contribution margin - lease cost) | +0.7bn |
| Predictive MRO (cut = 30%) | cut x (C-check days + epsilon x addressable days) x revenue per aircraft-day x margin - running cost | +1.1bn |
| EU/UK routes | sourced Rs40bn/yr revenue estimate (S5) x net recovery share x contribution | +5.6bn |

Eight inputs are assumptions with no source (`data/parameters.csv`, status ASSUMED, each with low/base/high). Three are sourced (baseline, the Rs40bn estimate, the exchange rate). The report never calls an assumption a finding.

**Uncertainty.** Monte Carlo (5,000 triangular draws, seed 2026): median **+2.8bn**, 80% range **+0.4 to +5.4bn**, 93.5% of runs above zero, none above +10bn. Corners: conservative -6.8bn, optimistic +17.2bn. A one-at-a-time tornado ranks the route recovery share first (swing 5.6bn), then contribution margin (4.1bn).

**Ceiling.** With every assumption at its favourable end and every lever at its maximum, the result is **+18.0bn**; with 100% route recovery, +26.0bn. Reaching +50bn from routes alone would need 377% of the lost revenue. The +50bn target cannot come from these three levers.

**Why v1 reached +50.** Its coefficients summed to +49.9 and implied PKR 6.6bn profit (about US$23.6m, a 69% margin) per leased A320, 1.27x the revenue of the fleet-average aircraft; 25.5bn revenue from +5 load-factor points (the data imply 13.4bn); and 6.5bn maintenance savings against a C-check cost pool of 0.88bn a year.

## 4. Validation

| Check | Result |
|---|---|
| Load factor recomputed from RPK/ASK, all 12 quarters | pass |
| Domestic + international = flights, all 12 quarters | pass |
| Delay CSV vs source PDF (99 rows), grounding costs vs PDF (40 rows, 8,818M) | pass |
| SQL layer vs Python (availability, maintenance, delays, footing, base model) | 61 of 61 |
| Dashboard JS model vs Python base case | 2.8147 vs 2.81 (rounding only) |
| Dashboard presets reproduce Python conservative and optimistic corners | -6.8 and +17.2 |

## 5. What the model does not do

No cost side beyond the contribution margin; no demand or yield response; no fuel or FX path; no tax; 2026 is a single year with a flat operating environment. The leasing lever is the least determined: its sign flips inside the assumed range.
