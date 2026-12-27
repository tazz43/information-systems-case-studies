# 03 — Models & Method

Three deterministic **fluid-flow** models, run per match, driven by the parameter register. "Fluid" means that fans are treated as a continuous quantity: the models describe average behaviour and do not simulate individual fans.
Running every match with the same code in Python and JavaScript is what lets the dashboard recompute live.

## 1. Seats (closed form)

For each match `m`:

- No-shows `N = capacity × noshow_base × day-type multiplier × demand-tier multiplier`
- Listed seats `= N × listing rate`; resold `= listed × resale probability` (demand is at least twice supply, so listings, not buyers, are the constraint)
- Empty seats `= N − resold`; attendance `= capacity − empty`
- Club fee revenue `= resold × average ticket price × 15%` (the system fee is **not** counted: its recipient is not public)

*Day-type multipliers* (midweek ×1.4, Friday night ×1.1, others ×1.0) and the *highest-demand* multiplier (×0.7) are plausible-direction assumptions.

## 2. Gates (per-minute fluid queue)

- Arrivals over the 90 minutes before kick-off follow a **Beta(4, 2)** profile (peak about 22 minutes before kick-off); a share `s` of fans (nudges) arrives `Δ` minutes earlier.
- Entry capacity per minute `= entry points × entry rate / 60 × balance efficiency`. The rate is below the 660 persons/hour/entry-point limit (S4).
- Each minute: `queue ← max(0, queue + arrivals − capacity)`. A fan arriving in minute `k` waits `(queue + arrivals/2) / capacity`.
- Outputs: mean and 90th-percentile wait, and **late entrants**: fans whose wait exceeds the time left before kick-off.

Levers: **balance efficiency** (live guidance spreads fans across entry points) and **nudge share** (spreads load over time).

## 3. Half-time kiosks (fluid queue with balking)

Per 1,000 attending fans, on a 0.1-minute grid over the 15-minute break (S5):

- Buyers `= 1,000 × p_buy`, arriving with an exponentially decaying profile from minute 0.5 until `15 − walk-back time`.
- **Walk-up stage**: service rate `positions / service time`. A buyer sees the virtual wait `queue / rate` and **gives up** with probability `LogNormalCDF(wait; median patience, σ)`, or with certainty if they could not be served before the deadline.
- **Pick-up stage** (mobile orders): the same dynamics with its own, faster positions; mobile baskets carry an assumed uplift.
- Outputs: share of buyers lost, mean wait, waiting minutes, gross sales.

Gross sales scale with attendance (including recovered seats), so the seat lever feeds the half-time model.

## 4. Season value

`club value = booking-fee uplift + club net share × gross concession uplift`. Gate levers carry no direct revenue; they are reported as **fan-hours saved** and **late entries avoided**.
The headline is **club value**, not gross sales, because gross concession sales are not profit.

## 5. Scenarios, attribution, sensitivity and uncertainty

- **Scenarios:** conservative / base / ambitious set the five lever parameters to their low / base / high values; everything else stays at base.
- **Lever attribution:** each lever alone against As-Is, plus all together (the gap is the interaction).
- **Tornado:** every assumed parameter moved to its low then high value, one at a time.
- **Monte Carlo:** 3,000 runs, every assumed parameter drawn from a triangular(low, high, base) distribution, rank correlation (Spearman) with club value. A lever cannot be drawn worse than its baseline. *Consequence:* the value is positive in every run by construction, so only its **size** is informative.
- **Break-even curves:** lost sales versus mobile adoption; empty seats versus listing rate; and the walk-up capacity that would match the mobile scenario.

## 6. Calibration (stated plainly)

Two baseline capacities were **tuned to plausible levels**, because nothing public pins them down:
`gates_n = 190` so that today's late-entry share is about 10%, and `pos_per_1000 = 15` so that about a quarter of half-time sales are lost today. Both carry wide ranges and appear in the tornado.
They are calibrated to *plausibility*, not to measured data.

## 7. Validation

| Check | Result |
|---|---|
| Fluid half-time model vs. a **stochastic simulation** (400 replications of one 1,000-fan sector: arrival times drawn from the same profile, exponential service times, individual patience) | Lost share **23.5% vs 21.2%**; walk-up wait **2.8 vs 2.5 min**. The fluid model is mildly pessimistic. |
| SQL season totals vs. Python | Equal to €1 for every scenario (the build fails otherwise) |
| JavaScript port vs. Python, base and perturbed assumptions | Relative difference about 1e-15 |
| Data-quality checks in SQL | 0 violations on 5 checks |

**Limits of the fluid approach:** it ignores randomness within one match, differences between sectors and the geometry of the stadium. It is an *explanatory* model for comparing levers and ranking assumptions, not a forecasting tool for a specific match.
