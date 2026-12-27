# Lower Bavaria (Niederbayern) IVENA Emergency Triage & ZNA Bed Coordination IS

A **Healthcare Information Systems (Wirtschaftsinformatik)** case study modeling how **IVENA Bayern** real-time capacity sharing, **Manchester Triage System (MTS)** prioritization, **KVB `116 117`** outpatient deflection, and **HL7 FHIR / KHZG** interoperability affect emergency department (*ZNA*) crowding around **Passau, Lower Bavaria**.

---

## 1. Real-World Healthcare IS Problem

**Klinikum Passau** (~660–680 beds, ~45,000 ZNA visits/year, 20 acute treatment spots) acts as the primary emergency hub for Lower Bavaria. Without real-time digital routing and low-acuity deflection, ambulances and walk-ins overload Passau's ZNA while nearby hospitals (**Vilshofen**, **Rotthalmünster**, **Freyung**, **DONAUISAR Deggendorf**) have open capacity.

---

## 2. Information Systems Deliverables (`docs/`)

- [`docs/01_Healthcare_IS_Problem_and_RACI.md`](docs/01_Healthcare_IS_Problem_and_RACI.md) — Regional ZNA saturation analysis & 5-stakeholder **RACI Governance Matrix**.
- [`docs/02_Conceptual_Data_Model_and_HL7_FHIR_and_PZC.md`](docs/02_Conceptual_Data_Model_and_HL7_FHIR_and_PZC.md) — Conceptual **ER Diagram**, **Manchester Triage (MTS)** thresholds, **IVENA PZC** pre-alert structure, and **HL7 FHIR R4 / KHZG §19 / DSGVO Art. 9** alignment.
- [`docs/03_BPMN_AsIs_vs_ToBe_ZNA_Routing.md`](docs/03_BPMN_AsIs_vs_ToBe_ZNA_Routing.md) — **As-Is vs. To-Be** emergency routing redesign.
- [`docs/04_Evaluation_and_Hospital_Network_ROI.md`](docs/04_Evaluation_and_Hospital_Network_ROI.md) — Results measure by measure, with sensitivity.
- [`docs/05_Sources_Assumptions_and_Limitations.md`](docs/05_Sources_Assumptions_and_Limitations.md) — **What is sourced, what is assumed, and what the model cannot say.**

---

## 3. Key findings (reproducible with `./run_all.sh`)

| | Today | 116 117 + pre-alert |
|---|---:|---:|
| Waits above triage target | 20 of 24 | **9 of 18** |
| Red/orange: time to doctor | 17.1 min | **8.8 min** |

- **Steering low-urgency patients to 116 117 does most of the work.**
- **Transfers to other hospitals are a fallback:** once steering works, extra ambulance time outweighs the shorter wait (0 transfers in the base case, 5 without steering).
- **Red patients are never diverted** past a capable hospital.

---

## 4. Run it

```bash
./run_all.sh          # model -> dashboard -> safety tests (Python 3 standard library only)
open dashboard.html   # or double-click
```

---

## 5. Scope

- 24 **synthetic**, non-personal cases. Teaching model, **not for clinical use**.
- Independent student case study. All assumptions are listed in `docs/05`.
