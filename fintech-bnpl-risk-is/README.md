# Buy now, pay later: how good must a risk score be before it pays?

An **Information Systems (Wirtschaftsinformatik)** case study on risk-based checkout routing between BNPL and instant payment.

> The 12 customer groups are **synthetic**; this is not Klarna or PayPal data. Behaviour and cost parameters are assumptions with ranges.

## Key findings (reproducible with `./run_all.sh`)

| | Result |
|---|---|
| Approving almost everyone | **-€48,625** a month: default losses exceed merchant fees |
| Risk routing at AUC 0.75 | **+€9,252** a month (range -€18,572 to +€35,047) |
| **Break-even accuracy** | **AUC 0.70** |
| Best threshold per group | +€34,653 for the provider, but €606,213 in lost merchant sales |
| Most influential unknown | Accuracy of the risk score |
| Legal change | EU rules cover BNPL since 20 November 2026, including a creditworthiness check |

## Files

| Path | Purpose |
|---|---|
| [`dashboard.html`](dashboard.html) | Open by double-click: accuracy slider and strategy choice |
| [`analyze_bnpl.py`](analyze_bnpl.py) | The model: routing, break-even, scenarios, sensitivity |
| `build_dashboard.py`, `templates/` | Generates the dashboard from the model |
| [`docs/01`](docs/01_BNPL_Problem_and_RACI.md) · [`docs/02`](docs/02_Data_Model_Process_and_ROI.md) · [`docs/03`](docs/03_Sources_Assumptions_and_Limitations.md) | Problem, law and RACI · model and results · **sources and assumptions** |
| `tests/` | Checks the curve, the thresholds and that sales add up |

```bash
./run_all.sh          # Python 3 standard library only
```

*Independent student case study.*
