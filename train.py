import numpy as np
import wfdb
from pyspark.sql import SparkSession
from pyspark.ml.linalg import Vectors
from pyspark.ml.classification import RandomForestClassifier
from db import connect


def beats(record):
    signal, meta = wfdb.rdsamp(record, pn_dir="mitdb/1.0.0", channels=[0])
    ann = wfdb.rdann(record, "atr", pn_dir="mitdb/1.0.0")
    previous = None
    for position, code in zip(ann.sample, ann.symbol):
        if code not in ("N", "V"):
            continue
        i = int(position)
        last, previous = previous, i
        if last is None or i < 72 or i+108 > len(signal):
            continue
        segment = signal[i-72:i+108, 0]
        if np.isfinite(segment).all():
            features = (segment - np.median(segment)).reshape(36, 5).mean(axis=1)
            yield record, i, float(code == "V"), Vectors.dense(
                np.append(features, (i-last)/meta["fs"]))


spark = SparkSession.builder.master("local[2]").appName("MIT-BIH").getOrCreate()
data = spark.createDataFrame([row for r in ("100", "106", "119", "208")
                              for row in beats(r)], ["record", "sample", "label", "features"])
model = RandomForestClassifier(numTrees=40, maxDepth=7, seed=42).fit(
    data.where("record != '208'"))
pred = model.transform(data.where("record = '208'"))
pred.groupBy("label", "prediction").count().show()
with connect() as conn:
    conn.cursor().executemany(
        "INSERT INTO beats VALUES (%s,%s,%s,%s) ON CONFLICT(record,sample) "
        "DO UPDATE SET predicted=excluded.predicted, actual=excluded.actual",
        [(r.record, r.sample, int(r.label), int(r.prediction)) for r in pred.collect()])
spark.stop()
