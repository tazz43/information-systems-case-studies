# 05 — Sources, Assumption Register, Limitations & Research Roadmap

## 1. Sources

| ID | Source | Used for | What was verified |
|---|---|---|---|
| S1 | FC Bayern, *FAQ ticket exchange* — <https://fcbayern.com/en/tickets/info/faq-ticket-exchange> | Zweitmarkt rules | Who can list; buyer pays day price + **15%** advance booking fee + system fee (**€5** up to €150, **€8** above); seller credited pro-rata season price; trading closes **3 h** before kick-off; sold ticket blocked at entry; no seller fee stated |
| S2 | FC Bayern, *All games oversubscribed, record demand for Bundesliga games* (Aug 2026) — <https://fcbayern.com/de/news/2026/08/alle-spiele-ueberbucht-rekord-anfrage-auf-bundesliga-spiele-des-fc-bayern> | Demand | **Over 330,000** requests for the Dortmund home game; at least **twice** as many requests as seats for every home match; Dortmund, Stuttgart, Schalke and Frankfurt higher still |
| S3 | Bundesliga.com, *Bayern record demand, 2025/26* — <https://www.bundesliga.com/en/bundesliga/news/bayern-munich-record-demand-tickets-home-games-2025-26-allianz-arena-33200> | Capacity | **75,024** capacity; sold out for every competitive match since opening (club statement) |
| S4 | SGSA (UK Sports Grounds Safety Authority), *Ingress* — <https://sgsa.org.uk/physical-factors/circulation/ingress/> | Entry rate | Upper limit **660 persons per entry point per hour** (Green Guide) |
| S5 | IFAB, *Law 7: duration of the match* — <https://theifab.com/laws/latest/the-duration-of-the-match> | Half-time | Interval **not exceeding 15 minutes** |
| S6 | FC Bayern, *Prices and concessions* — <https://fcbayern.com/de/tickets/info/preise-und-ermaessigungen> | Prices | Bundesliga 2026/27, full price per category: **€80 / 70 / 50 / 40 / 15**; same for all Bundesliga opponents |
| S7 | Oracle Food and Beverage, *concession wait-times study* (2019) — <https://www.oracle.com/corporate/pressrelease/concession-wait-times-043019.html> | Context only | Vendor-commissioned online survey, 2,000+ fans (403 in Germany): 59% say they would spend more if waits were halved; 10 min maximum acceptable wait; 74% would use an express pick-up line. **Stated preferences, not measured effects** |
| S8 | FC Bayern, *Bundesliga fixture list 2026/27* — <https://fcbayern.com/de/news/2026/07/bundesliga-spielplan-2026-27-des-fc-bayern-steht-fest>; kick-off times: <https://fcbayern.com/de/news/2026/09/bundesliga-partien-des-fc-bayern-bis-spieltag-11-angesetzt> | Fixtures | 17 home fixtures with matchdays and date windows; kick-off times known for 5 of them |
| S9 | Die Falsche 9, *Bundesliga attendance 2025/26* — <https://www.diefalsche9.de/2025-26/bundesliga-zuschauer-und-auswaertsfahrer/> | Observability | Bayern 2025/26: average announced attendance **75,000**, utilisation 100% (as of 18 May 2026). *Announced* attendance does not reveal how many ticket holders actually enter |

## 2. What is real, what is assumed

**Sourced (6 parameters):** capacity, advance booking fee, the two system fees, half-time length, entry-rate limit. Also real: the **fixture list**, **prices** and **demand statements**.
**Assumed (33 parameters):** everything that describes behaviour or equipment. Each has a low/base/high range in `data/parameters.csv`, and the dashboard's *Evidence & assumptions* tab lets you change them.

Key assumptions and why they are plausible but unverified:

| Assumption | Base (range) | Why it is an assumption |
|---|---|---|
| No-show rate | 4% (2–7%) | Announced attendance is tickets sold (S9); actual scans are club-internal |
| Listing rate today / with system | 30% / 55% | Exchange statistics are not published |
| Entry points / realised rate | 190 / 500 per h | Not found in public sources; calibrated for a plausible late-entry share (about 10%) |
| Share of fans buying at half-time | 25% (18–35%) | POS data not public. **Most influential assumption** |
| Walk-up positions / service time | 15 per 1,000 / 50 s | Calibrated so about a quarter of sales are lost today |
| Mobile adoption / basket uplift | 30% / +8% | Only vendor *stated-interest* surveys exist (S7) |
| Club share of concession sales | 25% (15–35%) | Concession contract not public |
| Seat mix of resold tickets | Average €49.25 | Real category prices under an assumed mix (10/20/30/25/15%) |
| Seller credit | 100% of day price | The exchange credits the pro-rata *season* price (unknown ratio); 100% is the conservative end |

## 3. Limitations

1. **No measured effect.** Nothing here shows what the levers actually achieve; the lever values are design targets. The model shows what they would be worth and how sensitive that is.
2. **Gross is not profit.** Concession sales are reported as gross; club value applies an assumed net share.
3. **System fee excluded.** Who receives it is not public.
4. **Baseline unknown.** Whether mobile ordering or gate guidance already exists is unverified; today's performance is a calibrated assumption.
5. **Fluid, not individual.** No randomness within a match, no stadium geometry; validated only for the half-time stage against a stochastic simulation (mildly pessimistic).
6. **One season, league matches only.** No cup, European or weather effects; kick-off times are known for 5 of 17 matches.
7. **Not affiliated.** Independent student case study using public information; it makes no claim about the club's actual systems or finances.

## 4. Roadmap: from case study to research

1. **Measure first the two dominant numbers** (half-time buying rate; kiosk service capacity) from POS logs. Replace their ranges with distributions.
2. **Measure the no-show rate** from scan data versus issued tickets, by day type and opponent. Test the multipliers.
3. **Run a pilot** (mobile ordering in selected sectors; reminder prompts for listing) and estimate adoption, basket uplift and listing response with a proper comparison group.
4. **Add queue sensing** to observe abandonment: POS logs cannot see fans who give up.
5. **Extend the model** with stochastic arrivals and sector geometry; add the cost side (app, lanes, staffing) to compute a net business case.
6. **Frame the research question** (information systems): *how does information timing (a reminder before the 3-hour cut-off) change supply in a two-sided market with a binding supply constraint?* The oversubscribed exchange is a clean setting for it.
