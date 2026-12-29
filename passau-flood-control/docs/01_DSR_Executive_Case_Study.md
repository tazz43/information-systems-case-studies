# 01 — Design Science Research (DSR) Case Study & Stakeholder Governance

## 1. Research Context & Problem Relevance

Passau (*Dreiflüssestadt*, Lower Bavaria) sits at the confluence of the **Donau**, **Inn**, and **Ilz**. Extreme compound floods—such as **June 2013 (1,290 cm Donau, 1,030 cm Inn)** and **June 2024 Pfingsthochwasser (998 cm Donau, ~700 cm Inn)**—expose a classic **Information Systems (Wirtschaftsinformatik)** gap rather than a purely hydrological one:

1. **Fragmented Situational Awareness:** River gauges (`HND Bayern` / `PEGELONLINE WSV`) report water levels separately and do not show indirect **KRITIS** cascading risks (e.g., an elevated hospital losing grid power or ambulance bridge access).
2. **Process-Execution Opacity:** Crisis workflows span multiple autonomous organizations (`ILS Passau`, `SÄE Krisenstab`, `Feuerwehr`, `THW`, `Bauhof`, `Stadtwerke Passau`), creating handoff delays, out-of-sequence closures, and rework under acute time pressure.
3. **Suboptimal Resource Allocation:** Mobile *Dammbalken* flood walls, high-capacity pumps, sandbag pallets, and crews are scarce during rapid surges; first-come dispatching leaves high-centrality infrastructure unprotected.

---

## 2. Design Science Research (DSR) Methodology (Hevner et al., 2004)

This project follows the three-cycle **Design Science Research (DSR)** paradigm:

```mermaid
flowchart LR
    ENV["Environment (Passau)<br/>HND Bayern, ILS, SÄE,<br/>THW, Stadtwerke, KRITIS"] -->|Relevance Cycle:<br/>Thresholds & Ops Pain Points| ART["Design Artifact:<br/>Dreiflüsse-Leitstand IS<br/>(Data + Cascade + BPMN + DSS)"]
    KB["Knowledge Base<br/>Process Mining (DFG/Conformance),<br/>KRITIS Graph Theory, MCDA"] -->|Rigor Cycle:<br/>Formal Models & Metrics| ART
    ART -->|Evaluation:<br/>2013/2024 Benchmarks &<br/>Conformance Audit| ENV
```

| DSR Guideline (Hevner et al.) | Instantiation in Dreiflüsse-Leitstand |
|---|---|
| **1. Design as an Artifact** | Instantiated as an operational Decision Support System (DSS) combining a normalized relational database, KRITIS dependency model, BPMN conformance miner, and resource dispatch optimizer. |
| **2. Problem Relevance** | Grounded in Passau's real HND/LfU flood impact marks (`630–900 cm`), 16 geo-referenced Passau KRITIS sectors, and documented 2013/2024 flood responses. |
| **3. Design Evaluation** | Quantitatively evaluated across 4 hydrological scenarios (`BASELINE_MW`, `SPRING_SURGE_MS2`, `PFINGST_2024`, `JAHRHUNDERT_2013`) and 16 crisis-response event logs. |
| **4. Research Contributions** | Combines **official alert levels**, **graph-based KRITIS cascade propagation**, **process mining**, and **exact constrained optimization** in one municipal DSS. |
| **5. Research Rigor** | Uses explicit piecewise exposure functions, deterministic 3-hop dependency propagation, token/precedence conformance scoring, and an exact search that optimises the same cascade model. |
| **6. Communication of Research** | Delivered via executive *Lagebericht* exports, BPMN As-Is/To-Be redesign models, and an interactive management cockpit. |

---

## 3. Stakeholder Analysis & RACI Governance Matrix

Effective municipal crisis IS requires clear organizational ownership across Bavarian agencies:

| Stakeholder | Organizational Role in Passau | IS Information Need | RACI (Crisis Dispatch) |
|---|---|---|---|
| **HND Bayern / WSV (PEGELONLINE)** | Federal & Bavarian hydrological monitoring | Real-time gauge telemetry, Meldestufen `MS1–MS4` | **I** (Data Provider) |
| **ILS Passau (Integrierte Leitstelle)** | 24/7 emergency intake & initial triage | Early SLA alerts, automated Meldestufe triggers | **R** (Triage & Alerting) |
| **SÄE Krisenstab (Stadt Passau)** | Strategic crisis command & *Katastrophenfall* declaration | Unified Lagebild, bridge status, dispatch approval | **A** (Accountable Command) |
| **THW OV Passau & Feuerwehr** | Technical flood barriers, heavy pumping, evacuations | Ranked sector dispatch list & crew/equipment allocation | **R** (Field Execution) |
| **Städtischer Bauhof** | Mobile *Dammbalken* & sandbag filling/logistics | Predictive MS2 pre-staging triggers to prevent bottlenecks | **R** (Logistics) |
| **Stadtwerke Passau** | Power substations (`St. Nikola`), water & hydro grid | Upstream-to-downstream KRITIS cascade warnings | **C** (Consulted Utility) |
| **Klinikum & Universität Passau** | High-population critical & educational facilities | Access corridor status (`Schanzlbrücke`, `Innstraße`) | **I** (Informed Recipients) |

*(R = Responsible, A = Accountable, C = Consulted, I = Informed)*

---

## 4. Academic Honesty & Data Scope

- **Real Public Reference Data:** All gauge metadata, WSV Station UUID (`9f12c405-35ac-4d90-9b7b-023be355867e`), official HND Meldestufen, LfU flood impact marks (`630–900 cm`), historical peak levels (`2013: 1,290 cm`, `2024: 998 cm`), and landmark coordinates come from public records. In December 2026 the Meldestufen of all three gauges and the Donau and Inn peaks of 2013 were re-checked against HND Bayern; the Ilz peak of 2013 is not published there (`docs/05`). Asset thresholds, catchments and dependency weights are **assumptions** (`docs/05`).
- **Calibrated Benchmark Event Logs:** Because internal ILS Passau dispatch timestamps are non-public operational records, the 16-case BPMN event log is an explicitly documented **synthetic benchmark** calibrated to official Bavarian HND/ILS/THW response stages.
