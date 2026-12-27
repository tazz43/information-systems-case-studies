# 04 — Exposure Analysis & KPI Evaluation (v2)

> **Scope:** this is an *exposure and sensitivity analysis* on a **synthetic** wave. It is not a full business case: implementation
> and operating costs are not modelled, and exposure is the statutory maximum (all passengers claim), not an expected cash cost.
> Read doc 05 first.

All figures are produced by `analyze_turnarounds.py` and reproduced independently by the SQL queries (`build_db.py` fails if they disagree).

## 1. What changed from v1

| | v1 | v2 |
|---|---|---|
| Source of the "saving" | Hand-typed `acdm_sim_saved_min` column | Derived: R = P × r on missed-TOBT flights only |
| Result shown | One number (€672,300 saved) | Three scenarios, a break-even, and a Monte Carlo range |
| EU 261 rules | "Exempt" = all-or-nothing; no intra-EU band | Extraordinary minutes subtracted (C-315/15); intra-EU > 1,500 km → €400 |
| Data claim | "Calibrated" | **Synthetic**; checked against EUROCONTROL network average |
| Distances | Trusted | Cross-checked against great-circle |
| Independent check | None | SQL layer reproduces the Python results |

## 2. As-Is baseline (synthetic wave)

| Metric | Value |
|---|---:|
| Flights | 20 |
| Missed TOBT updates | 12 (60%) — *invented, not a Munich rate* |
| Mean arrival delay | 96.5 min — **6.0×** the 2023 network average of 16.1 min (S1) |
| Flights ≥ 180 min after exclusions | 7 |
| EU 261 exposure (statutory maximum) | **€672,300** |
| Connecting pax with arrival delay ≥ 45 min (proxy) | 907 |

The wave is a **stress test**, not a typical morning: its delays are six times the network average, so the euro figures
cannot be extrapolated to Munich as a whole.

## 3. Scenario results

| Scenario | P | r | R = P × r | Flights still liable | Exposure after | Saving | Mean delay |
|---|---:|---:|---:|---|---:|---:|---:|
| Conservative | 15 | 50% | 7.5 min | 4 (LH1854, LH1620, LH1982, LH452) | €379,900 | €292,400 (43%) | 92.0 |
| **Base** | 20 | 75% | **15 min** | 1 (LH1982) | **€71,200** | **€601,100 (89%)** | 87.5 |
| Optimistic | 25 | 100% | 25 min | 0 | €0 | €672,300 (100%) | 81.5 |

Connecting passengers at risk (proxy) fall from 907 to 783 in the base case. The improvement is modest because the large
connecting volumes are on long-haul flights that remain far above 45 min late.

## 4. Break-even: the assumption-free result

For each liable flight the minutes needed to get under the cliff are `arrival delay − extraordinary minutes − 179`:

| Flight | Minutes needed | Cumulative recovery needed to clear it |
|---|---:|---:|
| EW1902 | 5 | 5 |
| LH722 | 6 | 6 |
| LH1792 | 7 | 7 |
| LH1620 | 9 | 9 |
| LH452 | 11 | 11 |
| LH1854 | 13 | 13 |
| LH1982 | 16 | **16** |

**16 minutes recovered on every missed-TOBT flight removes all exposure in this wave; recovering fewer than 5 removes none.**
This does not depend on P or r. It is the cleanest finding in the project, and it restates the central idea: the exposure is a
step function, so it falls in jumps, not smoothly.

## 5. Uncertainty: Monte Carlo (10,000 runs, seed 261)

Per-flight penalty ~ Triangular(10, 30; mode 20) min · recovered share ~ Uniform(50%, 100%) · ±8 min noise on every arrival
delay (same noise in As-Is and To-Be).

| | Mean | P10 | Median | P90 |
|---|---:|---:|---:|---:|
| As-Is exposure | €568,136 | €423,900 | €600,300 | €672,300 |
| To-Be exposure | €165,050 | €0 | €143,200 | €350,300 |
| **Saving** | **€403,086** | €189,600 | €410,300 | €601,100 |

On average **71%** of exposure is removed, not 100%; the probability that nothing is left is **16%**. The base-case saving of
€601,100 sits at the *top* of the 80% interval, so the headline of v1 was close to the best case.

## 6. What the SQL layer adds

| Query | Finding |
|---|---|
| Q2 — ranked exposure | LH452 and LH722 (both long-haul, T2S) are 54.6% of exposure; five flights reach 87% |
| Q3 — TOBT missed vs on time | Missed (12 flights): avg arrival delay 146.3 min, 7 over 3 h. On time (8 flights): 21.9 min, none over 3 h. *This is a property of how the synthetic wave was built, not evidence of causation.* |
| Q4 — Pareto | Code 32 (ramp loading) is 38.7% of delay minutes; codes 32+31+41 reach 81.8% |
| Q5 — terminals | T2S €367,200 (2 flights), T2 €261,100 (4), T1 €44,000 (1) |
| Q8 — data quality | 0 violations on 5 integrity checks |

## 7. Pareto of delay causes (turnaround minutes)

| Rank | Code & category | Flights | Minutes | Action the model would support |
|---:|---|---:|---:|---|
| 1 | 32 Ramp loading / baggage | 6 | 559 | Live loading status feeding TOBT |
| 2 | 31 Loadsheet / documents late | 3 | 328 | Electronic loadsheet hand-off |
| 3 | 41 Aircraft technical defect | 2 | 294 | Early TOBT revision so the slot can be released |
| 4 | 89 Airport / ATC pushback | 2 | 163 | Treated as extraordinary; reduced via TSAT adherence |
| 5 | 11 Passenger / check-in | 3 | 63 | Baggage reconciliation cut-off alerts |
| 6 | 81 ATFM en-route capacity | 2 | 37 | Treated as extraordinary |

## 8. Take-aways

1. **Compensation is a step function**, so a small recovery on flights close to the cliff removes a large, non-linear cost.
2. **The benefit depends on two assumptions.** Reported honestly it is a range: €190k–€601k (80% interval), not one number.
3. **Where to act:** the ratio of exposure to minutes needed (doc 03) points to the long-haul flights first.
4. **What would change the conclusion:** real data showing the penalty is much smaller than 10 min, or that the flights do not cluster near the cliff.
