# 1.2 Project Requirement Document (PRD)

**Project:** Enterprise Business Intelligence Solution — National Retail Chain  
**Role:** Lead Business Intelligence (BI) Analyst  
**Phase:** Part 1 — Business Documentation  
**Status:** Refined after data profiling

---

## 1. Functional Requirements

### 1.1 Data Modeling (Medallion Architecture + BigQuery Star Schema)
Organize the BigQuery pipeline across three Medallion layers:
- **Bronze (`bi_raw`):** Unmodified raw operational tables (`raw_customers`, `raw_products`, `raw_stores`, `raw_transactions`) with ingestion metadata (`ingested_at`, `source_file`).
- **Silver (`bi_staging`):** Cleaned, typed, `snake_case`, deduplicated tables (`stg_customers`, `stg_products`, `stg_stores`, `stg_transactions`) with data quality flags (`is_pre_join_purchase`, `is_homonym_name`, `is_partial_year`).
- **Gold (`bi_analytics` — Star Schema):**
  - **Fact Table:** `fact_sales` (from `stg_transactions`)
  - **Dimension Tables:**
    - `dim_customer` (from `stg_customers`)
    - `dim_product` (from `stg_products`)
    - `dim_store` (from `stg_stores`)
    - `dim_date` (derived calendar table for daily, monthly, quarterly, and yearly analysis)

### 1.2 ETL Pipeline
Perform ETL to:
- **Extract** raw operational tables into `bi_raw` (Bronze)
- **Clean & Transform** data types, nulls, duplicates, anomalies, and `snake_case` formatting in `bi_staging` (Silver)
- **Model** data into the analytical star schema in `bi_analytics` (Gold)

### 1.3 Calculated Fields
| Field | Formula / Logic |
| :--- | :--- |
| `customer_age` | Age derived from `birth_date` against reference date |
| `customer_tenure_days` | Days elapsed since `first_purchase_date` (preferred over `join_date` due to 996 pre-join rows) and `join_date` |
| `profit_per_unit` | `(unit_price × (1 - discount)) - cost_price` |
| `total_sales` | `quantity × unit_price × (1 - discount)` |
| `gross_sales` | `quantity × unit_price` |
| `discount_amount` | `gross_sales - total_sales` |
| `total_cost` | `quantity × cost_price` |
| `profit` | `total_sales - total_cost` |
| `profit_margin_pct` | `SAFE_DIVIDE(profit, total_sales)` |

### 1.4 BI Metrics
- Total Revenue
- Total Profit
- Average Order Value (AOV)
- YoY (Year-over-Year) and MoM (Month-over-Month) growth
- Top / Bottom products
- Store performance metrics

### 1.5 Interactive Dashboard Filters
- Date
- Store
- Product Category
- Customer Demographics (age, gender, city)

---

## 2. Non-Functional Requirements

| Category | Requirement |
| :--- | :--- |
| **Data refresh frequency** | Daily |
| **Dashboard performance** | < 5 seconds per interaction |
| **Data accuracy** | 100% alignment with source |
| **Security** | Role-based access control (Analyst, Manager, Executive) |

---

## 3. Out of Scope (for Part 1)
- Physical ETL implementation and SQL execution (covered in **Part 2**).
- Dashboard visual build and publishing (covered in **Part 3**).
