# 05 — Sources, Assumption Register & Limitations

This document separates **what is sourced**, **what is assumed**, and **what the project can and cannot claim**.
If you present this project, this is the page to know best.

---

## 1. Framing correction: what question does this project actually answer?

- Munich Airport already takes part in A-CDM and publishes annual A-CDM KPI reports (see Sources). So the "As-Is" in this
  project is **not** "Munich without A-CDM". It is a **counterfactual low-discipline turnaround**: what happens on flights where
  the TOBT is not kept current and the TSAT slot is lost.
- The question is therefore marginal: *"How much EU 261 exposure depends on TOBT discipline, and how many minutes must
  better discipline recover to matter?"* It is **not** "what is the value of introducing A-CDM at Munich".
- The data are **synthetic**. The model can show *how the exposure behaves* (a step function with a break-even). It cannot show
  *how large the real effect is* at Munich.

---

## 2. Sources actually used

| # | Source | Used for | What was verified |
|---|---|---|---|
| S1 | EUROCONTROL, *CODA Digest – Annual Report 2023* — <https://www.eurocontrol.int/sites/default/files/2024-12/eurocontrol-coda-digest-annual-report-2023.pdf> | Network reality check | Avg delay per flight 17.5 min; arrival avg 16.1 min; reactionary delay 46% of delay minutes; departure punctuality (within 15 min) 67.9% |
| S2 | Munich Airport, *German A-CDM Harmonisation Annual KPI Report 2025* — <https://www.munich-airport.com/_b/0000000000000043130519bb6a983155/acdm-ger-kpi-jahresbericht-2025en.pdf> | KPI definitions; context | TOBT timeliness score is 100% at a ≥10-min difference and falls linearly to 0% at ≤5 min; TSAT stability counted from TOBT − 40 min; ATFM slot tolerance usually CTOT −5/+10 min; all German A-CDM airports ≥90% ASAT quality in 2025 |
| S3 | Munich Airport, *Annual KPI Report 2024* — <https://www.munich-airport.de/_b/0000000000000034512578bb689c3d6f/acdm-ger-kpi-jahresbericht-2024-en.pdf> | KPI definitions | ASAT within TSAT ±5 min; AORT, EDIT, CTOT quality definitions |
| S4 | CJEU, *Case-law summary on Regulation 261/2004* — <https://curia.europa.eu/jcms/upload/docs/application/pdf/2019-05/qd-04-17-650-en-n.pdf> | EU 261 rules | 3-hour arrival-delay rule (*Sturgeon* C-402/07); arrival = first door opens (*Germanwings* C-452/13); delay due to extraordinary circumstances is subtracted before the 3 h test (*Pešková* C-315/15); technical defects usually not extraordinary (*van der Lans* C-257/14) but hidden manufacturing defects can be (*Siewert* C-394/14); distance = great-circle (*Bossen* C-559/16) |
| S5 | Regulation (EC) 261/2004 Art. 7, retained UK text — <https://www.legislation.gov.uk/eur/2004/261/article/7> | Band structure | Three distance bands; 50% reduction in re-routing cases (Art. 7(2)). **This is the UK-retained version (amounts in £).** |

**Not verified:** the EU original text of Art. 7(1) on EUR-Lex (the fetch was blocked). The euro amounts and the
"intra-EU >1,500 km → €400" rule are implemented from the regulation as commonly published; **they still need checking on EUR-Lex.**

**Important gap:** the headline TOBT/TSAT compliance percentages in Munich's KPI reports are in charts that could not be extracted as
text. Nothing in this project claims a Munich compliance rate. Transcribing those charts is the first step in §5.

---

## 3. Assumption register

