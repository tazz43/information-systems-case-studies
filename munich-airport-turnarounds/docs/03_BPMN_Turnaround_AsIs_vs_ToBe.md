# 03 — Business Process Redesign: As-Is vs. To-Be Turnaround

## 1. As-Is: information silos and a lost slot

In a low-discipline turnaround each organisation acts on local information:

- A ground handler discovers a baggage or loadsheet delay (`32` / `31`) and **does not update `TOBT` in time**
  (12 of the 20 flights in the synthetic wave).
- The airport system keeps working from the old readiness time. The flight misses its `TSAT` window, ATC drops the expired
  slot and re-sequences it behind other departures. The model calls the extra time lost **the re-sequencing penalty *P***
  (assumed 15–25 min, see doc 05).
- Flights that were already close to 3 hours late can be pushed over the **180-minute EU 261 threshold**.

```mermaid
flowchart LR
    A1["Inbound arrival<br/>(AIBT)"] --> A2["Ramp handling &<br/>loadsheet (31/32)"]
    A2 --> A3{"TOBT updated<br/>on time?"}
    A3 -->|"No: 12 of 20 flights"| A4["Stale readiness time<br/>reaches ATC"]
    A4 --> A5["TSAT window missed<br/>-> re-sequencing penalty P"]
    A5 --> A6["Arrival delay carries P extra minutes<br/>(wave mean 96.5 min)"]
    A6 --> A7["7 flights >= 180 min:<br/>EUR 672,300 EU 261 exposure"]
    A3 -->|Yes| A8["Slot kept"]
```

---

## 2. To-Be: synchronised milestones

1. **Live TOBT discipline.** Handlers update `TOBT` as soon as loading or loadsheet completion shifts.
2. **Dynamic TSAT.** FMG's A-CDM system recomputes `TSAT` (the stability KPI counts from TOBT − 40 min), including variable taxi time and `DPI` updates to the Network Manager.
3. **Priority for cliff flights.** Flights projected to land close to 180 min are flagged so tug, gate and slot effort goes where it avoids the most exposure (see §3).

```mermaid
flowchart LR
    T1["Inbound sync<br/>(AIBT)"] --> T2["Parallel ramp prep<br/>+ live TOBT feed"]
    T2 --> T3["FMG A-CDM system<br/>recomputes TSAT"]
    T3 --> T4["DPI to EUROCONTROL<br/>protects the slot"]
    T4 --> T5["Priority dispatch for<br/>flights near the cliff"]
    T5 --> T6["Recovery R = P x r<br/>(base case: 15 min)"]
    T6 --> T7["Base case: 1 flight left,<br/>EUR 71,200 exposure"]
```

The To-Be figures are **scenario outputs**, not measurements: base case R = 15 min (P = 20, r = 75%). 16 min is enough to
clear every flight in this wave; 25 min (optimistic) does so with margin; 7.5 min (conservative) clears only three.

---

## 3. A decision rule from the data: where to spend scarce priority effort

Because compensation is a step function, the value of recovering a minute depends on how close a flight is to the cliff and on
how large its exposure is. Ranking the seven liable flights by **euros of exposure removed per minute needed**:

| Flight | Route | Minutes needed | Exposure | € per minute needed |
|---|---|---:|---:|---:|
| LH722 | MUC-PEK | 6 | €176,400 | **29,400** |
| LH452 | MUC-LAX | 11 | €190,800 | **17,345** |
| LH1792 | MUC-IST | 7 | €72,000 | 10,286 |
| EW1902 | MUC-PMI | 5 | €44,000 | 8,800 |
| LH1620 | MUC-ATH | 9 | €74,400 | 8,267 |
| LH1982 | MUC-LIS | 16 | €71,200 | 4,450 |
| LH1854 | MUC-MAD | 13 | €43,500 | 3,346 |

Prioritising on this ratio (not on delay alone) puts the two long-haul flights first. They account for 55% of the exposure
(SQL query Q2). This is the rule that To-Be step 3 would implement, and it is a testable operational policy.

*Caveat:* the ranking is only as good as the data. It also assumes the minutes can be recovered flight by flight, which is an
operational question the model does not answer.
