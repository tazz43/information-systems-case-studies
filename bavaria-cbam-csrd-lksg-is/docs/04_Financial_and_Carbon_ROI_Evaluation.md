# 04 — Results: what CBAM costs and when moving volume pays

All figures come from [`analyze_supply_chain.py`](../analyze_supply_chain.py) and the synthetic 16-supplier portfolio (21,400 t/year, 7,510 t under CBAM). Certificate price: €82.32, held constant.

## 1. CBAM cost with today's sourcing

| Year | CBAM factor | Cost today | Base scenario | Avoided | Break-even EU premium |
|---|---:|---:|---:|---:|---:|
| 2026 | 97.5% | €743,516 | €239,879 | €503,636 | **€79.9/t** |
| 2028 | 90% | €1,095,648 | €265,679 | €829,969 | €88.4/t |
| 2030 | 51.5% | €1,426,737 | €398,114 | €1,028,623 | €132.5/t |
| 2034 | 0% | €1,869,623 | €575,269 | €1,294,354 | €191.5/t |

The cost more than doubles by 2034 with no change in purchasing, because the free-allocation deduction disappears.

## 2. Which lever does what (base scenario)

| Lever | 2026 | 2034 | Who controls it |
|---|---:|---:|---|
| Verified emission data (no mark-up) | €143,817 | €431,451 | The information system |
| Moving 60% of non-EU volume | €359,819 | €862,903 | Procurement, if the price premium allows |

The avoided CBAM cost is **not profit**. EU material usually costs more. Moving volume pays only while the extra price per tonne stays below the break-even premium above.

## 3. Scenarios

| Scenario | Volume moved | Supplier CO2 improvement | Avoided 2026 | Avoided 2034 | Scope 3 |
|---|---:|---:|---:|---:|---:|
| Conservative | 30% | 0% | €323,727 | €862,903 | -9.5% |
| **Base** | 60% | 0% | **€503,636** | **€1,294,354** | **-19.0%** |
| Optimistic | 80% | 50% | €676,590 | €1,635,003 | -38.1% |

The base scenario credits no supplier decarbonisation: a data gate can redirect orders, but it does not change how a mill makes steel.

## 4. What changed from the first version

The first version charged every tonne of CO2 at €75 (€1,310,288) and reported €979,372 saved. That ignored the free-allocation deduction, counted the suppliers' own CO2 improvements as an effect of the system, and did not mention the EU price premium.
