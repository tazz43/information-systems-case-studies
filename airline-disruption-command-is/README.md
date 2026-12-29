# Airline disruption: hold, swap or accept?

An **Information Systems (Wirtschaftsinformatik)** case study on decision support in an airline operations control centre: aircraft, crews and connecting passengers in one model.

> **After a bad morning at the hub, which departures should wait for late passengers, and when is a spare aircraft worth its cost?**

> The 18 flights, their passengers, delays and costs are **synthetic**. Results show how the decision behaves, not what an airline would save.

## Key findings (reproducible with `./run_all.sh`)

| | Result |
|---|---|
| Average cost of the morning | **€120,500 → €83,700** with the best holds (2,000 random mornings) |
| Passengers missing a connection | 151 → 40 |
| Rule of thumb: wait the missing minutes **plus 15** | Gets **84%** of that saving without any optimiser |
| Same rule without the margin | Only 47%: delays vary, so an exact wait often fails |
| Spare A320 (€14,000) | Worth it once delays are about **15% worse** than the base case, where it is worth only €10,200 |
| Spare A350 (€22,000) | **Never worth it** in the range tested: it saves €3,200 at most |
| Most influential unknown | Cost of a minute of delay |

## Files

| Path | Purpose |
|---|---|
| [`dashboard.html`](dashboard.html) | Open by double-click: change delays, spares and costs |
| [`occ_engine.py`](occ_engine.py) | Database, rules, simulation and optimiser |
| `build_dashboard.py`, `templates/` | Generates the dashboard; the page checks itself against the Python results |
| [`docs/01`](docs/01_Problem_and_RACI.md) · [`docs/02`](docs/02_Data_Model_Rules_and_Method.md) · [`docs/03`](docs/03_Results_and_Evaluation.md) · [`docs/04`](docs/04_Sources_Assumptions_and_Limitations.md) | Problem and RACI · data model, rules and method · results · **sources and assumptions** |
| `tests/` | Legal rules, hand-calculated case, optimiser against full search |

```bash
./run_all.sh          # Python 3 standard library only
```

*Independent student case study; not affiliated with Lufthansa or Munich Airport. Flight numbers are labels only.*
