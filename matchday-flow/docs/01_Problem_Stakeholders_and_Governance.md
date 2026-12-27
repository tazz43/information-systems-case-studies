# 01 — Problem, Stakeholders & Governance

## 1. The case in one paragraph

Allianz Arena has **75,024** seats for Bundesliga matches and the club reports that every competitive match since the arena
opened has been sold out (S3). The 2026/27 season is oversubscribed at least twofold for **every** home match, and over **330,000**
requests were made for the Dortmund game alone (S2). That makes the matchday a *flow-management* problem, not a demand
problem. Three flows leak value or fan time on every match:

| Flow | What happens | What the information system can change |
|---|---|---|
| **Seats** | A ticket is paid for, but the seat stays empty (a *no-show*) | Prompt holders to list the seat on the official **Zweitmarkt** before trading closes (3 h before kick-off, S1) |
| **Gates** | Fans arrive in a wave and queue; some enter after kick-off | Live gate guidance (spread load across entry points) and early-arrival incentives (spread load over time) |
| **Half-time** | About 15 minutes, a burst of fans at the kiosks, and sales lost to queues | **Mobile pre-order and pick-up**, taking buyers out of the walk-up queue |

The project asks: **what are these four information-system levers worth over the 17 Bundesliga home matches of 2026/27, which assumptions does the answer depend on, and what must be measured first?**

## 2. What exists already (so the project does not claim to invent it)

- The club already runs an **official ticket exchange** (S1). Season-ticket holders can list unused seats for home games; trading is open until three hours before kick-off; the buyer pays the day-ticket price plus a **15% advance booking fee** and a **system fee** (€5 up to €150, €8 above); the seller is credited the pro-rata season-ticket price; a resold barcode is blocked at entry with the note "Ticket Exchange". The exchange is not an official channel for viagogo or StubHub, and the club advises against them.
- Matchday **prices** for 2026/27 are published per category: €80, €70, €50, €40 and €15 for full-paying adults (S6), identical for all Bundesliga opponents.
- Whether the arena already offers mobile food ordering was **not verified**. The baseline in this project is therefore *assumed* to have walk-up kiosks only.

The levers modelled are therefore **improvements** (more seats listed in time; guidance; pre-ordering), not the creation of an exchange.

## 3. Stakeholders and RACI (author's proposal)

| Stakeholder | Role in the matchday system | RACI |
|---|---|:---:|
| **Club ticketing** | Exchange rules, fees, seat release, entry blocking of resold barcodes | **A** |
| **Stadium operations** | Gates, security, live crowd guidance | **R** |
| **Catering partner** | Kiosks, pick-up lanes, order fulfilment | **R** |
| **Digital / app team** | Listing, ordering and notification flows | **R** |
| **Data protection** | Consent, retention, purpose limitation for push and location-linked data | **C** |
| **Members and fans** | List unused seats, arrive early, pre-order | **I** |

> The RACI is this project's proposal, not a published governance document.

## 4. Who gains, who pays: the governance question

| Party | Gains | Pays / bears |
|---|---|---|
| Club | Booking fees (15% of resold seats), share of concession sales | Build and run the app, gate guidance, exchange tooling |
| Catering partner | Gross sales (+€747k at base) | Pick-up lane staffing and equipment |
| Fans | Time (about 76,000 fan-hours a season), seats for non-holders, fewer late entries | Consent to notifications |
| Non-holders on the waiting list | About 11,000 additional seats resold across the season | — |

The club does not receive concession sales directly in this model: it receives an assumed **25%** net share (a parameter with a wide range).
If the caterer gains most of the sales uplift while the club funds the system, the contract between them decides whether the project is
attractive. That is a governance finding the model surfaces but cannot settle (see doc 05).