| ID | Assumption | Value / treatment | Status | Where tested |
|---|---|---|---|---|
| A1 | Re-sequencing penalty *P* when TOBT is missed | 15 / 20 / 25 min (scenarios); Triangular(10, 30; 20) in Monte Carlo | **Assumed** — no source | Scenario table; Monte Carlo |
| A2 | Fraction *r* of that penalty A-CDM discipline recovers | 50% / 75% / 100%; Uniform(50%, 100%) in Monte Carlo | **Assumed** — no source | Scenario table; Monte Carlo |
| A3 | Benefit applies only to flights that missed TOBT | Recovery = 0 if TOBT was on time | Modelling choice | `analyze_turnarounds.py` |
| A4 | "TOBT missed" is binary | Real KPI is a scored 0–100% timeliness measure (S2) | **Simplified** | — |
| A5 | Connecting pax "at risk" if arrival delay ≥ 45 min | Fixed threshold | **Assumed proxy** — real minimum connection times vary by airport pair | Reported only as indicative |
| A6 | Codes 81 and 89 are fully extraordinary | `extraordinary_min` = turnaround delay | **Simplified** — in law this is decided case by case | Delay minutes are subtracted before the 3 h test (S4) |
| A7 | The 20-flight wave | Invented, hand-built | **Synthetic**; mean arrival delay 96.5 min = 6.0× the 2023 network average (S1) | Banner in dashboard; Monte Carlo noise |
| A8 | Every passenger claims and is entitled | Exposure = statutory *maximum*, passengers × tier | **Upper bound**, not expected cash cost: ignores claim rates, ineligible tickets, and airline defences | Stated in all outputs |
| A9 | Delay noise | N(0, 8 min) on every arrival delay in Monte Carlo | **Assumed** | Tests the "flights were placed at the cliff" critique |
| A10 | EU 261 tiers and the 3 h threshold | €250 / €400 / €600; ≥180 min | **Sourced** (S4, S5; see caveat above) | Distances cross-checked against great-circle (all 20 flights consistent) |

---

## 4. Limitations (what a sceptical reviewer will say — and the answer)

1. **"The data are made up."** Yes — they are labelled as such in the README, dashboard and JSON. The Monte Carlo run and the break-even curve exist so the conclusions do not rest on the exact rows. The break-even logic holds for any wave where flights sit close to the cliff.
2. **"The saving is just your assumption."** Partly, and the model now says so. v1 hard-coded each flight's saved minutes. v2 derives recovery from *P* and *r* and reports the result as a **range** (base case saves €601,100 and still leaves one flight liable; Monte Carlo median €410,300, 80% interval €189,600–€601,100).
3. **"Where does the 20-minute penalty come from?"** It is an assumption (A1). The honest next step is to estimate it from real data (see §5).
4. **"Munich already has A-CDM."** Correct (§1). The project models *marginal discipline*, not adoption.
5. **"Exposure is not cost."** Correct (A8). Also, no implementation or operating costs are modelled, so this is **not a full business case**, only an exposure analysis.
6. **"Who benefits?"** Compensation is owed by the *operating air carrier*, while the TOBT updates are made by ground handlers and the TSAT is computed by FMG. That misalignment of who pays versus who acts is a governance question this project raises but does not quantify. (The Regulation also contains a right of redress for the carrier against third parties; verify Art. 13 before relying on it.)
7. **Causation.** In the data, every liable flight missed its TOBT and no on-time flight exceeded 3 h (SQL query Q3). That is a property of how the wave was built, **not** evidence that missed TOBTs cause 3-hour delays.
8. **One wave, one morning, 20 flights.** No seasonality, no weather, no day-of-week effects, no de-icing.

---

## 5. Roadmap: turning this into research-grade work

1. **Transcribe the real Munich KPIs** from the charts in S2/S3 (TOBT timeliness, TSAT stability, ASAT quality, slot adherence). Replace the binary A4 with a distribution.
2. **Estimate *P* from data.** Find flight-level or aggregate departure-delay data that separates flights with and without a missed readiness window (candidate sources to investigate — not verified: EUROCONTROL performance and CODA data, airport KPI reports). Replace the assumed range in A1 with an estimated one.
3. **Replace the synthetic wave** with a sample drawn from real delay-cause distributions, then re-run the unchanged model (the code reads any CSV with the same columns).
4. **Add the cost side:** implementation and operating cost of tighter TOBT discipline, so a net benefit can be computed.
5. **Model the incentive problem** (finding 6) with a simple payoff table for airline, handler and FMG.
6. **Write it up** as a short design-science case study: problem, artefact (model + dashboard), evaluation (sensitivity, break-even), limitations.
