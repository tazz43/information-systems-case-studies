# 05 — Assumptions, limitations and review changes

> Teaching prototype. **Not for operational use.** Official warnings come from HND Bayern.

## 1. Re-checked on 27 and 29 December 2026

[HND Bayern, Passau / Donau](https://www.hnd.bayern.de/pegel/donau_bis_passau/passau-10091008): Meldestufen 700 / 740 / 770 / 850 cm confirmed; peak of 4 June 2024 is 998 cm. 3 June 2013 is 1,290 cm.

[HND Bayern, Inn at Marienbrücke](https://www.hnd.bayern.de/pegel/donau_bis_passau/passau-marienbruecke-18009000/statistik): Meldestufen 540 / 600 / 680 / 750 cm confirmed; peak of 3 June 2013 is 1,030 cm. The [LfU report on the 2013 flood](https://files.hnd.bayern.de/berichte/Junihochwasser2013_2014-02-26_2.pdf) gives 1,020 cm.

[HND Bayern, Ilz at Kalteneck](https://www.hnd.bayern.de/pegel/donau_bis_passau/kalteneck-17406005/statistik): Meldestufen 280 / 300 / 320 / 380 cm confirmed. The 2013 peak is **not published** there. It is not among the five highest levels (the fifth is 395 cm), so this project uses 395 cm as an upper limit.

Not re-checked: the June 2024 levels of Inn (about 700 cm) and Ilz (335 cm), mean water values and impact-mark texts.

## 2. Assumptions

| Assumption | Comment |
|---|---|
| Warn / critical / fail levels per asset | Own estimates, not engineering data |
| Catchments (`population_exposed`) | Overlap: one resident depends on several assets. Totals are **exposure points, not people** (they exceed Passau's population) |
| Dependency weights | Expert-style guesses; validate with Stadtwerke and THW |
| Confluence allowance (+8 to +50 cm) | Not a hydraulic model. The gauge already contains backwater at its location, so this may double count. Without it the mean unprotected risk is 0.453 instead of 0.476 (spring), 0.818 instead of 0.836 (2024) and 0.998 instead of 0.999 (2013) |
| Protection effect (62% / 34%) and inventory | Assumed |
| Event log | Synthetic, 16 cases |

## 3. Changes in this review

1. **Official alerts now use the measured gauge.** Before, the allowance was added first, so 765 cm was reported as Meldestufe 3 although the threshold is 770 cm. Flood marks, shipping limit and *Katastrophenfall* advice were affected too.
2. **The optimizer now optimises the risk model itself.** Before, it maximised a separate utility score and called the result exact. For the 2013 levels used at the time it missed a better plan (mean risk 0.874 instead of 0.902).
3. **"Residents protected" was removed.** 58,985 "protected residents" is more than the city's population.
4. **A second baseline** (highest direct risk first) was added, because alphabetical order is easy to beat.
5. **Live sync** used the live Donau level together with leftover flood values for Inn and Ilz. It now uses mean water for those two.
6. Malformed API input returns HTTP 400 instead of dropping the connection.

### 29 December 2026

7. **The 2013 levels were wrong.** The Inn was entered as 890 cm instead of 1,030 cm and the Ilz as 410 cm. With the corrected levels the best plan cuts weighted risk by 12.0% instead of 13.2%. The conclusion is the same.
8. **A third and stronger baseline** (most important asset first) was added. It matches the optimizer at the 2024 level, so the 34.9% must not be presented as the achievement of the algorithm.
