# 03 — Business Process Redesign: As-Is vs. To-Be ZNA Emergency Routing

## 1. As-Is Process (Blind Nearest-Hospital Routing & Overcrowding)

In the uncoordinated As-Is state, `20` of `24` regional emergency cases converge on **Klinikum Passau**, pushing ZNA occupancy to **110–125%**:
- Walk-in and ambulance **Green/Blue** cases saturate waiting bays alongside acute emergencies.
- **Result:** `83.3%` of cases (`20/24`) breach their Manchester Triage (MTS) target wait time, and critical **Red/Orange** emergencies wait an average of **17.1 minutes** instead of `0–10 minutes`.

```mermaid
flowchart LR
    A1["112 Call / Walk-In"] --> A2["Default Routing to<br/>Klinikum Passau (20/24)"]
    A2 --> A3["ZNA Overcrowded<br/>(110-125% Load)"]
    A3 --> A4["Manual Phone Calls /<br/>No Green-Blue Deflection"]
    A4 --> A5["20/24 MTS SLA Breaches<br/>(Red/Orange Avg: 17.1m)"]
```

---

## 2. To-Be Process (steer, pre-alert, transfer only if faster)

1. **116 117 gate:** suitable Green/Blue patients (`6` cases) go to outpatient care. Waits above target fall from `20` to `12`.
2. **PZC pre-alert:** the shock room is ready when a Red patient arrives. `9` waits above target remain.
3. **IVENA transfer check:** another hospital is chosen only if it has the specialty **and** saves time including transport. With the first two gates active, no transfer passes this check in the base case.

```mermaid
flowchart LR
    T1["112 / EMS<br/>6-digit PZC"] --> T2{"Suitable for<br/>116 117?"}
    T2 -->|Yes| T3["KVB 116 117"]
    T2 -->|No| T4{"Red?"}
    T4 -->|Yes| T5["Nearest capable hospital<br/>+ shock-room pre-alert"]
    T4 -->|No| T6{"Other capable hospital faster<br/>incl. transport?"}
    T6 -->|Yes| T7["Transfer via IVENA"]
    T6 -->|No| T8["Klinikum Passau"]
```
