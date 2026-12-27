# Dashboards (Part 3)

Use this folder to store documentation, design wireframes, exports, and links to the final dashboard built in **Looker Studio**, **Power BI**, or **Tableau**.

## Planned Views
1. **Executive Overview (CRO / BI Director)** — Total Revenue, Total Profit, Net Margin, AOV, comparable-period YoY/MoM Growth
2. **Product & Category Performance (Category Managers)** — Top/Bottom products, profitability, discount impact on margin (`0%`–`15%`)
3. **Store & Regional Comparison (Regional Store Managers)** — Revenue/profit by store and normalized per store (`East` has 2 stores), regional trends
4. **Customer Demographics & Behavior (Head of Marketing)** — Age bands, gender, city, CLV, tenure (`first_purchase_date`), repeat purchases, payment methods
5. **Data Quality & Governance (BI Director / Analyst)** — Reconciliation vs `bi_raw`, `is_pre_join_purchase` anomaly monitor, refresh status

## Security & Performance Targets
- **Refresh:** Daily | **Latency:** `< 5s` per interaction (backed by `bi_analytics.mart_*` tables)
- **Access Control:** `Analyst` (masked PII), `Manager` (RLS by `region`/`store_id` or `category`), `Executive` (aggregated views)
