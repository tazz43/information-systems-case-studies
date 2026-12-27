# 01 - Problem, Stakeholders and Governance

## 1. The case in one paragraph

Pakistan International Airlines (PIA) went through a restructuring in 2022-2025: fleet groundings, a debt carve-out, a lifted EU ban (29 Nov 2024), a lifted UK ban (July 2025) and a privatisation. The author's portfolio case uses six data modules (fleet, maintenance, groundings, delays, operations, finances) and a Business Case that recommends leasing five A320s, AI predictive maintenance and EU/UK route recovery, with a projected net profit of PKR 50bn in 2026.

This project reviews that case as an **information-systems problem**: can an executive or a bidder trust what the six data modules say, what do they support, and what do they not?

**Data status.** The six modules are author-compiled, illustrative data. They are not PIA internal records. Where the project uses public facts they are tagged S1 to S11 in `data/sources.csv`.

## 2. The IS problem: six silos, no shared keys

| Silo | Key it uses | Owner (RACI role) | What went wrong |
|---|---|---|---|
| Fleet registry | `PA-001..034` | Finance & data governance | Disagrees with the grounding log on current status (6 tails) |
| Maintenance log | `PK-001..034` | MRO & spare parts | 9 of 34 tails have no records, including all 4 the registry shows as grounded |
| Grounding log | `PA-nnn`, `PIA-nnn`, `PA-003-` | MRO & spare parts | Overlapping episodes, a date typo, open rows after the EU ban ended |
| Delay log | flight number | Flight operations | Holds 1.6% of the delay hours the operations table reports |
| Operations table | quarter | Flight operations | Consistent, but cancellations carry no reason code |
| Finances | year | Finance & data governance | Cost lines do not add up to the reported result |

The same aircraft has three spellings of its key, so a join across silos fails silently. That is the core governance finding: **no master data owner for the aircraft, and no reason codes on the events that matter most.**

```mermaid
flowchart LR
  subgraph AsIs["As-Is: six exports, no shared key"]
    A1[Fleet PA-nnn] -.-x A2[Maintenance PK-nnn]
    A2 -.-x A3[Groundings PA / PIA]
    A3 -.-x A4[Delays flight no.]
    A4 -.-x A5[Operations quarter]
    A5 -.-x A6[Finances year]
  end
  subgraph ToBe["To-Be: one aircraft master, coded events"]
    M[(Aircraft master PA-nnn)] --> G[Grounding episodes]
    M --> MX[Maintenance events]
    M --> D[Delay and cancellation events with reason code]
    D --> O[Quarterly operations]
    O --> F[Finance bridge]
  end
```

## 3. Stakeholders and RACI

| Stakeholder | System touchpoint | RACI | Gap this review found |
|---|---|---|---|
| Privatisation board / state holding company | Reported vs underlying result, debt position | A | Three debt figures; the 2024 profit cause was misstated in the earlier version of these docs |
| MRO and spare parts engineering | Maintenance log, grounding log | R | 9 tails with no record; one type mismatch (PK-034) |
| Flight operations and dispatch | Delay and cancellation log | R | 99 logged events against 19,800 reported delay hours; no cancellation reason codes |
| Finance and data governance | P&L, aircraft master data | R / C | P&L does not foot; registry and log disagree |
| PCAA / EASA / UK CAA | Route authorisations | I / C | Ban rows still open after the 29 Nov 2024 lift |

## 4. Governance recommendations (what an IS owner would do)

1. **Aircraft master data.** One `aircraft_id`, owned by finance and data governance, enforced on load. Reject `PK-`, `PIA-` and trailing-dash variants.
2. **Event reason codes.** Cancellations need a coded cause (technical, parts, fuel, weather, regulatory, external). Without it, the 2023 cancellation plateau cannot be explained (see doc 03).
3. **Separate physical groundings from regulatory restrictions.** An EASA ban restricts routes; it does not ground a tail. Mixing them inflates availability losses.
4. **Close records.** Open rows need an as-of date and an owner; the log still shows four regulatory rows open after the ban ended.
5. **Finance bridge.** Publish reported and underlying results side by side, with the cause of any one-off. The 2024 +26bn was a non-cash deferred-tax recognition (S3).
