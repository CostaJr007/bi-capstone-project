-- =============================================================================
-- stg_transactions.sql (Silver Layer - bi_staging)
-- Purpose: Clean & type transactions, deduplicate PK, enrich with unit price
--          and cost, compute PRD calculated fields, and flag data anomalies:
--            - is_pre_join_purchase (996 rows / 19.9% have Date < JoinDate)
--            - is_partial_year (2023 and 2025 are partial calendar years)
-- =============================================================================

CREATE OR REPLACE TABLE `<PROJECT_ID>.bi_staging.stg_transactions`
PARTITION BY transaction_date
CLUSTER BY store_id, product_id, customer_id AS
WITH deduped AS (
  SELECT
    TRIM(UPPER(TransactionID)) AS transaction_id,
    CAST(Date AS DATE)         AS transaction_date,
    TRIM(UPPER(CustomerID))    AS customer_id,
    TRIM(UPPER(ProductID))     AS product_id,
    TRIM(UPPER(StoreID))       AS store_id,
    CAST(Quantity AS INT64)    AS quantity,
    ROUND(CAST(Discount AS NUMERIC), 4) AS discount,
    TRIM(PaymentMethod)        AS payment_method,
    ingested_at
  FROM `<PROJECT_ID>.bi_raw.raw_transactions`
  WHERE TransactionID IS NOT NULL
  QUALIFY ROW_NUMBER() OVER (
    PARTITION BY TRIM(UPPER(TransactionID))
    ORDER BY ingested_at DESC
  ) = 1
)
SELECT
  t.transaction_id,
  t.transaction_date,
  t.customer_id,
  t.product_id,
  t.store_id,
  t.quantity,
  t.discount,
  t.payment_method,
  p.unit_price,
  p.cost_price,
  ROUND(t.quantity * p.unit_price, 2) AS gross_sales,
  ROUND(t.quantity * p.unit_price * (1 - t.discount), 2) AS total_sales,
  ROUND(t.quantity * p.unit_price * t.discount, 2) AS discount_amount,
  ROUND(t.quantity * p.cost_price, 2) AS total_cost,
  ROUND((p.unit_price * (1 - t.discount)) - p.cost_price, 2) AS profit_per_unit,
  ROUND((t.quantity * p.unit_price * (1 - t.discount)) - (t.quantity * p.cost_price), 2) AS profit,
  ROUND(
    SAFE_DIVIDE(
      (t.quantity * p.unit_price * (1 - t.discount)) - (t.quantity * p.cost_price),
      t.quantity * p.unit_price * (1 - t.discount)
    ),
    4
  ) AS profit_margin_pct,
  (t.transaction_date < c.join_date) AS is_pre_join_purchase,
  EXTRACT(YEAR FROM t.transaction_date) IN (2023, 2025) AS is_partial_year,
  t.ingested_at
FROM deduped t
LEFT JOIN `<PROJECT_ID>.bi_staging.stg_products` p
  ON t.product_id = p.product_id
LEFT JOIN `<PROJECT_ID>.bi_staging.stg_customers` c
  ON t.customer_id = c.customer_id;
