-- =============================================================================
-- stg_customers.sql (Silver Layer - bi_staging)
-- Purpose: Standardize names/types, deduplicate PK, flag homonyms, and
--          compute customer_age + age_band relative to dataset reference date.
-- Note: 1 homonym pair (FirstName + LastName) exists with distinct BirthDate
--       and CustomerID; flagged via is_homonym_name instead of dropped.
-- =============================================================================

CREATE OR REPLACE TABLE `<PROJECT_ID>.bi_staging.stg_customers` AS
WITH cleaned AS (
  SELECT
    TRIM(UPPER(CustomerID)) AS customer_id,
    INITCAP(TRIM(FirstName)) AS first_name,
    INITCAP(TRIM(LastName))  AS last_name,
    UPPER(TRIM(Gender))      AS gender,
    CAST(BirthDate AS DATE)  AS birth_date,
    INITCAP(TRIM(City))      AS city,
    CAST(JoinDate AS DATE)   AS join_date,
    ingested_at
  FROM `<PROJECT_ID>.bi_raw.raw_customers`
  WHERE CustomerID IS NOT NULL
  QUALIFY ROW_NUMBER() OVER (
    PARTITION BY TRIM(UPPER(CustomerID))
    ORDER BY ingested_at DESC
  ) = 1
),
with_flags AS (
  SELECT
    c.*,
    COUNT(*) OVER (PARTITION BY LOWER(c.first_name), LOWER(c.last_name)) > 1 AS is_homonym_name,
    DATE_DIFF(DATE '2025-09-09', c.birth_date, YEAR)
      - IF(FORMAT_DATE('%m%d', DATE '2025-09-09') < FORMAT_DATE('%m%d', c.birth_date), 1, 0)
      AS customer_age_at_max_tx
  FROM cleaned c
)
SELECT
  customer_id,
  first_name,
  last_name,
  gender,
  birth_date,
  customer_age_at_max_tx AS customer_age,
  CASE
    WHEN customer_age_at_max_tx < 25 THEN '18-24'
    WHEN customer_age_at_max_tx < 35 THEN '25-34'
    WHEN customer_age_at_max_tx < 45 THEN '35-44'
    WHEN customer_age_at_max_tx < 55 THEN '45-54'
    WHEN customer_age_at_max_tx < 65 THEN '55-64'
    ELSE '65+'
  END AS age_band,
  city,
  join_date,
  is_homonym_name,
  ingested_at
FROM with_flags;
