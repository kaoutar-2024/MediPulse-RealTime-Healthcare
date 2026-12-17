import boto3
from pyspark.sql import SparkSession, functions as F
from core import clean, alerts, FIELDS
from db import save

s3 = boto3.client("s3", endpoint_url="http://minio:9000", region_name="us-east-1")
existing = {b["Name"] for b in s3.list_buckets()["Buckets"]}
for bucket in ("bronze", "silver", "gold"):
    if bucket not in existing:
        s3.create_bucket(Bucket=bucket)

packages = ",".join(["org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.3",
                     "org.apache.hudi:hudi-spark3.5-bundle_2.12:0.15.0",
                     "org.apache.hadoop:hadoop-aws:3.3.4"])
spark = (SparkSession.builder.master("local[2]").appName("MediPulse")
         .config("spark.jars.packages", packages)
         .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer")
         .config("spark.sql.shuffle.partitions", "2")
         .config("spark.hadoop.fs.s3a.endpoint", "http://minio:9000")
         .config("spark.hadoop.fs.s3a.connection.ssl.enabled", "false")
         .config("spark.hadoop.fs.s3a.path.style.access", "true")
         .getOrCreate())


def upsert(frame, layer, name):
    options = {
        "hoodie.table.name": name,
        "hoodie.datasource.write.operation": "upsert",
        "hoodie.datasource.write.recordkey.field": "id",
        "hoodie.datasource.write.precombine.field": "ts",
        "hoodie.datasource.write.keygenerator.class":
            "org.apache.hudi.keygen.NonpartitionedKeyGenerator",
        "hoodie.datasource.write.partitionpath.field": "",
        "hoodie.upsert.shuffle.parallelism": "2",
        "hoodie.insert.shuffle.parallelism": "2",
    }
    frame.write.format("hudi").options(**options).mode("append").save(
        f"s3a://{layer}/{name}")


def process(batch, epoch):
    import json
    messages = batch.selectExpr("CAST(value AS STRING) AS raw").collect()
    if not messages:
        return
    payload = "\n".join(m.raw for m in messages)
    s3.put_object(Bucket="bronze", Key=f"events/{epoch}.jsonl", Body=payload.encode())
    rows = []
    for message in messages:
        row = json.loads(message.raw)
        row.update(clean(row[k] for k in FIELDS))
        rows.append(dict(row, alert=alerts(row)))
    frame = spark.createDataFrame(rows, "id string, patient string, ts double, "
                                  "hr double, resp double, spo2 double, pulse double, alert string")
    frame = frame.dropDuplicates(["id"]).cache()
    try:
        upsert(frame, "silver", "vitals")
        frame.createOrReplaceTempView("measurements")
        summary = spark.sql(f"""
          SELECT concat(patient,'-{epoch}') AS id, patient, max(ts) ts,
                 avg(hr) mean_hr, avg(resp) mean_resp, min(spo2) min_spo2,
                 avg(pulse) mean_pulse, count(*) samples,
                 sum(if(alert='',0,1)) alerts
          FROM measurements GROUP BY patient""")
        upsert(summary, "gold", "summary")
        save(rows)
    finally:
        frame.unpersist()


events = (spark.readStream.format("kafka").option("kafka.bootstrap.servers", "kafka:9092")
          .option("subscribe", "vitals").option("startingOffsets", "earliest")
          .option("maxOffsetsPerTrigger", 500).load())
(events.writeStream.foreachBatch(process).option("checkpointLocation", "/state/vitals")
 .trigger(processingTime="15 seconds").start().awaitTermination())
