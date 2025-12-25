# Databricks notebook source
# Bronze table
# Goal)
# 1. Load raw data
# 2. Keep the raw data as-is

RAW_TABLE = "workspace.default.health_insurance_lead_prediction_raw_data"
BRONZE_TABLE = "workspace.bronze.health_insurance_lead_prediction_bronze"

# Create bronze schema if not exists
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.bronze")

# Create/replace Bronze table as Delta, preserving column names (including spaces)
spark.sql(f"""
CREATE OR REPLACE TABLE {BRONZE_TABLE}
USING DELTA
TBLPROPERTIES (
  'delta.columnMapping.mode' = 'name',
  'delta.minReaderVersion' = '2',
  'delta.minWriterVersion' = '5'
)
AS
SELECT * FROM {RAW_TABLE}
""")

print("Bronze table created:", BRONZE_TABLE)
print("Row count:", spark.table(BRONZE_TABLE).count())
