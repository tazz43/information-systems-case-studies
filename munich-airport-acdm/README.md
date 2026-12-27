# Munich Airport (MUC) — A-CDM Turnarounds & the EU 261/2004 "Cliff"

An **Information Systems (Wirtschaftsinformatik)** case study. Five organisations — airlines, ground handlers, the airport
operator **FMG**, **DFS** air traffic control and **EUROCONTROL** — share one turnaround but historically not one picture of it.
**A-CDM** closes that gap with shared milestones (**TOBT**, **TSAT**). The project asks a narrow, testable question:

> **How many minutes must better TOBT discipline recover to keep flights under the 180-minute EU 261 compensation threshold,
> and how sure can we be?**

> ⚠️ **The 20-flight wave is synthetic.** It is a stress scenario (mean arrival delay 96.5 min, 6× the 2023 network average),
> not Munich operations data. Results show how exposure *behaves*, not how large the real effect is.
> Details: [`docs/05`](docs/05_Sources_Assumptions_and_Limitations.md).

---

## Key findings (all reproducible: `./run_all.sh`)

| | Result |
|---|---|
| As-Is exposure (statutory maximum) | 7 flights, **€672,300** |
| **Break-even** | **16 min** recovered on missed-TOBT flights clears every flight; under 5 min clears none |
| Base scenario (P = 20 min, r = 75% → R = 15 min) | 1 flight left (LH1982), **€71,200** remaining, saving **€601,100** |
| Conservative / optimistic | €292,400 saved (4 flights left) / €672,300 saved (0 left) |
| Monte Carlo (10,000 runs) | median saving €410,300, 80% interval **€189,600–€601,100**; 71% of exposure removed on average; 16% chance nothing is left |
| Concentration | Two long-haul flights (LH452, LH722) are 55% of exposure → prioritise by € per minute needed |

The saving is **not a measured result**: it follows from two assumptions (re-sequencing penalty *P*, recovered share *r*), which is why
the project reports a range and a break-even that needs neither.

---

## What is in the folder

| Path | Purpose |
|---|---|
| `analyze_turnarounds.py` | The model: scenarios, break-even, Monte Carlo, EU 261 rules, distance validation (stdlib only) |
| `build_db.py` + `sql/` | SQLite schema, views and 8 analysis queries (joins, CTEs, window functions); **cross-checks SQL against Python** |
| `build_dashboard.py` + `templates/` | Generates the standalone `dashboard.html` from the data, so numbers cannot drift |
| `dashboard.html` | Open by double-click: scenario sliders, break-even chart, evidence tab, EU 261 calculator (no server) |
| `data/muc_turnaround_wave.csv` | The synthetic wave (20 flights) |
| `data/airports.csv` | Coordinates used to validate distances |
| `data/muc_summary.json`, `data/muc_acdm.db` | Generated outputs |
| `docs/01`–`04` | Problem and RACI · data model and legal rules · process redesign · results |
| `docs/05` | **Sources, assumption register, limitations, research roadmap** |

## Run it

```bash
./run_all.sh        # or run the three scripts individually, in this order
open dashboard.html # double-click works too
```

Requires only Python 3 (standard library).

---

## Sources (details and what was verified: `docs/05`)

EUROCONTROL CODA Digest 2023 · Munich Airport A-CDM KPI annual reports 2024/2025 · CJEU case-law summary on Regulation 261/2004 ·
Regulation 261/2004 Art. 7 (UK-retained text; the EU original on EUR-Lex was not checked).

## Honest scope

- Munich **already operates A-CDM**; the "As-Is" is a counterfactual low-discipline turnaround, not "Munich before A-CDM".
- No implementation/operating cost is modelled — this is an exposure analysis, not a full business case.
- Exposure assumes every passenger claims; real cash cost would be lower.
- All assumptions are listed in `docs/05`.
