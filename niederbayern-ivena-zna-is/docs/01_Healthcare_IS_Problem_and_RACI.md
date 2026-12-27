# 01 — Healthcare Information Systems Problem & RACI Governance (Lower Bavaria)

## 1. The Clinical Coordination Problem in Niederbayern

In Lower Bavaria (*Niederbayern*), emergency hospital care (*Zentrale Notaufnahme — ZNA*) faces a classic **multi-organization Information Systems failure**:

- **Asymmetric Saturation:** **Klinikum Passau** (~660–680 beds, ~45,000 ZNA visits/year, 20 acute treatment spots) serves as the regional maximum-care hub (Overregional Trauma Center, Stroke Unit, Chest Pain Unit). Without real-time load balancing, ambulances and walk-ins default to Passau while neighboring hospitals—**Krankenhaus Vilshofen** (~18,000 ZNA visits/yr), **Krankenhaus Rotthalmünster** (~25,000 acute visits/yr, Stroke Unit & cath lab), **DONAUISAR Klinikum Deggendorf** (~465–480 beds), and **Krankenhaus Freyung** (~200–260 beds)—retain available capacity.
- **Misrouted Non-Urgent Demand:** **Green (90 min)** and **Blue (120 min)** Manchester Triage cases congest ZNA intake bays instead of being steered to **KVB Ärztlicher Bereitschaftsdienst (`116 117`)**.
- **Blind Pre-Arrival Information:** When emergency crews do not transmit standardized **IVENA Bayern** 6-digit **PZC** (*Patienten-Zuweisungs-Code*) telemetry ahead of arrival, shock rooms and stroke teams lose critical preparation minutes.

---

## 2. Stakeholder & RACI Governance Matrix

| Stakeholder | Clinical / Operational Role | Information System Touchpoint | RACI (Regional ZNA Routing) |
|---|---|---|---|
| **ILS Passau (`112` Dispatch)** | Receives emergency calls & coordinates ambulance routing | Reads real-time **IVENA Bayern** hospital load & specialty locks | **A / R** (Accountable for Routing) |
| **Rettungsdienst (EMS Crews)** | Stabilizes patient on scene & determines urgency/indication | Generates 6-digit **PZC** (`RMI` + age + `SK 1–3`) | **R** (Responsible for Pre-Alert) |
| **Klinikum Passau ZNA** | Overregional Trauma, Stroke, CPU & Pediatric (<16) hub | Publishes real-time ZNA saturation & receives FHIR/PZC pre-arrival | **C** (Consulted Hub Center) |
| **Regional ZNAs (Vilshofen, Rotthalmünster, Deggendorf, Freyung)** | Specialty-capable regional emergency stabilization | Publishes open department slots (`Stroke`, `CPU`, `Surgery`, `Internal`) | **R** (Accepting Capacity) |
| **KVB Bereitschaftsdienst (`116 117`)** | Outpatient acute care for non-life-threatening symptoms | Receives steered **MTS Green/Blue** low-acuity referrals | **I / R** (Outpatient Deflection) |

> Teaching case with synthetic patients, not for clinical use.
