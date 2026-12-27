# 02 — Information Architecture & Data Model

## 1. Event flow

```mermaid
flowchart LR
    TK["Ticketing and<br/>Zweitmarkt"] -->|"seat released / resold"| SC["Entry control<br/>(turnstile scans)"]
    SC -->|"scan events: time, gate"| CA["Crowd analytics"]
    CA -->|"gate load, arrival profile"| PU["App push<br/>(gate guidance, early-arrival offers)"]
    TK -->|"seats at risk of no-show"| PU
    PU -->|"list seat, arrive early"| FANS(("Fans"))
    FANS -->|"orders"| MO["Mobile order<br/>and pick-up"]
    FANS -->|"walk-up purchase"| POS["Kiosk POS"]
    MO --> POS
    POS -->|"sales, service times"| CA
```

The same event streams (scan, sale, order) both **run** the operation and **measure** the parameters this project had to assume (§4).

## 2. Data model (as implemented in `sql/01_schema.sql`)

```mermaid
erDiagram
    FIXTURE ||--o{ MATCH_RESULT : "simulated in"
    SCENARIO ||--o{ MATCH_RESULT : "produces"
    PARAMETER {
        string key PK
        string grp
        real base
        real low
        real high
        string status
        string source
    }
    FIXTURE {
        string match_id PK
        int matchday
        string date_start
        string opponent
        string day_type
        string kickoff
        string demand_tier
    }
    SCENARIO {
        string name PK
        string description
    }
    MATCH_RESULT {
        string scenario PK
        string match_id PK
        real no_shows
        real resold
        real empty
        real attendance
        real fee_revenue
        real gate_mean_wait
        real late_fans
        real ht_lost_share
        real gross_concessions
        real club_net_concessions
    }
```

`PARAMETER` is the **assumption register as data**: every number the model uses, with its low/base/high range and a SOURCED/ASSUMED
tag. The Python engine reads it, so the register and the model cannot drift apart. Views `v_match_value` and `v_delta` compare each scenario
with the *As-Is* baseline match by match.

## 3. Real vs. simulated inputs

| Input | Origin |
|---|---|
| 17 home fixtures, dates, known kick-off times, demand tiers | **Real** (S8, S2) |
| Capacity, prices, exchange fees, half-time length, entry-rate limit | **Real** (S3, S6, S1, S5, S4) |
| No-show rate, number of gates, kiosk capacity, fan behaviour | **Assumed ranges** (doc 05) |
| Per-match results | **Simulated** by `matchday_model.py` |

## 4. Data-to-parameter map: what the club's systems could measure

| Assumption in the register | Measured by | How |
|---|---|---|
| `noshow_base`, no-show multipliers | Turnstile scans vs. tickets issued | Unscanned barcodes per match, by day type and opponent |
| `list_rate_asis`, `resale_prob` | Exchange database | Listings per no-show, share resold before the cut-off, listing time |
| `gates_n`, `gate_rate_per_h`, `balance_eff_*` | Scan events per gate per minute | Throughput per entry point, imbalance across gates |
| `arrival_beta_a/b`, `nudge_*` | Scan timestamps | Arrival profile before kick-off, shift after incentives |
| `p_buy`, `basket_eur` | POS logs | Transactions during the break per 1,000 fans, average basket |
| `service_walk_s`, `pos_per_1000` | POS logs, staffing rota | Time between transactions per position; positions open |
| `patience_*`, lost sales | Queue sensing or app data | Fans who join a queue and leave unserved (not visible in POS logs) |
| `mobile_adoption_tobe`, `mobile_basket_uplift` | Pilot | A/B test on selected sectors |

## 5. Design notes: personal data

Gate guidance and nudges use ticket identity, entry gate and possibly location. A GDPR-conscious design would: request **opt-in** for personalised push; aggregate to
sector level for crowd guidance; keep scan-to-person links only as long as the matchday requires; and document the purpose of each data flow. These are design principles, not a legal opinion.
