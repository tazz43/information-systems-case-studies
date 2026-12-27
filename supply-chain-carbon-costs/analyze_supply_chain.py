#!/usr/bin/env python3
"""CBAM / Scope 3 model for a Bavarian steel & aluminium supplier portfolio (standard library only).

CBAM certificates per tonne = max(0, declared intensity - CBAM factor x benchmark).
The CBAM factor falls from 97.5% (2026) to 0% (2034), so the bill grows every year.
Three levers are modelled separately:
  verified - supplier emission data is verified, so no default-value mark-up applies (information lever)
  shift    - share of non-EU tonnage moved to the portfolio's EU suppliers of the same material
  decarb   - share of the suppliers' own announced CO2 improvement that materialises (NOT an IS effect)
"""
import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
CSV_PATH = BASE / "data" / "bavaria_steel_alu_suppliers.csv"
OUT_JSON = BASE / "data" / "supply_chain_summary.json"

PRICE = 82.32  # EUR per certificate, Commission price for Q3 2026
CBAM_FACTOR = {2026: .975, 2027: .95, 2028: .90, 2029: .775, 2030: .515, 2031: .39, 2032: .265, 2033: .14, 2034: 0.0}
BENCHMARK = {"Steel": 1.370, "Aluminum": 1.42}  # steel sourced; aluminium ASSUMED (docs/05)
MARKUP = {y: {2026: .10, 2027: .20}.get(y, .30) for y in CBAM_FACTOR}  # surcharge on default values
YEARS = list(CBAM_FACTOR)
SCENARIOS = {  # shift, decarb
    "conservative": (0.30, 0.0),
    "base": (0.60, 0.0),
    "optimistic": (0.80, 0.5),
}


def load(path=CSV_PATH):
    with Path(path).open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return [{
        "id": r["supplier_id"], "name": r["supplier_name"], "country": r["country"], "material": r["material"],
        "eu": r["eu_origin"] == "yes", "cbam": r["cbam_covered"] == "yes", "t": int(r["annual_tonnes"]),
        "c0": float(r["as_is_co2_per_t"]), "c1": float(r["to_be_co2_per_t"]),
        "verified": r["primary_data_verified"] == "yes", "lksg": r["lksg_audit_ok"] == "yes",
    } for r in rows]


def certificates_per_t(intensity, material, year, verified):
    declared = intensity * (1 if verified else 1 + MARKUP[year])
    return max(0.0, declared - CBAM_FACTOR[year] * BENCHMARK[material])


def evaluate(suppliers, shift=0.0, decarb=0.0, verified=False, price=PRICE):
    """Scope 3 emissions, CBAM cost per year and tonnage moved for one lever setting."""
    intensity = {s["id"]: s["c0"] - decarb * (s["c0"] - s["c1"]) for s in suppliers}
    eu_avg = {}
    for m in BENCHMARK:
        eu = [s for s in suppliers if s["eu"] and s["material"] == m]
        eu_avg[m] = sum(s["t"] * intensity[s["id"]] for s in eu) / sum(s["t"] for s in eu)
    scope3 = moved = 0.0
    cbam = dict.fromkeys(YEARS, 0.0)
    for s in suppliers:
        c = intensity[s["id"]]
        out = s["t"] * shift if s["cbam"] else 0.0
        scope3 += (s["t"] - out) * c + out * eu_avg[s["material"]]
        moved += out
        if s["cbam"]:
            for y in YEARS:
                cbam[y] += (s["t"] - out) * certificates_per_t(c, s["material"], y, verified or s["verified"]) * price
    return {"scope3": scope3, "moved_t": moved, "cbam": cbam}


def analyze(suppliers=None):
    sup = suppliers or load()
    total = sum(s["t"] for s in sup)
    asis = evaluate(sup)

    def compare(r):
        return {
            "scope3_tco2e": round(r["scope3"]),
            "scope3_reduction_pct": round(100 * (1 - r["scope3"] / asis["scope3"]), 1),
            "moved_t": round(r["moved_t"]),
            "cbam_eur": {y: round(v) for y, v in r["cbam"].items()},
            "saving_eur": {y: round(asis["cbam"][y] - r["cbam"][y]) for y in YEARS},
        }

    scen = {}
    for name, (shift, decarb) in SCENARIOS.items():
        scen[name] = {"shift": shift, "decarb": decarb, **compare(evaluate(sup, shift, decarb, True))}

    data_only = evaluate(sup, verified=True)
    base = evaluate(sup, *SCENARIOS["base"], verified=True)
    # Extra EUR/t an EU supplier may charge before moving the volume stops paying off
    premium = {y: round((data_only["cbam"][y] - base["cbam"][y]) / base["moved_t"], 1) for y in YEARS}
    naive = sum(s["t"] * s["c0"] for s in sup if s["cbam"]) * PRICE

    return {
        "price_eur": PRICE, "years": YEARS, "cbam_factor": CBAM_FACTOR, "benchmark": BENCHMARK, "markup": MARKUP,
        "total_suppliers": len(sup), "total_tonnes": total,
        "cbam_tonnes": sum(s["t"] for s in sup if s["cbam"]),
        "suppliers_without_primary_data": sum(not s["verified"] for s in sup),
        "primary_data_share_pct": round(100 * sum(s["t"] for s in sup if s["verified"]) / total, 1),
        "lksg_audit_gaps": sum(not s["lksg"] for s in sup),
        "as_is": compare(asis),
        "scenarios": scen,
        "lever_data_verification_eur": {y: round(asis["cbam"][y] - data_only["cbam"][y]) for y in YEARS},
        "lever_shift_eur": {y: round(data_only["cbam"][y] - base["cbam"][y]) for y in YEARS},
        "break_even_premium_eur_per_t": premium,
        "naive_full_charge_eur": round(naive),
    }


if __name__ == "__main__":
    res = analyze()
    OUT_JSON.write_text(json.dumps(res, indent=2), encoding="utf-8")
    a, b = res["as_is"], res["scenarios"]["base"]
    print(f"{res['total_suppliers']} suppliers, {res['total_tonnes']:,} t ({res['cbam_tonnes']:,} t under CBAM)")
    print(f"Scope 3   : {a['scope3_tco2e']:,} -> {b['scope3_tco2e']:,} tCO2e (-{b['scope3_reduction_pct']}%)")
    for y in (2026, 2030, 2034):
        print(f"CBAM {y} : EUR {a['cbam_eur'][y]:,} -> {b['cbam_eur'][y]:,}  "
              f"(break-even EU premium EUR {res['break_even_premium_eur_per_t'][y]}/t)")
    for n, s in res["scenarios"].items():
        print(f"  {n:<12} saving 2026 EUR {s['saving_eur'][2026]:,} | 2034 EUR {s['saving_eur'][2034]:,} | Scope 3 -{s['scope3_reduction_pct']}%")
    print("levers 2026/2034: data", res["lever_data_verification_eur"][2026], res["lever_data_verification_eur"][2034],
          "shift", res["lever_shift_eur"][2026], res["lever_shift_eur"][2034], "| naive", res["naive_full_charge_eur"])
