# 05 — Sources, assumptions and limitations

> Teaching model with synthetic patients. **Not for clinical use.**

## 1. Sources (checked 27 December 2026)

| Source | Used for |
|---|---|
| Landkreis Passau Gesundheitseinrichtungen, <https://ge-passau.de/zentrale-notaufnahme-rotthalmuenster/> | Rotthalmünster: 24/7 emergency department, regional trauma centre, stroke unit, cardiac catheter laboratory |
| Same operator, <https://ge-passau.de/krankenhaus-rottalmuenster/schlaganfalleinheit-stroke-unit-rotthalmuenster/> | Telemedicine-linked stroke unit (TEMPiS), about 300 patients a year |

Not re-checked: bed and visit numbers in `docs/01`, and the capabilities of Vilshofen, Freyung and Deggendorf. The operator announced a reform of its hospitals in 2026, so these may have changed.

## 2. Assumptions

| Assumption | Base | How to replace it |
|---|---|---|
| 24 cases, waits and occupancy | CSV | **Synthetic.** Use anonymised department data |
| Extra transport compared with Passau | Vilshofen 22, Rotthalmünster 30, Freyung 30, Deggendorf 40 min | Dispatch data. Patients who live between two hospitals have much less |
| Wait versus occupancy | Fitted to the As-Is cases | Arrival and treatment timestamps |
| Effect of one case on occupancy | 2.5 points in Passau, 3–5 elsewhere | Bed and staff data |
| Red wait with pre-alert | 0 min | Design target, not a result |
| 6 patients accept 116 117 | 100% | Pilot; real acceptance will be lower |

## 3. Limitations

1. All cases share one situation; there is no time axis and no random arrivals. A queueing simulation is the natural next step.
2. The rule protects the individual patient. It does not trade one patient's delay for a benefit to others.
3. The wait of 116 117 patients is not modelled.
4. Triage can be wrong; the cost of under-triage is not included.
