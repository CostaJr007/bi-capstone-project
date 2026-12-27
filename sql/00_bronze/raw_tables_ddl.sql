-- =============================================================================
-- raw_tables_ddl.sql (Bronze Layer - bi_raw)
-- Purpose: Immutable raw table definitions matching retail_sales_dataset.xlsx
--          with ingestion audit columns (ingested_at, source_file).
-- Note: Raw columns keep source names/types before Silver standardization.
-- =============================================================================

CREATE TABLE IF NOT EXISTS `<PROJECT_ID>.bi_raw.raw_customers` (
  CustomerID   STRING    NOT NULL,
  FirstName    STRING,
  LastName     STRING,
  Gender       STRING,
  BirthDate    DATE,
  City         STRING,
  JoinDate     DATE,
  ingested_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP(),
  source_file  STRING    DEFAULT 'retail_sales_dataset.xlsx#Customers'
);

CREATE TABLE IF NOT EXISTS `<PROJECT_ID>.bi_raw.raw_products` (
  ProductID    STRING    NOT NULL,
  ProductName  STRING,
  Category     STRING,
  SubCategory  STRING,
  UnitPrice    NUMERIC,
  CostPrice    NUMERIC,
  ingested_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP(),
  source_file  STRING    DEFAULT 'retail_sales_dataset.xlsx#Products'
);

CREATE TABLE IF NOT EXISTS `<PROJECT_ID>.bi_raw.raw_stores` (
  StoreID      STRING    NOT NULL,
  StoreName    STRING,
  City         STRING,
  Region       STRING,
  ingested_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP(),
  source_file  STRING    DEFAULT 'retail_sales_dataset.xlsx#Stores'
);

CREATE TABLE IF NOT EXISTS `<PROJECT_ID>.bi_raw.raw_transactions` (
  TransactionID  STRING    NOT NULL,
  Date           DATE,
  CustomerID     STRING,
  ProductID      STRING,
  StoreID        STRING,
  Quantity       INT64,
  Discount       NUMERIC,
  PaymentMethod  STRING,
  ingested_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP(),
  source_file    STRING    DEFAULT 'retail_sales_dataset.xlsx#Transactions'
)
PARTITION BY Date
CLUSTER BY StoreID, ProductID;
