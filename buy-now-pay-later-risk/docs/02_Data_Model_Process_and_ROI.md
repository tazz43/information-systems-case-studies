# 02 — Conceptual Data Model & As-Is vs. To-Be Checkout Flow

## 1. Conceptual Data Model

```mermaid
erDiagram
    CUSTOMER_COHORT ||--o{ CHECKOUT_SESSION : initiates
    CHECKOUT_SESSION ||--|| RISK_DECISION : evaluated_by
    RISK_DECISION ||--o| PAYMENT_OUTCOME : settles_as

    CUSTOMER_COHORT {
        string segment_id PK
        string category
        string customer_tier
        float avg_basket_eur
    }
    CHECKOUT_SESSION {
        string session_id PK
        string segment_id FK
        int basket_eur
        int velocity_24h
    }
    RISK_DECISION {
        string decision_id PK
        string session_id FK
        float risk_score
        float threshold
        string payment_rail
        string reason_code
        bool human_review
    }
    PAYMENT_OUTCOME {
        string outcome_id PK
        string decision_id FK
        float merchant_fee_eur
        float default_loss_eur
        float funding_cost_eur
    }
```

## 2. As-Is vs. To-Be process

- **As-Is:** `Cart -> BNPL approval -> ship -> wait 30 days -> write-off`
- **To-Be:** `Cart -> risk score -> low risk: BNPL | high risk: instant SEPA/card -> completed or abandoned`

## 3. The model

Rejecting the riskiest share *x* of approved orders catches the share *x^a* of defaults, with *a = (1 − AUC) / AUC*. An AUC of 0.5 is a coin toss; 1.0 is perfect. Net contribution = merchant fees + margin on instant payments − default losses − financing − risk checks.

## 4. Results (`data/bnpl_summary.json`, base AUC 0.75)

| Per month | Approve fast | Fixed approval targets | Best threshold per group |
|---|---:|---:|---:|
| BNPL sales | €3,656,698 | €3,314,662 | €2,141,165 |
| Sales moved to instant payment | €0 | €205,222 | €909,320 |
| Lost sales | €0 | €136,814 | €606,213 |
| Default losses | €147,319 | €76,347 (-48.2%) | €22,899 (-84.5%) |
| **Net contribution** | **-€48,625** | **€9,252** | **€34,653** |

1. **Break-even accuracy is AUC 0.70** for the fixed approval targets. Below that the portfolio still loses money, although less than today.
2. **Accuracy matters most.** Moving the AUC from 0.65 to 0.85 changes the result by €37,262 a month, more than all other parameters combined.
3. **Some groups should not get BNPL at all.** At AUC 0.75 the best threshold for new-guest electronics, gaming and luxury reroutes every order. That is best for the BNPL provider but costs the merchant €606,213 in sales: a conflict of interest the governance model has to settle.

| Scenario | Approve fast | Fixed targets | Best threshold |
|---|---:|---:|---:|
| Conservative | -€54,636 | -€18,572 | €17,989 |
| **Base** | **-€48,625** | **€9,252** | **€34,653** |
| Optimistic | -€45,620 | €35,047 | €55,379 |

## 5. What changed from the first version

The first version reported +€53,516 a month. The lower default rates were typed into the dataset; they imply an AUC of about 0.84, which was never stated. They also fell for returning customers although nobody was rejected, instant payments earned the full BNPL fee, and financing and risk-check costs were missing.
