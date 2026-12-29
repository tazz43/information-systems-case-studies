# 04 — Sources, assumptions and limitations

## 1. Sources (checked 29 December 2026)

| Source | Used for |
|---|---|
| Regulation (EU) 965/2012, ORO.FTL.205 as inserted by Regulation (EU) 83/2014, <https://www.legislation.gov.uk/eur/2014/83/annex/II> (UK-retained text; EUR-Lex not checked) | Duty limits by start time; 2- and 3-hour extension |
| CS FTL.1.205(c)(2), UK CAA copy, <https://regulatorylibrary.caa.co.uk/965-2012/Content/AMC/CS%20FTL%201%20205%20Flight%20duty%20period.htm> (read as a search extract only) | 16 and 17 hours with extra pilots and a class 1 rest area |
| Regulation (EC) 261/2004, Art. 7 (from general knowledge; text not re-read) | Compensation amounts and the 50% reduction |
| European Commission, 15 June 2026, <https://transport.ec.europa.eu/news-events/news/commission-welcomes-landmark-agreement-revised-air-passenger-rights-2026-06-15_en> | A reform of EU 261 has been agreed. **Not modelled** |
| Council document WK 3879/2026, <https://data.consilium.europa.eu/doc/document/WK-3879-2026-INIT/en/pdf>, citing EUROCONTROL (search extract only) | €166 per minute at the gate, used as a sensitivity case |

Distances are great-circle distances calculated from airport coordinates.

## 2. Assumptions

| Assumption | Base | Comment |
|---|---|---|
| Timetable, passengers, delays, connections | CSV | **Synthetic** |
| Cost of a minute of delay | €40 (A320), €100 (A350) | **Decides whether a spare pays.** Excludes compensation and rebooking, which are counted separately. The €166 average includes some passenger costs, so using it counts part of them twice |
| Cost of using a spare | €14,000 / €22,000 | Per use. Excludes the cost of keeping a spare available |
| Passengers who claim | 45% | Unverified |
| Rebooking per passenger | €180–320 | Unverified |
| Missed connection | Full EU 261 amount | Assumes arrival at least 4 hours late |
| Extra pilots | 2 from Asia, 1 to Los Angeles, 0 to New York | Typical pattern, not checked against an airline |

## 3. Limitations

1. One morning, seven aircraft, eight connections. Findings may not carry over to a full network.
2. Goodwill is not priced: passengers kept waiting on a held flight cost nothing beyond the delay minutes. This favours long holds.
3. Not modelled: slots, gates, night curfews, weekly duty and rest limits, later flights with free seats.
4. Whether a later flight of a delayed aircraft is also exempt from EU 261 is a legal question; the model assumes it is.
5. In the base plan, holding LH502 pushes its crew 40 minutes past the normal limit on the way back. That is legal only with the commander's agreement, which is meant for unforeseen events; the model does not charge for it.
6. Next step for real evidence: replay recorded disruption days and compare the plan with what the control centre did.
