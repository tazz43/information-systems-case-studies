# 02 — Data Model, IATA Delay Taxonomy & EU 261/2004 Rules

## 1. Entity-relationship model (as implemented in `sql/01_schema.sql`)

```mermaid
erDiagram
    AIRPORT ||--o{ FLIGHT : "is destination of"
    STAND   ||--o{ FLIGHT : hosts
    FLIGHT  ||--|| TURNAROUND : has
    FLIGHT  ||--|| DELAY_EVENT : "root cause"
    DELAY_CODE ||--o{ DELAY_EVENT : classifies
    SCENARIO {
        string name PK
        real penalty_min
        real fraction
    }
    AIRPORT {
        string iata PK
        string name
        real lat
        real lon
        int in_eu
    }
    STAND {
        int stand_id PK
        string terminal
    }
    FLIGHT {
        string flight_id PK
        string dest_iata FK
        int distance_km
        int intra_eu
        int stand_id FK
        int pax_total
        int pax_connecting
    }
    TURNAROUND {
        string flight_id PK
        int inbound_delay_min
        int tobt_updated_on_time
        int turnaround_delay_min
        int arrival_delay_min
    }
    DELAY_EVENT {
        string flight_id PK
        string iata_code FK
        int extraordinary_min
    }
    DELAY_CODE {
        string code PK
        string category
        int default_extraordinary
    }
```

`SCENARIO` is deliberately separate from the flight data: the A-CDM benefit is a *parameter set*, not an observed fact. Views
`v_flight_scenario` and `v_exposure` combine the two.

**What is not modelled:** the actual A-CDM milestone timestamps (`EOBT`, `TOBT`, `TSAT`, `ASAT`, `AOBT`). The synthetic data
carries no timestamps, so an earlier draft's `ACDM_MILESTONE` entity was removed rather than left as an empty promise. With real
data it is the first entity to add.

---

## 2. IATA delay codes (AHM 730) used

| Code | Designation | Category | Treated as extraordinary here? | Caveat |
|---:|---|---|:---:|---|
| **0** | No delay cause | On time | — | |
| **11** | Late check-in | Passenger / baggage | No | |
| **31** | Aircraft documents late / inaccurate | Ramp / loadsheet | No | |
| **32** | Loading / unloading | Ramp | No | |
| **41** | Aircraft defect | Technical | No | Usually not extraordinary (*van der Lans*), but hidden manufacturing defects can be (*Siewert*) |
| **81** | ATFM en-route demand/capacity | ATC / network | **Yes** | Simplification — decided case by case in law |
| **89** | Airport / ATC restrictions | Airport / ATC | **Yes** | Simplification — decided case by case in law |

---

## 3. EU 261/2004 decision rules as implemented

Compensation is due when **all** of the following hold:

1. **Arrival delay at the final destination ≥ 180 min**, measured when the first aircraft door opens (*Sturgeon* C-402/07; *Germanwings* C-452/13).
2. **After subtracting the minutes caused by extraordinary circumstances** (*Pešková* C-315/15): `(arrival delay − extraordinary minutes) ≥ 180`.
   - *Change vs. v1:* v1 treated an "exempt" flight as all-or-nothing. Now only the extraordinary minutes are deducted. Example: LH1908 arrives 185 min late, 145 of them due to code 89, so the effective delay is 40 min and no compensation is due.
3. The distance (great-circle, *Bossen* C-559/16) fixes the amount:

| Band | Per passenger | MUC examples in the dataset |
|---|---:|---|
| ≤ 1,500 km | **€250** | BER, FRA, MAD (1,496 km), PMI |
| Intra-EU > 1,500 km, or other 1,500–3,500 km | **€400** | ATH (1,518 km), LIS, IST |
| Other flights > 3,500 km | **€600** | PEK, JFK, LAX, HND |

*Validation:* every distance in the CSV was cross-checked against the great-circle distance computed from airport coordinates
(`data/airports.csv`). All 20 flights agree to within ~32 km and **no flight changes band**, including MAD and ATH, which sit
next to the 1,500 km boundary.

*Not modelled:* the 50% reduction for long-haul flights. Art. 7(2) provides it for re-routing; whether and how it applies to
delays should be verified from legal sources. If it applies, the two long-haul liable flights (LH722, LH452) would cost less than
modelled. Exposure here is also the statutory **maximum** (all passengers claim), not an expected cash cost.

The euro amounts and band rules should be checked against the EU original on EUR-Lex (see doc 05).
