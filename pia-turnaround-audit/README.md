# PIA turnaround: data audit and 2026 forecast

An information-systems review of an airline turnaround case. It asks what six data modules (fleet, maintenance, groundings, delays, operations, finances) can and cannot support, then tests the case's headline claim: PKR 50bn net profit in 2026.

**Data status.** The six modules are author-compiled, illustrative data, not PIA internal records. Public facts are tagged S1-S11 in `data/sources.csv`.

## Findings

- **41 rule-based data findings** (16 High). The maintenance log (294 events) had never been loaded; it shows PKR 1.09bn a year, not the 8-10bn the README states, and 9 of 34 tails have no records.
- **The groundings-cause-cancellations story is not supported by the log**: rho = 0.43, p = 0.17 over 12 quarters; 2.6 aircraft grounded gave 16.5% cancellations in 2023 Q3 and 1.3% in 2024 Q4. Cancellations have no reason code.
- **Corrected:** the 2024 reported profit was a ~Rs30bn non-cash deferred-tax gain, not debt relief (S3); the de-duplicated grounding cost is PKR 8,118M, not 6,918M.
- **2026 bridge:** base **+2.8bn** (Monte Carlo 80% range +0.4 to +5.4), ceiling **+18.0bn**. The +50bn target is outside every case.
- **Forecast vs outcome:** the sale closed at Rs135bn for 75% (inside the Business Case range), but only about Rs10bn reached the state as cash.

## Run it

```bash
./run_all.sh            # audit + model, SQL cross-check, dashboard
open dashboard.html     # 4 tabs, works offline
```

Python 3 standard library only. `etl_extract.py` needs `pdftotext` and is optional: its outputs are committed in `data/`.

| Step | File | Output |
|---|---|---|
| Extract and verify against the PDFs | `etl_extract.py` | `maintenance_events.csv`, delay blank flags |
| Audit rules, analytics, model, Monte Carlo | `analyze_pia_is.py` | `pia_summary.json`, `dq_findings.csv`, `grounding_clean.csv` |
| SQL layer, independent recomputation | `build_db.py`, `sql/` | `pia.db`; fails on any mismatch (61 checks) |
| Dashboard | `build_dashboard.py` | `dashboard.html` (generated, not hand-edited) |

## Folder

`data/` curated CSVs, `parameters.csv` (11 inputs: 3 sourced, 8 assumed, each low/base/high), `sources.csv` · `docs/` five documents · the original PDFs behind `etl_extract.py` are not included here.

Independent student project; not affiliated with PIA or the Privatisation Commission.
