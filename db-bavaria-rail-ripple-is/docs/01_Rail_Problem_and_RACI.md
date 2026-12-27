# 01 — Bavarian Rail Delay Ripple & Fahrgastrechte Governance

## 1. The Rail Operations Information Systems Problem

Along Bavaria's busy **München Hbf – Landshut – Plattling – Passau Hbf / Regensburg** rail corridor, a single 11-to-45 minute primary train delay ripples outward across tightly scheduled 5–10 minute transfer buffers:

- **As-Is (depart on schedule):** Connecting trains leave without weighing the effect on transfer passengers. In the synthetic dataset **1,035 transfer passengers** at 16 connections miss their train; refund exposure is **€20,604**.
- **To-Be (hold-or-depart decision support):** Live delay data gives the hold each connection needs. The system recommends holding only if the passenger-minutes saved exceed the minutes lost on the waiting train and the trains behind it.

**The key constraint:** a connection is saved only if the hold covers *primary delay minus transfer buffer*. In this data that is **5 to 35 minutes**, so short standard holds rarely help.

## 2. Stakeholder RACI Matrix

| Stakeholder | Operational Role | IS Touchpoint | RACI |
|---|---|---|---|
| **DB Netz / InfraGO (LeiDis)** | Track & signal slot control | Publishes live delay & track conflicts | **R** |
| **DB Regio Bayern & Fernverkehr** | Operates `RE 3` & `ICE` trainsets | Decides on the hold recommendation | **A / R** |
| **Station Dispatchers (Landshut, Plattling, Passau)** | Manages platform transfers | Displays synchronized platform alerts | **R** |
| **DB Navigator / Passenger Info** | Live traveler notifications | Announces lifted *Zugbindung* (`≥20m`) | **I** |
| **Servicecenter Fahrgastrechte** | Processes `25% / 50%` refunds | Audits `60 / 120 min` delay claims | **C** |
