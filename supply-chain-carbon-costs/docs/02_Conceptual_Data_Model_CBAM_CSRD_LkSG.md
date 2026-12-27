# 02 — Conceptual Data Model: Unifying CBAM, CSRD ESRS E1 & LkSG

## 1. Single-Source-of-Truth Entity-Relationship Model

Instead of collecting separate spreadsheets for Customs (CBAM), Finance/Sustainability (CSRD), and Legal (LkSG), one unified **Supplier ESG Master Data Model** links procurement volume to all three regulatory outputs:

```mermaid
erDiagram
    SUPPLIER ||--o{ PURCHASE_VOLUME : supplies
    SUPPLIER ||--|| LKSG_RISK_AUDIT : assessed_by
    PURCHASE_VOLUME ||--|| CBAM_DECLARATION : triggers_if_non_eu
    PURCHASE_VOLUME ||--|| CSRD_SCOPE3_LEDGER : feeds

    SUPPLIER {
        string supplier_id PK
        string supplier_name
        string country
        bool eu_origin
        string material
    }

    PURCHASE_VOLUME {
        string volume_id PK
        string supplier_id FK
        int annual_tonnes
        float as_is_co2_per_t
        float supplier_target_co2_per_t
    }

    CBAM_DECLARATION {
        string decl_id PK
        string volume_id FK
        bool cbam_covered
        int year
        float cbam_factor
        float benchmark_tco2_per_t
        float default_markup
        float certificate_price_eur
        float certificate_cost_eur
    }

    CSRD_SCOPE3_LEDGER {
        string ledger_id PK
        string volume_id FK
        float total_tco2e
        bool primary_data_verified
    }

    LKSG_RISK_AUDIT {
        string audit_id PK
        string supplier_id FK
        bool lksg_audit_ok
        string remediation_status
    }
```

---

## 2. Regulatory Interplay Summary

- **Why CBAM Upgrades CSRD Data Quality:** Installation-specific emissions collected from non-EU steel/aluminum suppliers for EU CBAM border compliance directly replace generic spend-based proxies in **CSRD ESRS E1-6 Scope 3**. Today `64.9%` of tonnage has verified data; `100%` is the design target of the gate, not a model result.
- **Aluminum Nuance (Annex II CBAM):** Border CBAM certificates for aluminum target direct process emissions (anodes/PFCs), whereas corporate CSRD Scope 3 reporting accounts for full cradle-to-gate emissions including smelting electricity. **This dataset uses one intensity for both purposes**, so its Scope 3 figure for aluminium is too low (see `docs/05`).
