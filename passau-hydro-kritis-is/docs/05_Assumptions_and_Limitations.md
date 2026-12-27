# 05 — Assumptions, limitations and review changes

> Teaching prototype. **Not for operational use.** Official warnings come from HND Bayern.

## 1. Re-checked on 27 December 2026

[HND Bayern, Passau / Donau](https://www.hnd.bayern.de/pegel/donau_bis_passau/passau-10091008): Meldestufen 700 / 740 / 770 / 850 cm confirmed; peak of 4 June 2024 is 998 cm. HND lists 3 June 2013 as **1,290 cm** (this project uses 1,289 cm).

Not re-checked: the Inn and Ilz thresholds and levels, mean water values and impact-mark texts.

## 2. Assumptions

| Assumption | Comment |
|---|---|
| Warn / critical / fail levels per asset | Own estimates, not engineering data |
| Catchments (`population_exposed`) | Overlap: one resident depends on several assets. Totals are **exposure points, not people** (they exceed Passau's population) |
| Dependency weights | Expert-style guesses; validate with Stadtwerke and THW |
| Confluence allowance (+8 to +50 cm) | Not a hydraulic model. The gauge already contains backwater at its location, so this may double count. Without it the mean unprotected risk is 0.453 instead of 0.476 (spring), 0.818 instead of 0.836 (2024) and 0.980 instead of 0.981 (2013) |
| Protection effect (62% / 34%) and inventory | Assumed |
| Event log | Synthetic, 16 cases |

## 3. Changes in this review

1. **Official alerts now use the measured gauge.** Before, the allowance was added first, so 765 cm was reported as Meldestufe 3 although the threshold is 770 cm. Flood marks, shipping limit and *Katastrophenfall* advice were affected too.
2. **The optimizer now optimises the risk model itself.** Before, it maximised a separate utility score and called the result exact. For the 2013 level it missed a better plan (mean risk 0.874 instead of 0.902).
3. **"Residents protected" was removed.** 58,985 "protected residents" is more than the city's population.
4. **A second baseline** (highest direct risk first) was added, because alphabetical order is easy to beat.
5. **Live sync** used the live Donau level together with leftover flood values for Inn and Ilz. It now uses mean water for those two.
6. Malformed API input returns HTTP 400 instead of dropping the connection.
