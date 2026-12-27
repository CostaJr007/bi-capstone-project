-- =============================================================================
-- dim_date.sql (Gold Layer - bi_analytics)
-- Purpose: Calendar dimension covering 2023-01-01 to 2025-12-31 with
--          flags for partial years (2023, 2025) and comparable YoY window
--          (actual data spans 2023-09-10 to 2025-09-09).
-- =============================================================================

CREATE OR REPLACE TABLE `<PROJECT_ID>.bi_analytics.dim_date` AS
SELECT
  date_day,
  CAST(FORMAT_DATE('%Y%m%d', date_day) AS INT64) AS date_key,
  EXTRACT(YEAR FROM date_day)      AS year,
  EXTRACT(QUARTER FROM date_day)   AS quarter,
  FORMAT_DATE('%Y-Q%Q', date_day)  AS year_quarter,
  EXTRACT(MONTH FROM date_day)     AS month,
  FORMAT_DATE('%B', date_day)      AS month_name,
  FORMAT_DATE('%Y-%m', date_day)   AS year_month,
  EXTRACT(WEEK FROM date_day)      AS week_of_year,
  EXTRACT(DAY FROM date_day)       AS day_of_month,
  EXTRACT(DAYOFWEEK FROM date_day) AS day_of_week,
  FORMAT_DATE('%A', date_day)      AS day_name,
  EXTRACT(DAYOFWEEK FROM date_day) IN (1, 7) AS is_weekend,
  EXTRACT(YEAR FROM date_day) IN (2023, 2025) AS is_partial_year,
  date_day BETWEEN DATE '2023-09-10' AND DATE '2025-09-09' AS is_within_data_range
FROM UNNEST(GENERATE_DATE_ARRAY('2023-01-01', '2025-12-31', INTERVAL 1 DAY)) AS date_day;
