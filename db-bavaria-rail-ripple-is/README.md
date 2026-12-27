# Hold or depart? Connection decisions on the Munich–Passau rail corridor

An **Information Systems (Wirtschaftsinformatik)** case study on delay propagation and passenger rights (Regulation (EU) 2021/782) between **Munich, Landshut, Plattling, Regensburg and Passau**.

> **When does it pay to hold a connecting train for late passengers, and can that decision be automated?**

> The 16 connections are **synthetic**. Results show how the decision behaves, not what Deutsche Bahn would save.

## Key findings (reproducible with `./run_all.sh`)

| | Result |
|---|---|
| Hold needed to save a connection | **5–35 minutes**, depending on the case |
| Always hold, up to 7 min | 1 connection held, **net time lost** |
| Decision support, up to 15 min | 4 held, **238 of 1,035** passengers saved, 3,082 passenger-minutes net |
| Same limit, always hold | 386 saved, but only 1,245 passenger-minutes net |
| Refund exposure | €20,604 → €19,000: refunds are **not** the main benefit |
| Most influential unknown | Passengers already on the waiting train |

## Files

| Path | Purpose |
|---|---|
| [`dashboard.html`](dashboard.html) | Open by double-click: hold limit, rule and occupancy controls |
| [`analyze_rail_corridor.py`](analyze_rail_corridor.py) | The model |
| `build_dashboard.py`, `templates/` | Generates the dashboard from the model |
| [`docs/01`](docs/01_Rail_Problem_and_RACI.md) · [`docs/02`](docs/02_Data_Model_Rules_and_ROI.md) · [`docs/03`](docs/03_Sources_Assumptions_and_Limitations.md) | Problem and RACI · data model, rules and results · **sources and assumptions** |
| `tests/` | Refund rules and model checks |

```bash
./run_all.sh          # Python 3 standard library only
```

*Independent student case study; not affiliated with Deutsche Bahn.*
