# Passau flood control

An end-to-end **Information Systems (Wirtschaftsinformatik)** architecture built for **Passau, Germany (Dreiflüssestadt)**—where the **Donau**, **Inn**, and **Ilz** converge. The system fuses official Bavarian/Federal hydrological thresholds with **KRITIS cascading dependency modeling**, **BPMN process mining & conformance checking**, and **exact constrained emergency resource optimization** in a zero-dependency Python + SQLite + Interactive Web Cockpit stack.

---

## 1. Real-World Problem & IS Research Motivation

Passau faces recurring compound river-confluence floods (notably **June 2013: 1,290 cm** and **June 2024 Pfingsthochwasser: 998 cm** at Pegel Passau/Donau). Municipal crisis response involves three classic **Information Systems** challenges:

1. **Multi-Source Hydrological & Spatial Fragmentation:** Individual river gauges (`Donau`, `Inn`, `Ilz`) do not show how localized inundations cascade across power substations, bridges, hospitals, and university campuses.
2. **Process Governance & Bottleneck Opacity:** Emergency workflows across `HND Bayern`, `ILS Passau`, `SÄE Krisenstab`, `Feuerwehr`, `Bauhof`, and `THW` suffer from handoff delays, rework, and out-of-sequence actions under acute time pressure.
3. **Scarce Resource Allocation Under Constraints:** Mobile *Dammbalken* flood walls, THW high-capacity pumps, sandbag pallets, and response crews must be dispatched to maximize downstream KRITIS protection—not on a first-come basis.

---

## 2. Information Systems Dossier (`docs/`)

Formal **Wirtschaftsinformatik / Information Systems** modeling and governance deliverables are documented under `docs/`:
- [`docs/01_DSR_Executive_Case_Study.md`](docs/01_DSR_Executive_Case_Study.md) — Design Science Research (Hevner et al.) cycles, Passau stakeholder RACI governance matrix, and academic scope.
- [`docs/02_Enterprise_Architecture_and_Data_Model.md`](docs/02_Enterprise_Architecture_and_Data_Model.md) — TOGAF-aligned 4-layer Enterprise Architecture, conceptual Entity-Relationship Diagram (`erDiagram`), and `BayKatSG` / `BSI-KritisV` / `EU 2007/60/EC` / `DSGVO` compliance mapping.
- [`docs/03_BPMN_AsIs_vs_ToBe_Process_Redesign.md`](docs/03_BPMN_AsIs_vs_ToBe_Process_Redesign.md) — As-Is bottleneck diagnosis (synthetic log) vs. To-Be IS-enabled parallel BPMN redesign.
- [`docs/04_Decision_Model_and_ROI_Evaluation.md`](docs/04_Decision_Model_and_ROI_Evaluation.md) — Multi-Criteria Decision Analysis (MCDA) formulation, 4-scenario empirical benchmark table, and phased Bavarian rollout roadmap.

---

## 3. System Architecture

```text
+-------------------------------------------------------------------+
|               Web Decision Cockpit (HTML5/CSS3/ES6)               |
|  1. Spatial Twin (SVG Geo)  2. KRITIS Cascade  3. DFG Process Map |
|  4. Dispatch Optimizer      5. Executive Lagebericht & Audit Log  |
+---------------------------------+---------------------------------+
                                  | HTTP REST API (ThreadingHTTPServer)
+---------------------------------v---------------------------------+
|                     Core Information Systems Engines              |
|  - hydrology.py      : HND Meldestufen + confluence allowance  |
|  - kritis_graph.py   : 16 Geo-Assets + 3-Hop Cascade Propagation  |
|  - process_mining.py : DFG Discovery, Variants, BPMN Conformance  |
|  - optimizer.py      : Exact Resource Dispatch (cascade-aware)  |
|  - reporting.py      : Automated Markdown/JSON Lagebericht        |
+---------------------------------+---------------------------------+
                                  |
+---------------------------------v---------------------------------+
|           Data & Integration Layer (SQLite + REST Adapter)        |
|  - passau_leitstand.sqlite3 (9 normalized tables + audit_runs)    |
|  - PEGELONLINE WSV REST v2 Adapter (Station UUID 9f12c405-...)    |
+-------------------------------------------------------------------+
```

