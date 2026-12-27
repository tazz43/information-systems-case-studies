# 03 — Business Process Management: As-Is vs. To-Be BPMN Redesign

## 1. As-Is Process Diagnosis (Synthetic Event Log)

> The event log is synthetic. The figures show what the method finds, not how Passau's crisis staff actually performed.

Analyzing **16 crisis-response cases** (spanning `12` distinct execution variants) against the reference Bavarian flood response model (`BAYERN_HOCHWASSER_SÄE_V2`) reveals why manual coordination degrades during fast-rising Danube/Inn floods:

| Process KPI | As-Is Value in the Log | Pattern in the Event Log |
|---|---:|---|
| **Structural BPMN Conformance** | **62.5%** | `3` precedence violations where `Road_Closure_Promenade` or `KRITIS_Grid_Isolation` ran out of order relative to `SÄE_Crisis_Staff_Convene`. |
| **Mean Conformance Fitness** | **90.4%** | Rework loops in `Sandbag_Logistics_Trigger` during extreme multi-wave surges (`2013` and `2024` Uni Campus). |
| **Total SLA Breaches** | **12 breaches** | Reactive handoffs triggered *after* MS3 arrival instead of predictive MS2 staging. |
| **Top Bottleneck Activity** | **117.0 min** median (`143.2 min` p90) vs. `110 min` SLA | `Sandbag_Logistics_Trigger` breached SLA in **8 transitions**; `Citizen_NINA_Warning -> Sandbag_Logistics_Trigger` has the highest bottleneck index (`0.493`). |
| **Mean End-to-End Cycle Time** | **468.4 min** (~7.8 hours) | Sequential agency phone/radio coordination between ILS, SÄE, Bauhof, and THW. |

---

## 2. As-Is Process Model (Reactive, Fragmented Handoffs)

```mermaid
flowchart LR
    A["HND Gauge Alert<br/>(External Telemetry)"] --> B["ILS Triage Assessment<br/>(Med: 15m)"]
    B --> C{"SÄE Convened?"}
    C -->|Conforms| D["SÄE Crisis Staff<br/>Convene (Med: 34m)"]
    C -.->|Deviation: 3 cases| E["Ad-hoc Road Closure<br/>Promenade"]
    D --> E
    E --> F["Mobile Barrier Dispatch<br/>(Med: 69m)"]
    F --> G["Citizen NINA Warning<br/>(Med: 18m)"]
    G --> H["BOTTLENECK: Sandbag<br/>Logistics (117m vs 110m SLA)"]
    H -.->|Rework Loop in MS4| H
    H --> I["THW Pump Deployment<br/>(Med: 62m)"]
    I --> J["KRITIS Grid Isolation<br/>& Post-Event Audit"]
```

---

## 3. To-Be Process Model (IS-Enabled Parallel & Pre-Staged Workflow)

The **Dreiflüsse-Leitstand** To-Be redesign eliminates sequential bottlenecks through three **Information Systems interventions**:

1. **Automated HND MS2 Webhook -> Bauhof Pre-Staging:** As soon as the measured Donau level reaches `740 cm`, the IS automatically pre-triggers `Sandbag_Logistics_Trigger` in parallel with `SÄE_Crisis_Staff_Convene` rather than waiting behind `Citizen_NINA_Warning`.
2. **Digital BPMN Gateways in ILS Dispatch:** Enforces mandatory SÄE sign-off / automated pre-authorized playbooks before road closures and transformer isolations, eliminating out-of-sequence governance deviations.
3. **Optimizer-Driven Dispatch Packet:** Generates a single ranked allocation manifest for `Feuerwehr`, `THW`, and `Bauhof` simultaneously.

```mermaid
flowchart LR
    T1["HND / PEGELONLINE<br/>Confluence Trigger"] --> T2["ILS Digital Triage<br/>(Auto-KRITIS Risk Score)"]
    T2 --> PG1{"Parallel IS<br/>Gateway (MS2+)"}
    PG1 --> T3["SÄE Crisis Staff<br/>+ Optimizer Sign-Off"]
    PG1 --> T4["AUTO-TRIGGER: Bauhof<br/>Sandbag Pre-Staging"]
    PG1 --> T5["AUTO-DRAFT: NINA/Katwarn<br/>Sector Warning"]
    T3 --> T6["Coordinated Road Closure<br/>& Mobile Barriers"]
    T4 --> T7["THW Pump &<br/>KRITIS Grid Protection"]
    T6 --> T7
    T5 --> T7
    T7 --> T8["Automated SQLite<br/>Lagebericht & Audit"]
```

---

## 4. Quantified As-Is vs. To-Be Target Impact

| Improvement Dimension | As-Is (Synthetic Log) | Design Target (not simulated) | Mechanism |
|---|---|---|---|
| **Structural Conformance** | `62.5%` | **> 95%** | Enforced BPMN sequencing rules in ILS dispatch |
| **Sandbag Mobilization Wait** | `117.0 min` median (`143.2 min` p90) | **~65–75 min** | Parallel pre-trigger at MS2 instead of serial MS3 handoff |
| **Duplicate Sandbag Rework** | `2` multi-wave rework cases | **0** | Demand sized upfront from KRITIS sector profiles |
| **Audit Documentation Time** | Manual post-incident compilation | **Real-time (< 1 sec)** | Continuous `audit_runs` + Markdown *Lagebericht* export |
