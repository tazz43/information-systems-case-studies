# 05 — Sources, assumptions and limitations

## 1. Sources (checked 27 December 2026)

| ID | Source | Used for |
|---|---|---|
| S1 | GreenSutra, *CBAM free allocation adjustment in 2026*, <https://greensutra.in/news/cbam-free-allocation-adjustment-2026/> (cites Implementing Regulation (EU) 2025/2620) | Formula, CBAM factor 2026–2034, steel benchmark 1.370 (CN 7208), worked example used as a unit test |
| S2 | European Commission, *Price of CBAM certificates*, <https://taxation-customs.ec.europa.eu/carbon-border-adjustment-mechanism/price-cbam-certificates_en> | 2026 prices: Q1 €75.36, Q2 €75.28, Q3 **€82.32** |
| S3 | Regulation Tomorrow, *Omnibus I*, <https://www.regulationtomorrow.com/2026/02/omnibus-i-csrd-and-cs3d-simplification-council-of-european-union-adopts-final-text-t-simplify-sustainability-reporting-and-due-diligence-requirements/> | CSRD scope |
| S4 | Bundestag, <https://www.bundestag.de/dokumente/textarchiv/2026/kw03-de-lieferketten-1136308> | LkSG amendment, first reading January 2026 |

S1 is a secondary source. The benchmark was not checked against Regulation 2025/2620 itself.

## 2. Assumptions

| Assumption | Value | Comment |
|---|---|---|
| Supplier volumes and CO2 intensities | CSV | **Synthetic** |
| Aluminium benchmark | 1.42 tCO2e/t | **Not verified.** Look up CN 7601 in Regulation 2025/2620 |
| Mark-up on default values | 10% (2026), 20% (2027), 30% (from 2028) | 2026 confirmed by S1; later years to be confirmed |
| Certificate price to 2034 | €82.32 constant | Not a forecast; costs scale in proportion |
| EU replacement intensity | Volume-weighted average of the portfolio's EU suppliers | Assumes they have spare capacity |
| Volume moved | 30 / 60 / 80% | Management choice, not a prediction |

## 3. Limitations

1. **Real default values can be much higher** than the intensities here (S1 uses 4.28 tCO2e/t for Indian hot-rolled steel). The value of verified data is probably understated.
2. **Aluminium Scope 3 is understated.** Cradle-to-gate primary aluminium including smelting electricity is far above the 2.2–2.75 tCO2e/t used here.
3. **No cost side.** EU price premium, switching cost and system cost are not modelled; the break-even premium shows what the first may be.
4. **Carbon prices paid abroad** would reduce the CBAM cost and are not deducted.
5. **LkSG gaps and data coverage** are counted, not predicted. "Zero gaps" is a target.
