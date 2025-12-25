# Databricks notebook source
# Silver Layer
# Goal: EDA
# 1. Basic info
# 2. Sample rows
# 3. Null counts per column
# 4. Distinct counts per column

from pyspark.sql import functions as F

BRONZE_TABLE = "workspace.bronze.health_insurance_lead_prediction_bronze"

df = spark.table(BRONZE_TABLE)

# 1) Basic info
print("Table:", BRONZE_TABLE)
print("Rows:", df.count())
print("Cols:", len(df.columns))
df.printSchema()

# 2) Sample rows
display(df.limit(20))

# 3) Null counts per column (fast + useful)
null_counts = [
    F.sum(F.when(F.col(c).isNull(), 1).otherwise(0)).alias(c)
    for c in df.columns
]
display(df.select(*null_counts))

# 4) Distinct counts per column (helps identify IDs / categorical cols)
distinct_counts = [
    F.countDistinct(F.col(c)).alias(c)
    for c in df.columns
]
display(df.select(*distinct_counts))

# 5) Quick numeric summary
display(df.describe())


# COMMAND ----------

# The column, 'Health Indicator' is not delta-friendly. 
# Also, there seem to have many null values.
# Let's check.
df = spark.table("workspace.bronze.health_insurance_lead_prediction_bronze")

display(df.select("Holding_Policy_Duration").groupBy("Holding_Policy_Duration").count().orderBy(F.desc("count")).limit(30))
display(df.select("Is_Spouse").groupBy("Is_Spouse").count().orderBy(F.desc("count")))
display(df.select("Health Indicator").groupBy("Health Indicator").count().orderBy(F.desc("count")).limit(30))


# COMMAND ----------

# There are many null values. Regardlessly, I'll keep the data as it is.

# Goal: Silver Layer
# 1. Rename columns to Delta-friendly snake_case
# 2. Trim all string cols
# 3. Standardize is_spouse to boolean
# 4. Create numeric holding_policy_duration_years    

from pyspark.sql import functions as F
import re

BRONZE_TABLE = "workspace.bronze.health_insurance_lead_prediction_bronze"
SILVER_TABLE = "workspace.silver.health_insurance_lead_prediction_silver"

spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.silver")

df = spark.table(BRONZE_TABLE)

# 1) Rename columns to Delta-friendly snake_case
def to_snake(name: str) -> str:
    s = name.strip()
    s = re.sub(r"[^\w]+", "_", s)   # spaces/symbols -> _
    s = re.sub(r"_+", "_", s)
    s = s.strip("_").lower()
    return s

df = df.toDF(*[to_snake(c) for c in df.columns])

# 2) Minimal cleaning: trim all string cols
string_cols = [c for c, t in df.dtypes if t == "string"]
for c in string_cols:
    df = df.withColumn(c, F.trim(F.col(c)))

# 3) Standardize is_spouse to boolean
df = df.withColumn(
    "is_spouse_bool",
    F.when(F.col("is_spouse") == "Yes", F.lit(True))
     .when(F.col("is_spouse") == "No",  F.lit(False))
     .otherwise(F.lit(None))
)

# 4) Create numeric holding_policy_duration_years
#    - "14+" -> 14
#    - "1.0" -> 1
df = df.withColumn(
    "holding_policy_duration_years",
    F.when(F.col("holding_policy_duration").isNull(), F.lit(None).cast("int"))
     .when(F.col("holding_policy_duration") == "14+", F.lit(14))
     .otherwise(F.regexp_extract(F.col("holding_policy_duration"), r"^(\d+)", 1).cast("int"))
)

# 5) Write Silver
(
    df.write.format("delta")
      .mode("overwrite")
      .option("overwriteSchema", "true")
      .saveAsTable(SILVER_TABLE)
)

print("Silver table written:", SILVER_TABLE)
display(spark.table(SILVER_TABLE).limit(20))


# COMMAND ----------

df = spark.table("workspace.silver.health_insurance_lead_prediction_silver")

print("Rows:", df.count())
print("Distinct ID:", df.select("id").distinct().count())

# Response distribution
display(df.groupBy("response").count().orderBy("response"))
