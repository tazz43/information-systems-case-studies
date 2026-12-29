# Information Systems Case Studies

**See them live, with interactive dashboards: [tazz43.github.io](https://tazz43.github.io)**

Nine case studies in Information Systems (*Wirtschaftsinformatik*), most of them set in Bavaria. Each one takes a real business or public-sector problem, models the decision behind it, and shows how far the answer can be trusted.

## Projects

| Project | Question | Main finding |
|---|---|---|
| **[Munich Airport turnarounds](munich-airport-turnarounds/)** | How many minutes must better turnaround planning recover to avoid EU 261 compensation? | Break-even at **16 minutes**; the simulated saving is €190k–€601k (80% interval) on a 20-flight stress scenario |
| **[Matchday Flow, Allianz Arena](allianz-arena-matchday-flow/)** | What are fewer empty seats and shorter queues worth over a season? | About **€270,500** a season to the club; two thirds comes from half-time ordering |
| **[PIA turnaround audit](pia-turnaround-audit/)** | Does the data support a PKR 50bn profit target for 2026? | **No.** The base case is +2.8bn and the ceiling +18.0bn; the audit logged 41 data findings |
| **[Passau flood control](passau-flood-control/)** | Which sites should scarce flood-protection resources go to first? | The best plan cuts weighted network risk by **34.9%** at the 2024 flood level; a simple "most important first" rule finds the same plan |
| **[Emergency care in Lower Bavaria](emergency-care-lower-bavaria/)** | Which measure relieves the emergency department in Passau? | Steering low-urgency patients to **116 117** does most of the work, not hospital transfers |
| **[Rail connections Munich–Passau](munich-passau-rail-connections/)** | When does it pay to hold a connecting train? | Deciding case by case gives about **2.5 times** the net time saving of always holding (15-minute limit) |
| **[Supply chain carbon costs](supply-chain-carbon-costs/)** | What will the EU carbon border levy (CBAM) cost, and when does switching supplier pay? | Costs rise from **€0.74m to €1.87m** by 2034; in 2026 switching pays below a premium of about €80 per tonne |
| **[Buy now, pay later](buy-now-pay-later-risk/)** | How accurate must a risk score be before it pays? | Break-even at an **AUC of 0.70** |
| **[Airline disruption](airline-disruption-command-is/)** | Which flights should wait for late passengers, and when is a spare aircraft worth it? | Waiting the missing minutes **plus 15** gets **84%** of the best plan's saving; a spare A350 never pays |

> **About the data:** these are models, not measured results. The operational data is largely synthetic or illustrative, while rules, prices and thresholds come from public sources where stated. Each project documents its sources, assumptions and limits in `docs/`. The emergency-care project is not for clinical use.

## What the projects cover

- **Modelling:** scenarios, break-even points and sensitivity ranges; Monte Carlo simulation in the airport, airline, matchday and PIA projects; optimisation in the Passau and airline projects
- **Data:** SQLite with views, CTEs and window functions that cross-check the Python results (airport, matchday, PIA); rule-based data-quality audit (PIA)
- **Information systems:** stakeholder and RACI analysis, data models, As-Is and To-Be processes, process mining (Passau)
- **Regulation:** EU 261, crew duty limits, CBAM, CSRD, LkSG, rail passenger rights, consumer credit

## Run a project

You only need Python 3 and no extra packages. On macOS or Linux:

```bash
cd munich-passau-rail-connections
./run_all.sh
```

This rebuilds the results and `dashboard.html`, which you can open in any browser. All of them also run on the [website](https://tazz43.github.io).

The Passau project is a small web application. Its [README](passau-flood-control/README.md) explains how to start it.

---

*Independent student projects. Not affiliated with any of the organisations named.*
