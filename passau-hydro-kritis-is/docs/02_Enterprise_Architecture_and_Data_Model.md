# 02 — Enterprise Architecture, Conceptual Data Model & Regulatory Governance

## 1. Four-Layer Enterprise Architecture (TOGAF-Aligned)

Rather than treating the system as standalone code, **Dreiflüsse-Leitstand** is structured into four cleanly separated Enterprise Architecture layers:

```mermaid
flowchart TB
    subgraph B["1. Business & Governance Layer"]
        B1["Katastrophenschutz SÄE<br/>(BayKatSG Compliance)"]
        B2["KRITIS Continuity<br/>(BSI-KritisV Sectors)"]
        B3["Process Governance<br/>(BPMN SLA & Auditability)"]
    end

    subgraph A["2. Application & Decision Layer"]
        A1["Hydrological Confluence<br/>& Meldestufe Engine"]
        A2["KRITIS 3-Hop Cascade<br/>Impact Simulator"]
        A3["Process Mining &<br/>Conformance Analyzer"]
        A4["Exact Resource Dispatch<br/>Optimizer (MCDA)"]
    end

    subgraph D["3. Data & Integration Layer"]
        D1["Master Data:<br/>Gauges, HND Marks,<br/>16 KRITIS Assets & Edges"]
        D2["Transactional Data:<br/>Scenario Hydrographs,<br/>Event Logs, Audit Runs"]
        D3["External Connector:<br/>PEGELONLINE WSV REST v2"]
    end

    subgraph T["4. Technology Layer"]
        T1["SQLite Relational Store"]
        T2["Stateless REST API +<br/>Zero-Dependency Web Cockpit"]
    end

    B --> A --> D --> T
```

---

## 2. Conceptual & Logical Data Model (Entity-Relationship Diagram)

The relational store separates **Master Reference Data** (slow-changing Bavarian thresholds, Passau KRITIS topology) from **Transactional / Analytical Data** (event logs, scenario runs, and immutable decision audit records):

```mermaid
erDiagram
    GAUGES ||--o{ OFFICIAL_IMPACT_MARKS : defines
    GAUGES ||--o{ KRITIS_ASSETS : monitors
    KRITIS_ASSETS ||--o{ KRITIS_DEPENDENCIES : "source (upstream)"
    KRITIS_ASSETS ||--o{ KRITIS_DEPENDENCIES : "target (downstream)"
    CRISIS_CASES ||--|{ EVENT_LOG : contains
    SCENARIOS ||--o{ AUDIT_RUNS : benchmarks

    GAUGES {
        string gauge_id PK
        string name
        string river
        string wsv_uuid
        int mw_cm
        int ms1_cm
        int ms2_cm
        int ms3_cm
        int ms4_cm
        int hsw_cm
    }

    OFFICIAL_IMPACT_MARKS {
        int id PK
        string gauge_id FK
        int threshold_cm
        string code
        string label
        string affected_zone
    }

    KRITIS_ASSETS {
        string asset_id PK
        string name
        string sector
        string kritis_tier
        string river_ref FK
        int warn_cm
        int critical_cm
        int fail_cm
        int population_exposed
        bool protectable
        int barrier_need_m
        int pump_need
        int sandbag_need
        int crew_need
    }

    KRITIS_DEPENDENCIES {
        int id PK
        string source_id FK
        string target_id FK
        string relation
        float weight
    }

    CRISIS_CASES {
        string case_id PK
        string campaign
        int meldestufe
        int peak_donau_cm
    }

    EVENT_LOG {
        int id PK
        string case_id FK
        int seq_no
        string activity
        int offset_min
        string resource
        string sector
    }

    SCENARIOS {
        string scenario_id PK
        string name
        int donau_cm
        int inn_cm
        int ilz_cm
        bool is_historical_benchmark
    }

    AUDIT_RUNS {
        int run_id PK
        datetime created_at
        string mode
        int effective_donau_cm
        int overall_alert_level
        float mean_kritis_risk
    }
```

---

## 3. Regulatory & Compliance Alignment (Germany / EU)

An enterprise or public-sector Information System in Bavaria must satisfy strict legal and data-governance requirements:

| Framework / Regulation | Scope | How Dreiflüsse-Leitstand Supports Compliance |
|---|---|---|
| **BayKatSG** (*Bayerisches Katastrophenschutzgesetz*) | Bavarian disaster command (*Katastrophenfall* at MS4 / compound surge) | Automates *Katastrophenfall* advisory flags, bridge closure tracking, and structured *Lagebericht* documentation for SÄE accountability. |
| **BSI-KritisV** (*KRITIS-Verordnung*) | Resilience of Energy, Water, Healthcare, Transport & Telecom | Explicitly models cross-sector interdependencies (e.g., `KW Kachlet` / `KW Ingling` -> `Umspannwerk St. Nikola` -> `Klinikum Passau`). |
| **EU Floods Directive (2007/60/EC)** | Flood risk management plans & public risk communication | Integrates HND/LfU hazard marks (`630–900 cm`) with exposed population counts and citizen warning (`NINA/Katwarn`) SLA tracking. |
| **DSGVO / GDPR** | Data minimization & privacy by design | Stores **zero personal identifiable information (PII)**—only aggregate sector population exposure and organizational role IDs (`ILS_Passau_Dispo1`, `THW_OV_Passau`). |
| **ISO/IEC 27001 / Auditability** | Traceable decision history | Persists every simulation and dispatch optimization in the append-style `audit_runs` table for post-incident review. |
