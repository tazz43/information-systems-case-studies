# 03 — Process Redesign: As-Is Spreadsheets vs. To-Be ERP ESG Gate

## 1. As-Is Process (Reactive Annual Reporting & Hidden Border Fees)

In the As-Is state, procurement awards contracts solely on FOB/landed unit price:
- **All 7 non-EU suppliers** lack verified emission data (`35.1%` of tonnage relies on default values, which carry a mark-up); **6 of them** also have an LkSG audit gap.
- Procurement discovers the CBAM cost (**€743,516** for 2026 volumes, rising to **€1,869,623** by 2034) *after* the goods are imported.

```mermaid
flowchart LR
    A1["ERP Awards PO<br/>(Price-Only Selection)"] --> A2["Non-EU Steel/Alu Imported<br/>(7,510 t under CBAM)"]
    A2 --> A3["Year-End Excel Survey<br/>(7 Suppliers Unverified)"]
    A3 --> A4["CSRD Falls Back to<br/>High Default Proxies"]
    A4 --> A5["EUR 743,516 CBAM Cost 2026 +<br/>6 LkSG Audit Gaps"]
```

---

## 2. To-Be Process (Pre-PO ERP ESG Gate & Low-Carbon Dual Sourcing)

The To-Be Information System embeds an automated **CBAM + LkSG Dual-Gate** inside ERP supplier onboarding:
1. **Primary Data Gate:** Requires verified installation CO2e telemetry (`primary_data_verified = yes`) before long-term contracts are renewed. This removes the default-value mark-up, worth **€143,817** in 2026.
2. **Total Landed Cost (Price + CBAM):** Procurement compares `unit price + certificates per tonne × certificate price` and moves volume only while the EU premium is below break-even (**€79.9/t** in 2026). The base scenario moves **60%** of non-EU tonnage toward low-carbon EU steel/aluminum dual-sources (*Germany*, *Austria*, *Czechia*, *Poland*, *Italy*).
3. **Automated LkSG Remediation Workflow:** Tracks the `6` open supplier audit gaps to closure (process target).

```mermaid
flowchart LR
    T1["Supplier ESG Portal<br/>(Primary CO2e + LkSG Proof)"] --> T2{"LkSG & Primary<br/>Gate Passed?"}
    T2 -->|No| T3["Trigger Remediation or<br/>Dual-Source Volume Shift"]
    T2 -->|Yes| T4["ERP Compares Landed Cost<br/>(Price + CBAM Cost)"]
    T3 --> T4
    T4 --> T5["Shift 60% Non-EU Volume<br/>to Low-Carbon EU Partners"]
    T5 --> T6["Base: Scope 3 -19.0% ·<br/>CBAM -EUR 503,636 (2026)"]
```
