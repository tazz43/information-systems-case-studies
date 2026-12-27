# 04 — Results & Evaluation

All numbers come from `matchday_model.py`, are reproduced independently by the SQL queries, and are recomputed live in the dashboard.
They describe the **17 Bundesliga home matches of 2026/27** under the assumptions in doc 05. Read them as *what the information system is worth if these assumptions hold*.

## 1. Today (As-Is baseline, assumed)

| Metric | Value |
|---|---:|
| Average attendance | 72,863 (no-shows about 2,161 empty seats per match after today's resale) |
| Gate wait (mean / 90th percentile) | 4.1 / 9.3 min |
| Fans entering after kick-off | 9.5% (about 118,000 entries per season) |
| Half-time sales lost to queues | 23.5% |
| Gross concession sales per season | €2.61M |

## 2. Scenario results

| | Conservative | **Base** | Ambitious |
|---|---:|---:|---:|
| Seats recovered per season | 4,529 | **11,323** | 18,117 |
| Empty seats per match | 2,161 → 1,895 | **2,161 → 1,495** | 2,161 → 1,095 |
| Gate wait (min) | 4.1 → 2.0 | **4.1 → 0.6** | 4.1 → 0.4 |
| Half-time sales lost | 23.5% → 12.2% | **23.5% → 4.8%** | 23.5% → 4.8% |
| Gross concession uplift | +€409,009 | **+€747,433** | +€871,096 |
| **Club value** (fees + club share) | €135,713 | **€270,510** | €351,616 |
| Fan-hours saved | 44,133 | **76,164** | 80,000 |

Base-case club value is made of **€83,651** of Zweitmarkt booking fees and **€186,858** of the club's assumed 25% share of concession uplift.

The ambitious case adds little at half-time because a floor of lost sales remains: fans must be back at their seats before the second half, so late arrivals cannot be served whatever the capacity.

## 3. What each lever contributes (base case)

| Lever | Club value | Other effects |
|---|---:|---|
| Mobile pre-order and pick-up | **€179,261** | +€717,046 gross sales |
| Seat listing (Zweitmarkt reminders) | **€89,609** | 11,323 seats resold; slightly more queueing (−4,182 fan-hours) |
| Gate guidance (balance) | €0 direct | 53,232 fan-hours; 118,112 late entries avoided together with nudges |
| Early-arrival nudges | €0 direct | 32,956 fan-hours |
| Interaction between levers | €1,639 | Sum of levers €268,871 vs. €270,510 combined |

Two thirds of the club value comes from the half-time lever. The gate levers create no revenue; their case rests on fan experience.

## 4. Break-even and design questions

- **How much mobile adoption?** Lost half-time sales fall from 23.5% (no adoption) to a minimum of **2.6% at about 40% adoption**, then rise again: at 100% adoption they reach 46.5%, because the pick-up lanes (4 positions per 1,000 fans) become the queue. Adoption of **20%** already brings lost sales under 10%. *The lever needs matching pick-up capacity.*
- **Build kiosks or build the app?** Reaching the base mobile scenario's 4.8% lost-sales rate with walk-up kiosks alone needs **22.9 positions per 1,000 fans instead of 15**, about **589 extra service positions** across the stadium.
- **Listing rate:** every extra 10 percentage points of no-show seats listed recover about 4,500 seats a season, at 90% resale probability.

## 5. Uncertainty (Monte Carlo, 3,000 runs)

| | Median | 80% interval |
|---|---:|---:|
| Club value | **€320,267** | €187,072 – €480,952 |
| Gross concession uplift | €937,173 | €460,210 – €1,463,604 |
| Seats recovered | 11,472 | 5,735 – 19,358 |
| Fan-hours saved | 67,158 | 23,443 – 122,680 |

The sign of the value is positive in every run **by construction** (levers cannot be drawn worse than the baseline), so the informative part is the *size*.

**What moves the answer most** (one-at-a-time swing in base club value of €270,510):

| Assumption | Low → high | Club value |
|---|---|---:|
| Share of fans buying at half-time (`p_buy`) | 0.18 → 0.35 | €146,816 → €465,064 |
| Walk-up service time | 40 → 70 s | €200,796 → €364,208 |
| Walk-up positions per 1,000 fans | 10 → 18 | €364,253 → €212,398 |
| Club share of concession sales | 15% → 35% | €195,766 → €345,253 |
| Listing rate with the system | 40% → 70% | €215,761 → €325,259 |

A faster baseline (shorter service time, more positions) *lowers* the value of the system, because less is left to recover. Rank correlation with club value in the Monte Carlo agrees: `p_buy` 0.58, club share of sales 0.33, service time 0.30, mobile adoption 0.30.
**The two numbers to measure first are the half-time buying rate and the kiosk service capacity: both are in the club's own POS data.**

## 6. What the SQL layer shows

| Query | Finding |
|---|---|
| Q3 — by day type | Weekend matches provide 63.9% of base value (11 matches); the two midweek matches give €18,031 each, vs. €15,702 on average for the 11 weekend matches, because the assumed no-show rate is higher |
| Q4 — by demand tier | The four highest-demand fixtures average 1,572 empty seats today vs. 2,342 for the other thirteen, so they contribute less (€14,534 vs. €16,336 per match) |
| Q5 — ranking | Leverkusen and Freiburg (midweek) rank first at €18,031 each |
| Q7 — fan experience | Gate wait 4.06 → 0.56 min; late entrants 9.5% → 0.0%; half-time sales lost 23.5% → 4.8% |

Per-match differences are small because the levers act on every match in the same way; the model does not claim to predict which opponent will have more no-shows.

## 7. Take-aways

1. The system is worth roughly **a quarter to half a million euros a season to the club**, plus **three quarters of a million euros of extra gross sales** and **tens of thousands of fan-hours**, under stated assumptions.
2. **The half-time lever carries the value and needs pick-up capacity**: adoption beyond about 40% makes things worse unless pick-up lanes grow.
3. **Mobile ordering competes with building kiosks**: it replaces about 589 service positions.
4. The size of the result rests on **a handful of measurable numbers**; the roadmap in doc 05 says how to measure them.
