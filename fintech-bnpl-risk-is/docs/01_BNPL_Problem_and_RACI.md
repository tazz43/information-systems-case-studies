# 01 — BNPL Checkout Risk Problem & RACI Governance

## 1. The FinTech Information Systems Problem

"Buy Now, Pay Later" (**BNPL** — e.g., *Pay in 30 Days* or *3-Month Installments*, popularized by Klarna and PayPal) dramatically boosts checkout conversion, especially for guest shoppers. However, treating every cart identically creates a **classic Information Systems failure**:

- **As-Is (approve fast):** New-guest and high-velocity groups default at `4.2%–11.5%`. Across `16,100` synthetic monthly orders (€3.66M of sales), **€147,319 in default losses exceed €110,716 in merchant fees**. After financing cost the result is **-€48,625 a month**.
- **To-Be (score, then route):** The checkout scores each order. Risky orders are offered instant SEPA or card instead of BNPL. This cuts losses, but some shoppers leave and the instant payment earns a much lower fee.

**The question this creates:** how accurate must the risk score be before the redesign pays?

### Legal context (checked 27 December 2026)

- **Consumer Credit Directive (EU) 2023/2225** applies from **20 November 2026** and brings BNPL into scope, including a creditworthiness assessment. Germany's implementing act is BGBl. 2026 I Nr. 139. "Approve fast" is therefore a historical baseline, not a choice. Whether plain invoice purchase is exempt was not confirmed; read the act.
- **GDPR Art. 22:** an automated score that decides whether a shopper gets credit can be an automated decision (CJEU C-634/21, *SCHUFA*). The process needs a legal basis, an explanation and a human review route.

## 2. Stakeholder RACI Matrix

| Stakeholder | Business Role | IS Responsibility | RACI |
|---|---|---|---|
| **E-Commerce Merchant** | Sets margin targets & checkout UX | Consumes approval conversion vs. fee reports | **I / C** |
| **Checkout Risk Engine (IS)** | Real-time scoring (<150 ms) | Assigns `Green (BNPL)` vs. `Amber (SEPA Step-Up)` | **A / R** |
| **Payment & Fraud Ops** | Investigates velocity spikes | Tunes risk thresholds & chargeback rules | **R** |
| **Credit Bureau / Open Banking** | External PSD2 / Schufa-style signals | Supplies instant solvency telemetry | **I** |
| **Customer Support / Collections** | Manages payment reminders | Handles dunning & installment restructuring | **C** |
