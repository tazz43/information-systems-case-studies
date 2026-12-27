# Matchday Flow — Allianz Arena, Bundesliga 2026/27

An **Information Systems (Wirtschaftsinformatik)** case study. On an oversubscribed matchday (75,024 seats, at least twice as many requests as seats for every home game),
value and fan time leak through three flows: **empty seats** (no-shows), **gate queues** and **half-time kiosk queues**.
The project models four information-system levers on the **17 real Bundesliga home fixtures of 2026/27** and asks what they are worth and what the answer depends on.

> Independent student case study built from public information; not affiliated with FC Bayern München AG.
> Fixtures, prices, capacity, exchange fees and half-time length are **sourced**. Behavioural and equipment parameters are **assumed ranges** (`data/parameters.csv`) that the club's own systems could measure.

## Headline results (reproducible with `./run_all.sh`)

| Base scenario (17 matches) | Result |
|---|---|
| **Club value** (Zweitmarkt booking fees + assumed club share of concessions) | **€270,510** a season (Monte Carlo median €320,267, 80% interval €187,072–€480,952) |
| Gross concession sales | +€747,433 (+28.7%) — *gross, not profit* |
| Seats recovered through the official exchange | 11,323 (empty seats per match 2,161 → 1,495) |
| Gate wait / fans entering after kick-off | 4.1 → 0.6 min / 9.5% → 0% |
| Half-time sales lost to queues | 23.5% → 4.8% |
| Fan-hours saved | 76,164 |

Three findings that go beyond the totals:

1. **Two thirds of the value comes from the half-time lever** — and it needs matching pick-up capacity: adoption beyond about 40% makes queues worse again.
2. **Mobile ordering is an alternative to building kiosks:** matching its effect with walk-up positions alone would take about **589** more across the stadium.
3. **The answer rests on a few measurable numbers:** the half-time buying rate and kiosk service capacity matter most, and both sit in the club's POS data (see `docs/05`).

## What is in the folder

| Path | Purpose |
|---|---|
| `matchday_model.py` | Engine: seat, gate and half-time models; scenarios, lever attribution, tornado, Monte Carlo, break-even curves, stochastic cross-check (stdlib only) |
| `build_db.py`, `sql/` | SQLite reporting layer (views, CTEs, window functions) that **cross-checks the SQL against the Python model** |
| `build_dashboard.py`, `templates/` | Generates the standalone `dashboard.html` (data and a JavaScript port of the model embedded) |
| `dashboard.html` | Double-click to open: lever sliders, 17-match table, three-flow charts, evidence tab, editable assumption register, fee calculator |
| `data/parameters.csv` | **The assumption register**: every parameter with range, SOURCED/ASSUMED tag and source |
| `data/fixtures_2026_27.csv`, `data/price_categories.csv` | Real fixtures and prices |
| `data/summary.json`, `data/match_results.csv`, `data/matchday.db` | Generated outputs |
| `docs/01`–`05` | Problem and governance · architecture and data model · models and method · results · **sources, assumptions and roadmap** |

## Run it

```bash
./run_all.sh          # model -> SQL layer (with cross-check) -> dashboard
open dashboard.html   # or double-click
```

Requires only Python 3 (standard library). Everything is deterministic (fixed seeds).

## How to read it

Start with `docs/01` for the case, `docs/04` for the results and `docs/05` for what is sourced versus assumed. In the dashboard, try changing an assumption in *Evidence & assumptions* and watch the season model respond.
