# BI AI Audit Harness — Consolidated Report

- **Generated (UTC):** `2026-12-31T06:53:32+00:00`
- **Overall Status:** **`WARN`**

## Summary by Auditor

| Auditor | Status | PASS | WARN | FAIL | SKIP |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `bi-etl-auditor` | **WARN** | 24 | 1 | 0 | 0 |
| `bi-design-auditor` | **WARN** | 9 | 1 | 0 | 0 |
| `bi-reconciliation-auditor` | **WARN** | 14 | 1 | 0 | 0 |

## Python Ground-Truth KPIs

| Metric | Value |
| :--- | ---: |
| Total Transactions | `5,000` |
| Gross Revenue | `15,475,171.72` |
| Net Revenue | `14,301,903.15` |
| Total Profit | `3,826,314.67` |
| Profit Margin % (Weighted) | `26.75%` |
| Avg Order Value (AOV) | `2,860.38` |
| YoY Comparable % (Oct–Aug) | `+7.85%` |
| MoM Comparable % (Aug vs Jul) | `-3.86%` |
| Active Customers | `200` |
| Repeat Customer Rate | `100.0%` |
| Pre-Join Anomaly Count | `996` |
| Negative Profit Count | `0` |

## bi-etl-auditor (`WARN`)

| Status | Check | Details |
| :--- | :--- | :--- |
| **PASS** | `sql_assertions_present` | sql\03_quality_checks\01_data_quality_assertions.sql contains 10 ASSERT checks. |
| **PASS** | `gold_ml:pred_sales_forecast.csv` | Valid schema with 26 rows and 10 columns. |
| **PASS** | `gold_ml:pred_customer_segments.csv` | Valid schema with 200 rows and 11 columns. |
| **PASS** | `gold_ml:pred_discount_breakeven.csv` | Valid schema with 12 rows and 8 columns. |
| **PASS** | `raw_schema:customers.csv` | Clean schema (7 cols, 200 rows). |
| **PASS** | `raw_schema:products.csv` | Clean schema (6 cols, 50 rows). |
| **PASS** | `raw_schema:stores.csv` | Clean schema (4 cols, 5 rows). |
| **PASS** | `raw_schema:transactions.csv` | Clean schema (8 cols, 5000 rows). |
| **PASS** | `pk_unique:customers.CustomerID` | rows=200, unique=200, nulls=0, duplicates=0 |
| **PASS** | `pk_unique:products.ProductID` | rows=50, unique=50, nulls=0, duplicates=0 |
| **PASS** | `pk_unique:stores.StoreID` | rows=5, unique=5, nulls=0, duplicates=0 |
| **PASS** | `pk_unique:transactions.TransactionID` | rows=5000, unique=5000, nulls=0, duplicates=0 |
| **PASS** | `referential_integrity:tx->customer` | 0 orphan Transaction rows referencing missing customer ID. |
| **PASS** | `referential_integrity:tx->product` | 0 orphan Transaction rows referencing missing product ID. |
| **PASS** | `referential_integrity:tx->store` | 0 orphan Transaction rows referencing missing store ID. |
| **PASS** | `numeric_domain_validity` | 0 rows outside valid numeric bounds (qty>0, price>0, cost>=0, 0<=disc<1). |
| **PASS** | `partial_months_flagged` | Partial boundary months confirmed: {'2023-09': 145, '2025-09': 49} (excluded from YoY & Full-Month visuals). |
| **WARN** | `anomaly_pre_join_purchases` | 996 transactions occurred before customer JoinDate (surfaced on Page 5 Data Quality). |
| **PASS** | `anomaly_negative_profit` | 0 transactions with negative profit. |
| **PASS** | `regional_store_balance` | Stores per region: {'East': 2, 'North': 1, 'South': 1, 'West': 1} (normalizing East with 2 stores is required). |
| **PASS** | `customer_homonyms_info` | 2 customer rows share a First+Last name (must always key by CustomerID, never name). |
| **PASS** | `sum_of_parts:category` | Sum of category Net Revenue diff vs total = 0.000000 |
| **PASS** | `sum_of_parts:payment_method` | Sum of payment_method Net Revenue diff vs total = 0.000000 |
| **PASS** | `sum_of_parts:region` | Sum of region Net Revenue diff vs total = 0.000000 |
| **PASS** | `sum_of_parts:discount_tier` | Sum of discount_tier Net Revenue diff vs total = 0.000000 |