---

## 3. Data Provenance & Academic Integrity

- **Public Reference Data (`data/passau_reference_data.json`):**
  - **Passau / Donau:** WSV Station `10091008`, UUID `9f12c405-35ac-4d90-9b7b-023be355867e`, River km `2226.7`, MW `490 cm`, official HND Meldestufen (`700 / 740 / 770 / 850 cm`), HSW shipping suspension (`780 cm`), LfU flood impact marks (`630, 725, 800, 900 cm`), and historical peaks (`2013-06-03: 1,290 cm`, `2024-06-04: 998 cm`).
  - **Passau Marienbrücke / Inn:** Official HND Meldestufen (`540 / 600 / 680 / 750 cm`) and June 2024 peak (`~700 cm`).
  - **Kalteneck / Ilz:** Official HND Meldestufen (`280 / 300 / 320 / 380 cm`).
  - **Passau KRITIS Nodes:** Real Passau geographic coordinates for Altstadt/Ortspitze, Universität Passau, Klinikum Passau, Hauptbahnhof, Kraftwerk Kachlet, Kraftwerk Ingling, Schanzlbrücke, Luitpoldbrücke, Marienbrücke, Innstadt, Ilzstadt, Hafengelände Racklau, Fritz-Schäffer-Promenade, and Obere Donaulände.
- **Calibrated Benchmark / Synthetic Data (`data/synthetic_ils_event_log.json`):**
  - Hourly curve shapes around historical peaks and the 16-case ILS/SÄE crisis-response BPMN event log are **explicitly synthetic benchmark datasets** calibrated to official Bavarian HND/ILS/THW operational stages for reproducible process-mining evaluation.

---

## 4. Key Results (Model Outputs)

Running the calibrated **Pfingsthochwasser 2024 (`Donau 998 cm`, `Inn 700 cm`, `Ilz 335 cm`)** benchmark produces:
- **Official alert state:** Meldestufen, flood marks and the shipping limit use the **measured** gauge reading only: `998 cm` triggers all 9 marks and Meldestufe 4. The asset-risk model adds an assumed confluence allowance (`+27 cm`) that never touches the official levels.
- **KRITIS Cascade Analysis:** Identifies indirect risk propagation from `Umspannwerk St. Nikola`, `Schanzlbrücke`, and `Marienbrücke` onto elevated facilities such as `Klinikum Passau` and `Passau Hauptbahnhof`.
- **Dispatch optimization:** the exact plan cuts importance-weighted network risk by **34.9%** (alphabetical order 13.0%, highest risk first 8.3%). A simple rule, **most important asset first, finds the same plan** here and comes close in the other floods (32.1% against 34.6% in spring, 11.2% against 12.0% in 2013). Agreeing on priorities matters more than the algorithm. Mean risk falls from `0.836` to `0.642` (**-23.3%**) with `800 m` barriers, `18` pumps, `180` sandbag pallets and `18` crews. Asset thresholds, catchments and dependency weights are assumptions, so these are model results, not a forecast.
- **Process Mining Audit (16 cases, 12 variants):** Discovers `62.5%` structural BPMN conformance, `90.4%` mean fitness, `12` SLA breaches, and quantifies `Sandbag_Logistics_Trigger` (`117.0 min` median wait vs. `110 min` SLA) as the top automation bottleneck.

- **Assumptions:** [`docs/05_Assumptions_and_Limitations.md`](docs/05_Assumptions_and_Limitations.md) lists what is public data, what is assumed, and what changed in the last review.

> **Teaching prototype, not for operational use.** Official warnings: HND Bayern.

---

## 5. Quickstart (Zero Third-Party Dependencies)

Requires **Python 3.9+** (standard library only).

```bash
# 1. Run full unit & API integration test suite
python3 -m unittest discover -s tests -v

# 2. Run reproducible CLI batch pipeline & generate Markdown Lagebericht
python3 scripts/run_pipeline.py --donau 998 --inn 700 --ilz 335

# 3. Query live PEGELONLINE WSV water level (when network is available)
python3 scripts/fetch_live_pegel.py

# 4. Launch interactive Web Cockpit & REST API (http://127.0.0.1:8765)
python3 scripts/run_server.py --port 8765
```

