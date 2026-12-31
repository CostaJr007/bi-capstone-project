# Dashboards (Part 3)

- **Interactive Web Suite (GitHub Pages):** [`index.html`](index.html) (6 tabs, offline-safe Chart.js 4.4.4, no raw PII, Dark/Light toggle, live IAM/RLS switcher) — published via `.github/workflows/pages.yml` to https://costajr007.github.io/bi-capstone-project/
- **Power BI Project source artifacts:** [`powerbi/RetailBI.pbip`](powerbi/RetailBI.pbip) (PBIR + TMDL, styled with [`accenture_theme.json`](accenture_theme.json); compiled `.pbix` is an optional Desktop export).
- **Manual rebuild guide:** [`04_tutorial_powerbi_do_zero.md`](04_tutorial_powerbi_do_zero.md).

## Implemented Views (5 Pages)
1. **Executive Overview (`page_exec`)** — `Net Revenue`, `Total Profit`, `Profit Margin %`, `AOV`, `YoY % (Oct-Aug)`, `MoM % (Aug vs Jul)`, full-month trend with `YearQuarter → YearMonth → Date` drill-down, payment method share (clean donut), category revenue vs. profit, and sorted discount margin impact (`0%`–`15%`).
2. **Products & Categories (`page_prod`)** — Profitability ranking across all 50 SKUs, profit by subcategory, and `Category × DiscountTier` margin matrix.
3. **Stores & Regions (`page_store`)** — Regional total vs. `Avg Revenue per Store` (correcting `East` = 2 stores), store comparison table (`S001`–`S005`), and monthly store trend (full months).
4. **Customers & Marketing (`page_cust`)** — `Avg Observed CLV`, `Repeat Customer Rate`, `Active Customers`, `Avg Tenure (Days)`, age band & gender, RFM segmentation, K-Means clusters (`k=3`), and top customer cities.
5. **ML Forecast, Discount Break-Even & Data Quality (`page_ml_dq`)** — Reconciliation counters (`5,000` tx, `996` pre-`JoinDate` flagged, `0` negative profit), MA-3m revenue forecast with 95% CI, and discount break-even lift matrix (misleading `Total` row disabled).

## Security, Governance & Audit
- **Refresh:** Daily | **Latency:** `< 5s` per interaction (backed by `bi_analytics.mart_*` / Import mode)
- **Access Control:** `Analyst` (masked PII), `Manager` (7 Power BI RLS roles by `region` / `category`), `Executive` (aggregated views)
- **Automated Audit:** Verified via `python scripts/run_all_bi_audits.py --require-raw` (`48 PASS · 2 WARN informational · 0 FAIL`) — see [`../reports/audit/latest_audit_report.md`](../reports/audit/latest_audit_report.md).
