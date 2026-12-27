# Bavarian Automotive Supply Chain ESG Information System (EU CBAM + CSRD + LkSG)

An **Information Systems (Wirtschaftsinformatik)** case study modeling how Bavarian automotive & drivetrain manufacturers unify **EU CBAM** customs carbon accounting, **CSRD ESRS E1-6 Scope 3** reporting, and **German LkSG (BAFA)** supplier auditing into a single pre-PO ERP governance gate.

---

## 1. Enterprise IS Deliverables (`docs/`)

- [`docs/01_ESG_SupplyChain_Problem_and_RACI.md`](docs/01_ESG_SupplyChain_Problem_and_RACI.md) — Regulatory convergence (CBAM 2026, CSRD Scope 3, German LkSG 1,000+ employee scope) & 5-party **RACI Matrix**.
- [`docs/02_Conceptual_Data_Model_CBAM_CSRD_LkSG.md`](docs/02_Conceptual_Data_Model_CBAM_CSRD_LkSG.md) — Conceptual **ER Diagram** unifying procurement, customs carbon certificates, and ESRS E1 primary data quality.
- [`docs/03_BPMN_AsIs_vs_ToBe_Procurement_Audit.md`](docs/03_BPMN_AsIs_vs_ToBe_Procurement_Audit.md) — **As-Is** Excel survey silos vs. **To-Be** ERP ESG gate & EU dual-sourcing workflow.
- [`docs/04_Financial_and_Carbon_ROI_Evaluation.md`](docs/04_Financial_and_Carbon_ROI_Evaluation.md) — Results by year, lever and scenario, with the break-even EU price premium.
- [`docs/05_Sources_Assumptions_and_Limitations.md`](docs/05_Sources_Assumptions_and_Limitations.md) — **What is sourced, what is assumed, and what the model cannot say.**

---

## 2. Key findings (reproducible with `./run_all.sh`)

> The 16-supplier portfolio is synthetic. The CBAM rules and the €82.32 certificate price are sourced.

| | Result |
|---|---|
| CBAM cost with today's sourcing | **€743,516** (2026) rising to **€1,869,623** (2034) |
| **Break-even EU price premium** | **€79.9/t** (2026), €191.5/t (2034): above this, moving volume does not pay |
| Value of verified emission data alone | €143,817 (2026) |
| Base scenario (60% of non-EU volume moved) | €503,636 avoided in 2026, before any price premium; Scope 3 **-19.0%** |
| Data and audit gaps today | 7 suppliers without verified data, 6 with an LkSG audit gap |

---

## 3. Run it

```bash
./run_all.sh          # model -> dashboard -> tests (Python 3 standard library only)
open dashboard.html   # or double-click
```

| Path | Purpose |
|---|---|
| `analyze_supply_chain.py` | Model: CBAM cost by year, levers, scenarios, break-even |
| `build_dashboard.py`, `templates/` | Generates `dashboard.html` from the model |
| `tests/` | Includes a published CBAM worked example |

---

## 4. Scope

- Independent student case study. All assumptions are listed in `docs/05`.
- Avoided CBAM cost is not profit: price premiums and system cost are not modelled.
