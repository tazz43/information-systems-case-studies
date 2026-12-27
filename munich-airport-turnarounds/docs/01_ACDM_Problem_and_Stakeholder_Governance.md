# 01 — Munich Airport (MUC) A-CDM Problem Statement & Stakeholder Governance

## 1. The information-systems problem in hub aviation

At **Munich Airport (MUC / EDDM)**, a major Lufthansa / Star Alliance connecting hub, an aircraft turnaround is not executed by one
organisation. Between landing (`ELDT`) and take-off (`ATOT`), five independent organisations share stands, runways, baggage
systems and airspace slots:

1. **Airlines / hub control** (e.g. Lufthansa, Eurowings, Air France, British Airways)
2. **Airport operator** (Flughafen München GmbH, **FMG**)
3. **Ground handling agents** (ramp loading, pushback, loadsheet)
4. **Air traffic control** (**DFS**, delivery and tower)
5. **Network Manager** (**EUROCONTROL**, ATFM slots / `CTOT`)

Without a shared information system they suffer from **information asymmetry**:

- A ground handler knows that baggage loading (`IATA 32`) or the loadsheet (`31`) is late, but ATC still sequences the flight
  using the planned off-block time (`EOBT`).
- A readiness window that is missed wastes a scarce pushback slot and the flight is re-sequenced behind others.

**EUROCONTROL Airport CDM (A-CDM)** addresses this by replacing the static schedule with shared, continuously updated milestones,
above all **TOBT** (*Target Off-Block Time*, the readiness estimate) and **TSAT** (*Target Start-Up Approval Time*, the slot
the airport system assigns).

**What Munich actually measures** (from the published annual KPI reports, see doc 05): the *timeliness* of TOBT updates (a
score of 100% at a ≥10-minute difference, falling linearly to 0% at ≤5 minutes), the *stability* of TSAT counted from
TOBT − 40 min, and whether start-up approval (`ASAT`) falls within TSAT ± 5 min. This project simplifies the first of these
to a yes/no flag (see the assumption register).

---

## 2. Stakeholder & RACI matrix (author's proposal)

> The RACI below is this project's **design proposal** based on the A-CDM roles. It is not a published Munich governance document.

| Stakeholder | Core operational responsibility | Information published / consumed | RACI (TOBT/TSAT sync) |
|---|---|---|---|
| **Airline / station control** | Flight plan (`EOBT`), crew/pax readiness, hub connection holds | Publishes `TOBT` updates; consumes `TSAT` and slot alerts | **A** — accountable for `TOBT` |
| **Ground handler** | Baggage loading (`32`), loadsheet (`31`), pushback tug | Updates real-time ground readiness and `TOBT` via CDM portal/app | **R** — responsible for ground update |
| **FMG** (airport operator) | Stand/gate allocation, de-icing coordination, variable taxi time | Computes and publishes `TSAT` from `TOBT` + capacity | **R** — platform operator |
| **DFS** (ATC) | Start-up (`ASAT`), pushback clearance, departure queue | Issues `ASAT` within the `TSAT` tolerance window | **C** — consulted / clearance authority |
| **EUROCONTROL NM** | European flow and `CTOT` slot management | Consumes Departure Planning Information (`DPI`); updates `CTOT` | **I** — informed |

### Governance observation: who pays vs. who acts

EU 261 compensation is owed by the **operating air carrier**, yet the TOBT updates that prevent the delay are largely made by
**ground handlers**, and TSAT is computed by **FMG**. The party carrying the financial risk is not the party performing the
update. Any serious governance design needs to address that misalignment (service-level agreements, incentives, or redress
rights). This project raises the issue; it does not quantify it (see doc 05, §4 and §5).

---

## 3. Scope and evidence

All sourcing, assumptions and limitations are in [05_Sources_Assumptions_and_Limitations.md](05_Sources_Assumptions_and_Limitations.md).
The 20-flight wave is **synthetic**; EU 261 rules, A-CDM definitions and network delay benchmarks are drawn from public sources.
