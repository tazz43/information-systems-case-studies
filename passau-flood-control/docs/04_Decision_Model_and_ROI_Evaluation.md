# 04 — Decision Model, Multi-Scenario Evaluation & Municipal ROI

## 1. Multi-Criteria Decision Analysis (MCDA) Formulation

During a compound flood, Passau's emergency leadership must allocate scarce assets across 13 protectable urban/KRITIS sectors (`I`). Rather than using a black-box heuristic, **Dreiflüsse-Leitstand** frames resource allocation as a transparent **0–1 Multi-Resource Knapsack Problem**:

- **Decision Variable:** $x_i \in \{0, 1\}$ indicating whether sector $i$ receives its full mobile flood-protection package.
- **Objective (minimise importance-weighted risk after cascades):**
  $$\min \sum_{a \in A} W_a \cdot R_a(x), \quad W_a = W_a^{\text{tier}} \cdot \left(0.4 + \frac{P_a}{10{,}000}\right)$$
  where $R_a(x)$ is the total risk of asset $a$ after plan $x$ has reduced direct exposure and stress has spread through the dependency network, $W_a^{\text{tier}} \in \{1.0, 1.35\}$ and $P_a$ is the asset's catchment. Because the cascade makes the objective non-additive, every feasible plan that cannot be extended is scored with the full cascade model (at most a few thousand plans).
- **Subject to Municipal Capacity Constraints:**
  $$\sum_{i} b_i x_i \le B_{\text{barrier}}, \quad \sum_{i} p_i x_i \le B_{\text{pump}}, \quad \sum_{i} s_i x_i \le B_{\text{sandbag}}, \quad \sum_{i} c_i x_i \le B_{\text{crew}}$$

---

## 2. Four-Scenario Evaluation (Model Outputs)

Standard inventory: `800 m` mobile barriers, `18` THW pumps, `180` sandbag pallets, `18` crews. The alert level uses the measured gauges only.

| Scenario | Donau / Inn / Ilz | Alert | Critical / high assets | Mean risk: unprotected | alphabetical | highest risk first | most important first | **optimized** | Weighted risk cut (objective) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Normal water** | `490 / 335 / 145 cm` | MS 0 | `0 / 0` | `0.000` | `0.000` | `0.000` | `0.000` | `0.000` | – |
| **Spring surge** | `765 / 610 / 295 cm` | MS 2 | `3 / 4` | `0.476` | `0.324` | `0.335` | `0.367` | `0.328` | **34.6%** (simple rules 18.4 / 17.5 / 32.1%) |
| **June 2024 level** | `998 / 700 / 335 cm` | MS 4 | `12 / 3` | `0.836` | `0.770` | `0.772` | `0.642` | `0.642` | **34.9%** (13.0 / 8.3 / 34.9%) |
| **June 2013 level** | `1,290 / 1,030 / 395 cm` | MS 4 | `16 / 0` | `0.999` | `0.952` | `0.980` | `0.940` | `0.912` | **12.0%** (4.6 / 0.5 / 11.2%) |

The Ilz peak of 2013 is not published by HND; `395 cm` is an upper limit (see `docs/05`). With 250 to 395 cm the optimized cut stays between 11.8% and 12.1%.

### What this shows
1. **Priorities matter more than the algorithm.** "Most important first" uses the same importance weights without any search. It finds the same plan at the 2024 level and gets within 2.5 points in the other two floods. The search adds a small gain and shows how good the simple rule is. The hard part is agreeing on the weights before the flood.
2. **Protecting important sites beats protecting the wettest sites.** At the 2024 level the plan covers the control centre, Schanzlbrücke, St. Nikola substation, Marienbrücke, the university and the main station.
3. **The objective matters.** In the spring surge, alphabetical order gives a slightly lower *unweighted* mean risk (`0.324` against `0.328`), because the optimizer spends resources on important assets instead of many small ones.
4. **Mobile protection has a ceiling.** At the 2013 level even the best plan cuts weighted risk by only 12.0%. In this model that points to permanent protection; it is not an engineering proof.

---

## 3. Municipal Business Value & Implementation Roadmap

| Phase | Horizon | Deliverable | Organizational Value |
|---|---|---|---|
| **Phase 1: Analytical Pilot** | Months 1–2 | Offline historical calibration + SÄE tabletop drills (*Stabsrahmenübung*) | Validates KRITIS dependency weights with Stadtwerke & THW; zero disruption to live ILS ops. |
| **Phase 2: Live Telemetry & Bauhof Integration** | Months 3–4 | Automated `PEGELONLINE` + `HND Bayern` polling + MS2 Bauhof pre-alerting | Cuts sandbag mobilization latency before MS3 crest arrival. |
| **Phase 3: Bavarian Multi-Municipality Rollout** | Months 5–8 | Parameterized gauge/KRITIS profiles for Deggendorf, Vilshofen, Regensburg | Shared open-standards Danube corridor DSS under Bavarian *Katastrophenschutz*. |
