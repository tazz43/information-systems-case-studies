# 02 — Conceptual Data Model, IVENA PZC & HL7 FHIR R4 / KHZG Alignment

## 1. Conceptual Entity-Relationship Diagram

```mermaid
erDiagram
    HOSPITAL_ZNA ||--o{ EMERGENCY_CASE : receives
    EMERGENCY_CASE ||--|| MTS_TRIAGE : classified_by
    EMERGENCY_CASE ||--|| IVENA_PZC : pre_notified_via
    HOSPITAL_ZNA ||--o{ SPECIALTY_CAPABILITY : offers

    HOSPITAL_ZNA {
        string hospital_id PK
        string name
        int total_beds
        int annual_zna_visits
        int current_load_pct
    }

    SPECIALTY_CAPABILITY {
        string cap_id PK
        string hospital_id FK
        string specialty_code
        bool available_24_7
    }

    EMERGENCY_CASE {
        string case_id PK
        int age_years
        string rmi_indication
        string default_hospital FK
        string ivena_hospital FK
        int wait_min
        int extra_transport_min
        string decision_reason
    }

    MTS_TRIAGE {
        int mts_level PK
        string color_name
        int max_target_wait_min
    }

    IVENA_PZC {
        string pzc_code PK
        int urgency_sk
        string rmi_code
        int patient_age
    }
```

---

## 2. German & European Healthcare IS Standards

### A. Manchester Triage System (MTS) — Official German ZNA Target Times
| MTS Level | Urgency | Color | Max Target Time to First Physician Contact |
|---:|---|---|---:|
| **1** | Sofort (Immediate) | **Red** | **0 min** |
| **2** | Sehr dringend (Very Urgent) | **Orange** | **10 min** |
| **3** | Dringend (Urgent) | **Yellow** | **30 min** |
| **4** | Normal (Standard) | **Green** | **90 min** |
| **5** | Nicht dringend (Non-Urgent) | **Blue** | **120 min** |

### B. IVENA Bayern PZC & Clinical Routing Constraints
Each ambulance transmits a 6-digit **PZC** combining the emergency indication (`RMI`, 3 digits), patient age (2 digits) and urgency (`SK 1–3`, 1 digit): `121681` is RMI 121, age 68, SK 1. The RMI numbers in this dataset are illustrative, and the triage-to-SK mapping (Red = 1, Orange/Yellow = 2, Green/Blue = 3) is a simplification. Clinical safety rules enforced in our Information System include:
- **Pediatric Constraint (`Age < 16`):** Non-trauma pediatric patients (`NB-09`, age `9`) **cannot** be diverted to *Krankenhaus Vilshofen* (no local pediatrics department) and stay routed to *Klinikum Passau*.
- **Specialty Matching (`Stroke / CPU`):** Stroke or acute cardiac chest-pain patients are routed **only** to centers with verified **Stroke Units** or **Chest Pain Units / Cath Labs** (*Passau*, *Rotthalmünster*, *Deggendorf*).
- **Red is never diverted:** a Red patient goes to the nearest capable hospital with a pre-alert.
- **Transfers must save time:** extra transport + wait at the other hospital must be at least 5 minutes shorter than the wait in Passau.

### C. HL7 FHIR R4 & KHZG (§19) Interoperability Mapping
To comply with Germany's **Krankenhauszukunftsgesetz (KHZG)** interoperability goals (and **DSGVO Art. 9** health-data minimization):
- **Pre-Arrival Notification** maps to `FHIR Encounter` (`status: planned`) + `Observation` (MTS Triage score) + `Location` (target ZNA capability).
- **Analytics Dataset (`niederbayern_zna_cases.csv`)** contains **zero patient names, insurance IDs, or birthdates**—only anonymized case IDs, age, PZC, and aggregate wait-time metrics.
