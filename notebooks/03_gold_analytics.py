# Databricks notebook source
# Databricks Notebook: 03_gold_analytics
# Gold Layer: Aggregated analytics views (Delta tables)

# Goal)
# 1. Create business-ready aggregated tables from Silver data

# This layer provides:
# - Lead funnel and response metrics by key segments
# - Premium and response trends by demographics
# - Performance analysis by health indicator
from pyspark.sql import functions as F

SILVER_TABLE = "workspace.silver.health_insurance_lead_prediction_silver"

GOLD_SCHEMA = "workspace.gold"
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {GOLD_SCHEMA}")

df = spark.table(SILVER_TABLE)

# Helper: safe response_rate (assumes response is 0/1; casts just in case)
df = df.withColumn("response_num", F.col("response").cast("double"))

# -----------------------------
# 1) Lead Funnel by Segment
# -----------------------------
gold_lead_funnel = (
    df.groupBy("region_code", "reco_insurance_type", "reco_policy_cat")
      .agg(
          F.count("*").alias("lead_count"),
          F.sum(F.col("response_num")).alias("response_count"),
          F.avg(F.col("response_num")).alias("response_rate"),
          F.avg(F.col("reco_policy_premium")).alias("avg_reco_policy_premium"),
          F.expr("percentile_approx(reco_policy_premium, 0.5)").alias("median_reco_policy_premium")
      )
)

LEAD_FUNNEL_TABLE = f"{GOLD_SCHEMA}.lead_funnel_by_segment"
(gold_lead_funnel.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(LEAD_FUNNEL_TABLE)
)
print("Written:", LEAD_FUNNEL_TABLE)
display(spark.table(LEAD_FUNNEL_TABLE).orderBy(F.desc("lead_count")).limit(20))


# -----------------------------
# 2) Premium & Response by Demographics
# - Create age_band from midpoint of lower_age/upper_age
# -----------------------------
df_demo = df.withColumn(
    "age_mid",
    F.when(F.col("lower_age").isNotNull() & F.col("upper_age").isNotNull(),
           (F.col("lower_age") + F.col("upper_age")) / 2.0
    ).otherwise(None)
)

df_demo = df_demo.withColumn(
    "age_band",
    F.when(F.col("age_mid").isNull(), F.lit("Unknown"))
     .when(F.col("age_mid") < 25, F.lit("Under 25"))
     .when(F.col("age_mid") < 35, F.lit("25-34"))
     .when(F.col("age_mid") < 45, F.lit("35-44"))
     .when(F.col("age_mid") < 55, F.lit("45-54"))
     .when(F.col("age_mid") < 65, F.lit("55-64"))
     .otherwise(F.lit("65+"))
)

# Prefer boolean column if you created it in Silver, else fall back to is_spouse string
spouse_col = "is_spouse_bool" if "is_spouse_bool" in df_demo.columns else "is_spouse"

gold_demo = (
    df_demo.groupBy("age_band", spouse_col)
           .agg(
               F.count("*").alias("lead_count"),
               F.sum(F.col("response_num")).alias("response_count"),
               F.avg(F.col("response_num")).alias("response_rate"),
               F.avg(F.col("reco_policy_premium")).alias("avg_reco_policy_premium"),
               F.expr("percentile_approx(reco_policy_premium, 0.5)").alias("median_reco_policy_premium")
           )
)

DEMO_TABLE = f"{GOLD_SCHEMA}.premium_response_by_demographics"
(gold_demo.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(DEMO_TABLE)
)
print("Written:", DEMO_TABLE)
display(spark.table(DEMO_TABLE).orderBy(F.desc("lead_count")).limit(50))

# 3) Health Indicator Performance
health_col = "health_indicator" if "health_indicator" in df.columns else "Health Indicator"

gold_health = (
    df.groupBy(health_col)
      .agg(
          F.count("*").alias("lead_count"),
          F.sum(F.col("response_num")).alias("response_count"),
          F.avg(F.col("response_num")).alias("response_rate"),
          F.avg(F.col("reco_policy_premium")).alias("avg_reco_policy_premium"),
          F.expr("percentile_approx(reco_policy_premium, 0.5)").alias("median_reco_policy_premium")
      )
)

HEALTH_TABLE = f"{GOLD_SCHEMA}.health_indicator_performance"
(gold_health.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(HEALTH_TABLE)
)
print("Written:", HEALTH_TABLE)
display(spark.table(HEALTH_TABLE).orderBy(F.desc("lead_count")).limit(20))
