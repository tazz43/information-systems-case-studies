# 02 — Conceptual Data Model, EU 2021/782 Rules & ROI

## 1. Conceptual Data Model

```mermaid
erDiagram
    STATION_HUB ||--o{ TRAIN_SERVICE : connects
    TRAIN_SERVICE ||--|| CONNECTION_DECISION : needs
    TRAIN_SERVICE ||--|| FAHRGASTRECHTE_CLAIM : triggers

    STATION_HUB {
        string hub_name PK
        int min_transfer_buffer_min
    }
    TRAIN_SERVICE {
        string train_id PK
        string line_type
        int passengers
        float avg_fare_eur
    }
    CONNECTION_DECISION {
        string decision_id PK
        string train_id FK
        int primary_delay_min
        int buffer_min
        int hold_needed_min
        int transfer_pax_at_risk
        int delay_if_missed_min
        bool hold_recommended
    }
    FAHRGASTRECHTE_CLAIM {
        string claim_id PK
        string train_id FK
        bool force_majeure
        float refund_eur
    }
```

## 2. EU Regulation 2021/782 & DB Fahrgastrechte Rules

- **`20+ min` expected destination delay:** *Zugbindung* lifted—passengers may board any train (exceptions apply on local-combo tickets).
- **`60–119 min` arrival delay:** **25%** single-ticket refund (unless `force_majeure = yes`, e.g., extreme weather/trespassers; DB strikes are *not* exempt).
- **`≥ 120 min` arrival delay:** **50%** single-ticket refund. In both tiers, amounts below `€4` are not paid out.

- **Who can claim:** only passengers who themselves arrive 60 minutes late or more. Here these are the transfer passengers who miss a connection, not everyone on the delayed train.
- **Season tickets** (including many regional commuters) get small flat sums instead; the model treats every passenger as a single-ticket holder.

## 3. Results (`data/rail_summary.json`)

| Policy | Connections held | Passengers saved | Refund exposure | Net time saved |
|---|---:|---:|---:|---:|
| Depart on schedule | 0 | 0 | €20,604 | 0 |
| Always hold, up to 7 min | 1 | 24 | €20,604 | -474 pax-min |
| Always hold, up to 15 min | 8 | 386 | €18,560 | +1,245 pax-min |
| **Decision support, up to 15 min** | **4** | **238** | **€19,000** | **+3,082 pax-min** |
| Decision support, no limit | 10 | 847 | €440 | +27,644 pax-min |

1. **Short holds do not work here.** A 7-minute limit reaches one connection and costs more time than it saves.
2. **Deciding case by case beats a fixed rule.** At the same 15-minute limit it saves fewer connections but more than twice the net time.
3. **The refund money sits in the long cases.** The ICE connections need 21 to 35 minutes. No ordinary hold avoids those refunds, so the case for the system is passenger time, not refunds.
4. **The result depends on the waiting train.** With 80 passengers on board (knock-on 1.0) the system holds 8 connections; with 250 (knock-on 1.6) it holds none.

## 4. What changed from the first version

The first version claimed 955 rescued connections and €90,379 in avoided refunds. Those delays were typed into the dataset rather than calculated, the stated 4–7 minute holds were too short for 14 of the 16 connections, and refunds were counted for every passenger on the train.
