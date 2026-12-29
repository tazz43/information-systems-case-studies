# 01 — Problem and governance

## 1. The information problem

A late aircraft causes three problems at once, and each is visible to a different team:

1. **Aircraft:** the same plane flies again later, so the delay moves to the next flight.
2. **Passengers:** people with a short transfer miss their next flight, unless it waits.
3. **Crews:** a delayed crew may reach its legal duty limit, and the flight is cancelled.

Each remedy also costs something. Holding a flight delays everyone on it and the rest of that aircraft's day. A spare aircraft costs money each time it is used. The control centre needs one view that puts all of this in euros.

## 2. Process

```mermaid
flowchart LR
    A["Delay reported"] --> B["Join aircraft, crew and<br/>connection data"]
    B --> C["Estimate the cost of<br/>doing nothing"]
    C --> D["Compare hold lengths<br/>and spare aircraft"]
    D --> E{"Duty manager<br/>decides"}
    E -->|accept| F["Inform dispatch, crew control<br/>and passenger service"]
    E -->|reject| G["Record the reason"]
    F --> H["Compare result with estimate"]
    G --> H
```

The tool recommends; a person decides. Without the shared view, each team would run its own version of this process on its own data.

## 3. RACI for the recovery decision

| Task | Duty manager | Aircraft dispatch | Crew control | Passenger service | Maintenance |
|---|---|---|---|---|---|
| Estimate repair time | I | C | I | I | **A/R** |
| Check crew hours | I | C | **A/R** | I | – |
| Report connections at risk | I | I | – | **A/R** | – |
| Decide on holds and spares | **A/R** | C | C | C | C |
| Carry out an aircraft swap | A | **R** | R | I | C |
| Rebook passengers | A | I | – | **R** | – |
