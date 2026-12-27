# 02 - Data Model and Quality Audit

## 1. Data model

```mermaid
erDiagram
  AIRCRAFT ||--o{ GROUNDING : "is grounded in"
  AIRCRAFT ||--o{ MAINTENANCE : "undergoes"
  AIRCRAFT {
    string aircraft_id PK "PA-001..PA-034"
    string aircraft_type
    string operational_status
  }
  GROUNDING {
    int row_no PK
    string aircraft_id FK
    string grounding_reason
    int physical "0 = regulatory route ban"
    date start_date
    date end_date_exclusive "as-of + 1 if open"
    string dropped "duplicate-episode"
    int cost_pkr_m
  }
  MAINTENANCE {
    int event_id PK
    string aircraft_id FK
    string check_type "A, B or C"
    int duration_days
    float cost_pkr_m
  }
  OPS_QUARTER ||--|| FINANCE_YEAR : "rolls up to"
  OPS_QUARTER {
    string quarter PK
    int flights_operated
    int cancellations
    float rpk_millions
    float ask_millions
  }
  FINANCE_YEAR {
    int year PK
    float total_revenue_pkr_b
    float reported_net_profit_pkr_b
    float underlying_net_profit_pkr_b
  }
```

`delay` events hold the flight number and aircraft *type* only, so they cannot be joined to a tail. That is a model limitation, not a loading error.

Tables: `aircraft` (34), `grounding` (40 rows), `maintenance` (294), `delay` (99), `ops_quarter` (12), `finance_year` (3), `parameter` (11), `finding` (41). The SQL layer rebuilds availability, maintenance, delay and model figures independently of Python; the build fails on any mismatch (61 checks).

## 2. How the audit works

Every finding comes from a rule that runs on the data (`analyze_pia_is.py`), and is written to `data/dq_findings.csv`. In v1 the flags were typed by hand in a column; that column is kept as `v1_flag` for comparison only.

**41 findings: 16 High, 11 Medium, 13 Low, 1 Info.**

| Rule | Check | Result |
|---|---|---|
| G01 | Aircraft id not canonical | 3 rows normalised (`PA-003-`, `PIA-015`, `PIA-020`) |
| G02-G03 | Stated days vs dates; reactivation before grounding | PA-009 repaired from start + 89 days (source year probably a typo) |
| G04 | Year field vs grounding date | 2 rows (PA-021, PA-018); year derived from dates |
| G05 | Overlapping rows for the same tail and reason | PA-015: two rows, one episode; one dropped (700M) |
| G06 | Cost over 10x the median of its reason | PA-002 fuel shortage 1,000M vs median 42M |
| G07, G11, G12 | Open record with 0 days; Ongoing with a reactivation date; non-status values | 1, 1 and 3 rows |
| G08 | Registry vs grounding log | 6 tails conflict (PA-012, 015, 029, 033 open in the log; PA-007 and PA-010 grounded in the registry only) |
| G09-G10 | Regulatory rows after the ban lifted; cost basis | 4 rows open after 29 Nov 2024; cost per ban-day varies about 28x |
| M01-M03 | Maintenance dates, types, coverage | 3 impossible dates; PK-034 typed B777 vs A320; 9 tails with no record |
| D01-D04 | Delay blanks, flight prefixes, zero hours, coverage | 15 blank durations and 25 blank costs; coverage 1.6% of delay hours |
| F01-F04 | P&L footing, debt, profit cause, cost trend | see section 3 |
| R01-R02 | README and Business Case vs registry | fleet mix 12/12/10 vs 12/17/5; 26 vs 30 operational |

### Two corrections to the earlier version of this project

- **De-duplicated grounding cost.** The earlier version reported PKR 6,918M after removing PKR 1,900M. It dropped *both* PA-015 rows. Only one is a duplicate, so the correct figure is **PKR 8,118M** (raw 8,818M). The duplicate overstatement is **8.6%**, not 27.5%. If the PA-002 outlier is a keying error for 100M, the total falls to 7,218M.
- **Cause of the 2024 reported profit.** It was attributed to debt restructuring. The Finance Ministry report (S3) attributes it to a non-cash deferred-tax-asset recognition of about Rs30bn; excluding it, the 2024 loss before tax is Rs4.58bn.

## 3. Finance reconciliation

| Year | Revenue | Listed cost lines | Implied net | Reported net | Gap |
|---|---:|---:|---:|---:|---:|
| 2022 | 178.5 | 228.7 | -50.2 | -97.0 | +46.8 |
| 2023 | 190.0 | 258.7 | -68.7 | -75.0 | +6.3 |
| 2024 | 239.7 | 159.1 | +80.6 | +26.2 | +54.4 |

The cost lines do not explain the reported result in any year, and 2024 fuel (-23.5%) and labour (-30.0%) fall while flights rise 15.6%. The model therefore uses **aircraft-days** and sourced anchors, not these cost lines, for unit economics.

Debt: 825bn falls to 45bn (Finances PDF, Business Case), or to 450bn (author README). Public reporting says Rs660bn was moved to a state holding company and long-term financing liabilities fell to Rs13bn (S3). The project reports this as debt *moved off the operating company*, not eliminated, and asserts no single figure.

## 4. README and Business Case claims against the data

| Claim | Data say | Verdict |
|---|---|---|
| Fleet 12 B777 / 12 A320 / 10 ATR | 12 / 17 / 5 | Contradicted |
| 26 aircraft operational in 2024 | Registry 30 of 34; log never above 7 grounded at once in 2024 | Not reproducible |
| 11-17 aircraft grounded in 2022-23 | Log peak 12 (all causes), 8 (physical) | Not reproducible |
| 295 maintenance events: A ~200, B ~70, C ~25 | 294: A 193, B 51, C 50 | Total matches; mix differs |
| Durations A 2-4, B 7-14, C 14-30 days | 1.1 / 2.2 / 18.5 | Only C consistent |
| Maintenance PKR 8-10bn a year, 25bn in 2023 | Event log 1.09bn a year; 2023 is the lowest (0.43bn) | Different pools |
| Flights, load factor, on-time, cancellations trend | Reproduced; load factor recomputes from RPK/ASK | Consistent |
| AI maintenance saves PKR 5bn a year | C-check cost pool is 0.88bn a year | Not supported |
| Net profit PKR 50bn in 2026 | Model base +2.8bn; ceiling +18.0bn | Not reproducible |

The operations table, the strongest module, is consistent. The weaker modules are the maintenance and finance ones.