## bi-design-auditor (`WARN`)

| Status | Check | Details |
| :--- | :--- | :--- |
| **PASS** | `theme_palette_hygiene` | Theme 'Enterprise Retail BI — Accenture Executive Dark' defines 8 data colors, bg=#0B0B10. |
| **PASS** | `theme_subtitles_disabled` | Global subTitle.show = False (clean presentation prefers false to avoid redundant captions). |
| **PASS** | `report_page_count` | Found 5 report pages: ['page_exec', 'page_prod', 'page_store', 'page_cust', 'page_ml_dq'] |
| **PASS** | `canvas_bounds` | Checked 44 visuals across 5 pages; out_of_bounds=0. |
| **PASS** | `visual_overlaps` | 0 visual overlap collision(s) detected. |
| **PASS** | `non_empty_visuals` | 0 data visual(s) have zero bound fields. |
| **PASS** | `visual_titles_present` | 0 non-slicer visual(s) missing explicit title. |
| **PASS** | `page_headers_present` | All 5 pages have top header banners. |
| **WARN** | `donut_chart_readability` | 1 donut readability note(s). ["1. Executive Overview/2290d9d97c1f4abe93f2: donut Center value not explicitly sized/disabled (may truncate as '14.3...')."] |
| **PASS** | `card_and_text_hygiene` | 0 card/textbox hygiene note(s). |

## bi-reconciliation-auditor (`WARN`)

| Status | Check | Details |
| :--- | :--- | :--- |
| **PASS** | `star_schema_relationships` | rels=4, missing=[], bidir=[], inactive=[] |
| **PASS** | `expected_measures_present` | 21 measures in _Measures; missing=[] |
| **PASS** | `percentage_measure_formats` | All 4 percentage measures formatted with '%'. |
| **PASS** | `dax_rule_yoy_comparable` | YoY Comparable % uses REMOVEFILTERS(dim_date) and compares Oct-Aug full months. |
| **PASS** | `dax_rule_mom_comparable` | MoM Comparable % uses REMOVEFILTERS(dim_date) and compares Aug 2025 vs Jul 2025 full months. |
| **PASS** | `dax_rule_weighted_margin` | Profit Margin % uses weighted ratio DIVIDE([Total Profit], [Net Revenue]). |
| **PASS** | `model_sorting_and_date_table` | DiscountTier->DiscountSort(hidden), MonthName->MonthNum, dim_date marked Time with 2023-09/2025-09 excluded. |
| **PASS** | `rls_roles_configured` | 7 RLS roles found; missing=[] |
| **WARN** | `m_partition_portability` | Hardcoded local Windows path in File.Contents() for tables: ['Customers', 'pred_customer_segments', 'pred_discount_breakeven', 'pred_sales_forecast', 'Products', 'Stores', 'Transactions'] (use a Power Query parameter before sharing broadly). |
| **PASS** | `visual_to_model_bindings` | Verified 80 visual field bindings against TMDL; broken=0. |
| **PASS** | `semantic_guardrail_full_months_line` | Executive line chart uses Full Months measures (no false drop from partial boundary months). |
| **PASS** | `srd_q2_time_drill_hierarchy` | Executive line chart supports Quarterly (YearQuarter), Monthly (YearMonth), and Daily (Date) drill-down. |
| **PASS** | `semantic_guardrail_store_normalization` | Stores page includes Avg Revenue per Store (fair comparison for East=2 stores). |
| **PASS** | `concatenation_format_expressions` | YearQuarter ('YYYY-Q#'), YearMonth ('YYYY-MM'), and DiscountTier ('0%') concatenation expressions verified. |
| **PASS** | `key_takeaway_vs_ground_truth` | Matched 4 Key Takeaway numeric claims against Python ground-truth. |
