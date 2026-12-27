# 03 — Sources, assumptions and limitations

## 1. Sources (checked 27 December 2026)

| Source | Used for |
|---|---|
| Bundestag DIP, act implementing Directive (EU) 2023/2225, <https://dip.bundestag.de/vorgang/gesetz-zur-umsetzung-der-richtlinie-eu-2023-2225-%C3%BCber-verbraucherkreditvertr%C3%A4ge-und/325529> | BNPL now regulated as consumer credit |
| PwC Legal on the bill, <https://legal.pwc.de/en/news/articles/proposed-bill-implementing-directive-eu-2023-2225-on-credit-agreements-for-consumers-adopted> | Creditworthiness check also for BNPL and small loans |
| CJEU C-634/21 (*SCHUFA Holding*) | Scoring as an automated decision; cited from general knowledge, not checked against the judgment |

## 2. Assumptions

| Parameter | Low / base / high | Where to measure it |
|---|---|---|
| Orders, baskets, default rates, fees | CSV | **Synthetic** |
| Risk score AUC | 0.65 / 0.75 / 0.85 | **Decides the result.** Back-test on past orders |
| Rejected shoppers who still pay | 45 / 60 / 75% | A/B test at checkout |
| Margin on instant payments | 0.2 / 0.5 / 0.8% | Payment contracts |
| Financing cost | 3 / 4 / 6% a year, 30 days | Treasury |
| Risk check | €0.10 / 0.30 / 0.50 per order | Vendor quotes |

## 3. Limitations

1. The power-law curve is a common simplification; a real score has its own curve per customer group.
2. A default is a full loss: no collections income, late fees or merchant recourse.
3. One AUC applies to all groups. New guests with little history are usually harder to score.
4. Development and compliance cost are not modelled.
