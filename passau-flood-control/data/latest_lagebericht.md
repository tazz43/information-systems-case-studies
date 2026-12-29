# Dreiflüsse-Leitstand: Katastrophenschutz & IS Lagebericht (Passau)
**Generated:** 2026-12-29 11:14 UTC  
**Overall Alert State:** Meldestufe 4 (Großflächige Bebauung betroffen / Katastrophenfall-Schwelle)  
**Katastrophenfall Advised:** YES (Meldestufe 4 reached at an official gauge)

## 1. Hydrological Confluence Assessment (Donau + Inn + Ilz)
- **Passau / Donau (WSV 10091008):** **998 cm** measured. The asset-risk model uses 1025 cm (+27 cm assumed confluence allowance)
- **Passau Marienbrücke / Inn:** 700 cm
- **Kalteneck / Ilz:** 335 cm
- **Shipping Status (HSW 780 cm):** SUSPENDED

### Active Official HND/LfU Impact Marks
- **630 cm (MARK_630):** Schiffspassage Hängebrücke eingeschränkt
- **700 cm (MS1):** Meldestufe 1: Meldebeginn & kleine Uferausuferungen
- **725 cm (MARK_725):** Hafengelände Racklau & Sulzsteg überflutet; Fritz-Schäffer-Promenade Wasseraustritt; Ortspitze nicht anfahrbar
- **740 cm (MS2):** Meldestufe 2: Überflutete Flächen & erste Verkehrsbehinderungen
- **770 cm (MS3):** Meldestufe 3: Einzelne Grundstücke/Keller überflutet; St 2132 Löwmühle & Parkplätze Schanzlbrücke überflutet
- **780 cm (HSW):** Höchster Schifffahrtswasserstand (HSW): Einstellung der Schifffahrt (WSV)
- **800 cm (MARK_800):** Wasseraustritt Höllgasse & Obere Donaulände
- **850 cm (MS4):** Meldestufe 4: Größere bebaute Gebiete überflutet (Katastrophenfall-Schwelle)
- **900 cm (MARK_900):** Überflutung Höllgasse, Rathausplatz & gesamte Obere Donaulände

## 2. KRITIS Infrastructure & Bridge Status
- **Critical Assets:** 12 | **High-Risk Assets:** 3
- **Mean Network Risk Index:** 0.84 | **Exposure Points:** 123,862

| Bridge / Corridor | Risk Score | Status |
|---|---:|---|
| Schanzlbrücke (B8 / B12 Hauptachse) | 0.95 (CRITICAL) | GESPERRT / UNPASSIERBAR |
| Luitpoldbrücke (Altstadt–Ilzstadt–B388) | 0.85 (CRITICAL) | GESPERRT / UNPASSIERBAR |
| Marienbrücke (Altstadt–Innstadt Verbindung) | 0.59 (HIGH) | EINGESCHRÄNKT (VORSPERRUNG) |

## 3. Prescriptive Resource Allocation Plan (Exact Search over the Risk Model)
- **Unprotected Mean KRITIS Risk:** 0.836
- **Simple Rules, Mean Risk:** alphabetical 0.770, highest direct risk first 0.772, most important first 0.642
- **Optimized Dispatch Mean Risk:** 0.642 (**-23.3%** vs. unprotected)
- **Importance-Weighted Risk Cut (the objective):** optimizer 34.9%, most important first 34.9%, alphabetical 13.0%, highest risk first 8.3%

| Rank | Sector / Asset | Barriers (m) | Pumps | Sandbags | Crews | Contribution |
|---:|---|---:|---:|---:|---:|---:|
| 1 | ILS Passau & Stadtwerke Netzleitstelle | 70 | 2 | 14 | 2 | 2.81 |
| 2 | Schanzlbrücke (B8 / B12 Hauptachse) | 90 | 2 | 18 | 2 | 2.09 |
| 3 | Umspannwerk & Pumpwerk St. Nikola (Tiefzone) | 130 | 4 | 28 | 3 | 1.62 |
| 4 | Marienbrücke (Altstadt–Innstadt Verbindung) | 80 | 2 | 16 | 2 | 1.06 |
| 5 | Universität Passau (Innstraße / Innkai) | 200 | 4 | 35 | 4 | 0.78 |
| 6 | Passau Hauptbahnhof (DB Fernverkehr / Umspannknoten) | 110 | 2 | 20 | 2 | 0.69 |

## 4. BPMN Crisis-Workflow Process Mining Audit (Synthetic Benchmark Log)
- **Cases Analyzed:** 16 | **Variants:** 12
- **Structural BPMN Conformance:** 62.5% | **Mean Fitness Score:** 90.4%
- **Total SLA Breaches:** 12 | **Mean End-to-End Cycle Time:** 468.4 min

### Top IS Redesign Recommendations
- **Pre-Stage Sandbag Logistics via Predictive HND Trigger (MS2 -> Bauhof API):** Sandbag_Logistics_Trigger breached its 110m SLA in 8 transitions (median wait 117.0m, p90 143.2m) plus rework in multi-wave surges. *Impact:* Cuts mobilization delay by ~40-55 min before MS3/MS4 crest arrival.
- **Enforce Digital BPMN Gateways in ILS Passau Dispatch UI:** 3 precedence violation(s) detected where road closures or field actions occurred out of sequence relative to SÄE_Crisis_Staff_Convene. *Impact:* Eliminates uncoordinated sector closures and improves inter-agency auditability.
- **Automate Handoff: Citizen_NINA_Warning -> Sandbag_Logistics_Trigger:** Highest bottleneck index (0.493) with median 108.5m against 110m SLA (4 breaches). *Impact:* Automated dispatch pre-alerts reduce transition tail latency (p90).