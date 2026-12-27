# 01 — Bavarian Automotive Supply Chain ESG Problem & RACI Governance

## 1. Enterprise Information Systems Context

Bavarian automotive & drivetrain suppliers (including major manufacturing hubs in **Passau**, **Regensburg**, and **Dingolfing**) procure tens of thousands of tonnes of **steel** and **aluminum** across global Tier-1/Tier-2 networks. Starting **January 1, 2026**, three overlapping German and EU rule sets converge on procurement ERP systems:

1. **EU Carbon Border Adjustment Mechanism (CBAM Definitive Regime):** Importers bringing `> 50 tonnes/year` of steel or aluminum from outside the EU must obtain *Authorized CBAM Declarant* status and surrender CBAM certificates priced at EU ETS levels. Certificates cover only the emissions **above** a free-allocation benchmark; that deduction is 97.5% of the benchmark in 2026 and reaches 0% in 2034 (with 2026 import certificates purchased from February 2027 and declared by September 30, 2027).
2. **EU CSRD / ESRS E1-6 (Scope 3):** After the *Omnibus I* directive the duty covers only companies with more than 1,000 employees **and** more than €450 million turnover. Those in scope report Purchased Goods & Services (Scope 3 Cat. 1) emissions and explicitly disclose how much relies on **primary supplier data** vs. generic spend-based proxies. A smaller supplier may still be asked for this data by its customers.
3. **German LkSG (*Lieferkettensorgfaltspflichtengesetz*):** Applies to German companies with `>= 1,000` domestic employees (since Jan 1, 2024), overseen by **BAFA**, requiring risk analysis, preventive measures, and grievance channels (the statute allows fines up to 2% of global turnover). **In flux:** a 2026 amendment would drop the annual report and limit fines to serious violations. I could not confirm that it has been promulgated; check before presenting. The due-diligence duties themselves remain.

**The Core IS Problem:** Standard procurement ERPs optimize **unit price and delivery lead time**, leaving carbon intensity, CBAM border liability, and LkSG audit status trapped in disconnected spreadsheets.

---

## 2. Five-Party RACI Governance Matrix

| Organizational Stakeholder | Role in Procurement & ESG Lifecycle | Information System Touchpoint | RACI (Supplier Compliance) |
|---|---|---|---|
| **Strategic Procurement (ERP)** | Awards volume & manages dual-sourcing | Evaluates landed cost = Unit Price + CBAM Fee | **A / R** (Accountable for Sourcing) |
| **Sustainability / CSRD Office** | Compiles ESRS E1-6 Scope 3 disclosure | Tracks Primary vs. Proxy Data Quality % | **R** (Data Validation & Reporting) |
| **Customs & Trade (CBAM Declarant)** | Submits annual CBAM emissions declaration | Computes embedded tCO2e × EU ETS price | **R** (Regulatory Filing) |
| **Legal / Compliance (LkSG / BAFA)** | Enforces human rights & environmental audits | Blocks un-audited POs; logs remediation | **C** (Compliance Gatekeeper) |
| **Tier-1 Steel & Aluminum Suppliers** | Supplies verified installation carbon & audit proof | Uploads primary CO2e & LkSG certificates | **I / R** (Data Originator) |
