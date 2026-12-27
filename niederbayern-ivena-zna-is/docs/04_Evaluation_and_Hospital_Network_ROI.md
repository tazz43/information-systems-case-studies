# 04 — Results: which measure helps, and when is a transfer worth it?

From [`analyze_emergency_routing.py`](../analyze_emergency_routing.py) and 24 synthetic cases. *Time to doctor* = extra transport + wait.

## 1. Measures added one at a time

| | Today | + 116 117 | + pre-alert | + transfers | Transfers only |
|---|---:|---:|---:|---:|---:|
| Waits above triage target | 20 of 24 | 12 of 18 | **9 of 18** | 9 of 18 | 13 of 24 |
| Red/orange: time to doctor | 17.1 min | 12.6 min | **8.8 min** | 8.8 min | 13.7 min |
| Yellow: time to doctor | 41.2 min | 30.1 min | 30.1 min | 30.1 min | 33.0 min |
| Cases at Klinikum Passau | 20 | 14 | 14 | 14 | 15 |
| Patients transferred | 0 | 0 | 0 | **0** | 5 |

1. **Steering low-urgency patients to 116 117 does most of the work.** It frees capacity for everyone and nobody travels further.
2. **Transfers are the fallback, not the main measure.** Once 116 117 steering works, waits in Passau are short enough that extra ambulance time outweighs them. Without steering, 5 transfers pay off.
3. **Half of the remaining waits still miss their target.** These measures alone do not solve the problem.

## 2. How sensitive is this?

| Change | Above target | Red/orange | Transfers |
|---|---:|---:|---:|
| Base | 9 of 18 | 8.8 min | 0 |
| Each case affects occupancy half as much | 10 of 18 | 10.9 min | 1 |
| Each case affects occupancy 1.5 times as much | 3 of 18 | 6.5 min | 0 |
| Extra transport halved | 8 of 18 | 8.0 min | 1 |
| Extra transport 1.5 times | 9 of 18 | 8.8 min | 0 |

## 3. What changed from the first version

The first version reported 100% target compliance. Its To-Be waits were typed into the dataset, and ambulance time was missing. Its four urgent transfers would have been slower, and one went to a hospital this model does not treat as capable:

| Case | Sent to | Wait in Passau | Transport + wait there |
|---|---|---:|---:|
| NB-13 Stroke, **Red** | Rotthalmünster | 14 min | **30 min** |
| NB-04 Stroke, Orange | Rotthalmünster | 28 min | **38 min** |
| NB-05 Cardiac, Orange | Deggendorf | 26 min | **49 min** |
| NB-19 Trauma, Orange | Vilshofen (not treated as a trauma centre here) | 25 min | **30 min** |

Klinikum Passau has all of these specialties itself, so diverting past it delayed care.
