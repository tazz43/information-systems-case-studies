# 03 — Results and evaluation

Averages over 2,000 random mornings. "Severity" multiplies every initial delay.

## 1. Cost of each strategy

| Severity | Do nothing | Wait the exact minutes | Wait, plus 15 min | Best holds | Best holds + spares |
|---:|---:|---:|---:|---:|---:|
| 1.0 | €120,514 | €103,366 | €89,435 | **€83,653** | €83,653 |
| 1.2 | €164,353 | €156,451 | €150,062 | €132,911 | **€129,764** |
| 1.4 | €214,771 | €206,643 | €198,019 | €194,267 | **€174,805** |
| 1.6 | €262,192 | €251,935 | €242,619 | €241,587 | **€206,596** |

Both rules of thumb wait only if a connection is short by 30 minutes or less.

- **The margin matters more than the optimiser.** In the base case the rule with a margin gets 84% of the best plan's saving; the rule without one gets 47%.
- **The optimiser is not always far ahead.** At severity 1.6 the best holds beat the rule of thumb by only about €1,000. What the rule cannot do is decide on a spare aircraft.
- **Two holds reach the 60-minute limit** in the base case (Lisbon and Istanbul). The model would wait longer, which is a sign that it undervalues the passengers who are kept waiting.

## 2. When is a spare aircraft worth it?

Most a spare could cost before it stops paying:

| Severity | Best A320 use (LH204 to Madrid) | Best A350 use (LH452 to Los Angeles) |
|---:|---:|---:|
| 1.0 | €10,157 | €2,147 |
| 1.2 | €18,144 | €2,467 |
| 1.4 | €32,692 | €2,648 |
| 1.6 | €49,999 | €3,224 |
| *Assumed cost* | *€14,000* | *€22,000* |

The A320 has 40 minutes on the ground and flies twice more that day, so it passes on nearly all of its delay. The A350 has 190 minutes on the ground, which absorbs most of the delay without help. **Slack in the timetable does the job of a spare aircraft.**

## 3. What if the assumptions are wrong? (severity 1.0, 500 mornings)

| Change | Best plan saves | A320 spare used? |
|---|---:|---|
| Base | €36,810 | No |
| Delay cost halved | €41,999 | No |
| Delay cost doubled | €32,892 | Yes |
| €166 per minute for every aircraft | €39,822 | Yes |
| Only 25% claim compensation | €25,647 | No |
| Everyone claims | €67,853 | No |
| Holds limited to 30 minutes | €28,783 | No |

Holding selected flights pays in every case. Whether the A320 spare pays depends on the cost of a minute of delay, the number to measure first.
