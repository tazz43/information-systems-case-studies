# 02 — Data model, rules and method

## 1. Data model (`data/occ.sqlite3`)

```mermaid
erDiagram
    FLIGHT_LEGS ||--o{ PAX_CONNECTIONS : "inbound_leg"
    FLIGHT_LEGS ||--o{ PAX_CONNECTIONS : "outbound_leg"
    FLIGHT_LEGS {
        text leg_id PK
        text tail_id
        int seq_on_tail
        int sched_dep_min
        int sched_arr_min
        int min_turnaround_min
        int crew_report_min
        int extra_pilots
        int initial_delay_min
        text extraordinary_exempt
    }
    PAX_CONNECTIONS {
        text conn_id PK
        text inbound_leg FK
        text outbound_leg FK
        int pax_connecting
        int mct_min
        int itinerary_km
    }
```

All times are minutes after midnight in Munich local time; a negative time is the evening before. Time on the ground is **calculated from the timetable** with a window function and not stored, so it cannot contradict the schedule.

## 2. Rules

| Rule | In the model |
|---|---|
| Late aircraft | Delay carried over = arrival delay − (time on the ground − minimum turnaround) |
| Connection | Missed if the transfer time is below the minimum connecting time |
| Crew duty limit | 9 to 13 hours by start time and number of flights; 16 or 17 hours with one or two extra pilots who can rest on board |
| Commander's extension | Up to 2 hours, or 3 with extra pilots. Beyond that, the flight and the rest of that aircraft's day are cancelled |
| EU 261 amount | €250 / €400 / €600 by distance from 3 hours' delay; €300 on flights over 3,500 km if the delay is under 4 hours |
| No double payment | A connecting passenger is judged once, on arrival at the final destination |
| Exemption | No compensation for the flight delayed by air traffic control, or for its later flights and connections |

## 3. Method

1. **Scenarios.** Each random morning varies the initial delays (standard deviation 14%), turnaround overruns and flight times (8 minutes).
2. **Choosing a plan.** For each aircraft, the model tries holds of 0 to 60 minutes in 5-minute steps, with and without a spare, and takes the lowest average cost over 400 mornings.
3. **Why aircraft by aircraft is enough.** Decisions apply only to departures from Munich, and every connection arrives on a flight no decision changes. The aircraft therefore do not affect each other's cost, except by sharing the spares, which go to the aircraft where they save most. A test compares the result with a full search.
4. **Judging it.** All strategies are compared on **2,000 other mornings** that were not used to choose the plan.

Total cost = delay minutes + rebooking + expected compensation + care for cancelled passengers + spare aircraft.
