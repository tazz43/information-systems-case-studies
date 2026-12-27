# 03 — Sources, assumptions and limitations

## 1. Sources (checked 27 December 2026)

| Source | Used for |
|---|---|
| Deutsche Bahn, *Passenger rights: legal regulations*, <https://int.bahn.de/en/booking-information/passenger-rights/legal-regulations> | 25% from 60 min, 50% from 120 min, €4 minimum, flat sums for season tickets |
| Regulation (EU) 2021/782 | Force majeure exemption. That strikes by the railway's own staff are not exempt was not re-checked |

## 2. Assumptions

| Assumption | Base (range) | Comment |
|---|---|---|
| All 16 connections: delays, buffers, passengers, fares | CSV | **Synthetic** |
| Passengers on the connecting train | 150 (80–250) | **Decides the result.** Measurable from occupancy data |
| Knock-on factor | 1.3 (1.0–1.6) | Extra delay passed to later trains |
| Hold limit | 15 min | Policy choice; the dashboard slider changes it |
| Every eligible passenger claims | 100% | Refund figures are the legal maximum |

## 3. Limitations

1. One connecting train per inbound train; no track conflicts, crew hours or later connections.
2. A held passenger is assumed to arrive late by exactly the hold time.
3. System and operating costs are not modelled.
4. Next step for real evidence: replace the synthetic connections with recorded delay data and test the rule on past days.
