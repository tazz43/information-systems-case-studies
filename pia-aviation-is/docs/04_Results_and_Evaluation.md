# 04 - Results and Evaluation

## 1. What the data show (2022-2024)

| Dimension | 2022 Q1 | 2023 peak | 2024 Q4 |
|---|---:|---:|---:|
| Flights per quarter | 4,500 | 5,000 | 6,000 |
| Load factor | 68% | 75% | 80% |
| On-time | 60% | 70% | 85% |
| Cancellation rate | 4.4% | 16.5% (Q3) | 1.3% |
| Avg turnaround (min) | 60 | 54 | 45 |

Annual aircraft availability: 85.5%, 86.7%, 93.9%. Revenue grew from 178.5bn to 239.7bn (+34.3%). The operations table is internally consistent.

Grounding cost by reason after the audit (PKR M): regulatory (EASA) 5,095; technical 1,453; fuel shortage 1,240; spare parts 259; bird strike 71. Total 8,118M. Technical faults make up 58.6% of the 99 logged delay events and 87.9% of their cost; this is a **sample share**: the log holds 1.6% of reported delay hours.

## 2. What the data cannot show

- **Why cancellations spiked in 2023.** Not explained by groundings (rho 0.43, p 0.17).
- **What maintenance costs.** The event log (PKR 1.09bn a year) is a different pool from the P&L line (15-25bn); it covers 1.7% to 8.6% of it.
- **A reliable unit cost.** The P&L cost lines do not foot.

## 3. The 2026 bridge

| | Conservative | Base | Optimistic |
|---|---:|---:|---:|
| 2024 underlying | -4.6 | -4.6 | -4.6 |
| Leased A320s | -4.3 | +0.7 | +7.6 |
| Predictive MRO | +0.2 | +1.1 | +2.2 |
| EU/UK routes | +2.0 | +5.6 | +12.0 |
| **2026 net (PKR bn)** | **-6.8** | **+2.8** | **+17.2** |

Monte Carlo median +2.8bn, 80% range +0.4 to +5.4bn. The PKR 50bn target is outside every case.

**External benchmark.** PIA's first-half 2025 net profit was Rs6.8bn (pre-tax 11.5bn, S5), helped by the debt carve-out cutting finance cost from Rs79bn to Rs10bn (S3). Doubling the pre-tax figure gives +23bn, an unreliable annualisation because seasonality is unknown. The 2024 baseline of -4.6bn is therefore stale for 2026, and the lever sizes here are the more useful output than the level.

## 4. Forecast against the sale outcome

| Item | Business Case (Aug 2025) | Outcome |
|---|---|---|
| Sale value | PKR 100-150bn | Rs135bn for 75% (reserve 100bn; S6); implies 180bn for 100% (S9) |
| Completion | by Dec 2025 | auction 23 Dec 2025; management handover 29-30 Jun 2026 (S10) |
| State stake kept | 20% | 25% (S8) |
| Cash to the state | read as the sale value | about Rs10.1bn cash; the rest is reinvested in the airline (S7) |
| 2026 net profit | PKR 50bn | not yet reported |

The value and timing forecasts held. The fiscal reading did not: only about 7.5% of the headline price reaches the state as cash. An IS point follows: a "sale value" figure needs its cash and reinvestment split labelled, or the reader draws the wrong conclusion.

## 5. Changes from the uploaded version

| | Uploaded | Now |
|---|---|---|
| Datasets used | 5 of 6 (maintenance omitted) | 6; 294 maintenance events loaded |
| Audit flags | typed by hand | 41 findings from rules |
| De-duplicated grounding cost | 6,918M (27.5% overstatement) | 8,118M (8.6%) |
| 2024 profit cause | debt restructuring | non-cash deferred tax (S3) |
| 2026 projection | coefficients summing to +49.9 | mechanism; base +2.8, ceiling +18.0 |
| Dashboard | numbers hand-copied into the page | generated from the data |
| Privatisation | forecast | forecast compared with the outcome |
