import csv
import io
import json
import math
import os
import time
import urllib.request
from uuid import uuid4

import paho.mqtt.client as mqtt
from core import clean, alerts
from db import save

TOPIC = "medipulse/vitals"
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)


def bidmc(record):
    url = ("https://physionet.org/files/bidmc/1.0.0/bidmc_csv/"
           f"bidmc_{record}_Numerics.csv")
    with urllib.request.urlopen(url, timeout=45) as response:
        reader = csv.DictReader(io.StringIO(response.read().decode("utf-8-sig")))
        rows = []
        for row in reader:
            fields = {key.strip().upper(): value for key, value in row.items()}
            rows.append([fields[k] for k in ("HR", "RESP", "SPO2", "PULSE")])
    if not rows:
        raise ValueError("Empty BIDMC file")
    return rows


def publish():
    client.loop_start()
    records = {"BIDMC-"+n: bidmc(n) for n in ("01", "02")} if os.getenv(
        "SOURCE") == "bidmc" else {}
    i = 0
    while True:
        for j, patient in enumerate(records or ["SIM-01", "SIM-02"]):
            if records:
                rows = records[patient]
                values = rows[i % len(rows)]
            else:
                x = i/10 + j
                hr = round(78 + 15*math.sin(x) + j*9)
                values = [hr, round(16 + 4*math.cos(x)),
                          round(96 + 3*math.sin(x*2)), hr + i%3]
            event = dict(id=str(uuid4()), patient=patient, ts=time.time(),
                         **dict(zip(("hr","resp","spo2","pulse"), values)))
            client.publish(TOPIC, json.dumps(event), qos=1).wait_for_publish()
        time.sleep(1)
        i += 1


def consume():
    producer = None
    if os.getenv("FULL") == "1":
        from kafka import KafkaProducer
        producer = KafkaProducer(bootstrap_servers="kafka:9092", acks="all")

    def receive(client, userdata, msg):
        row = json.loads(msg.payload)
        if producer:
            producer.send("vitals", msg.payload, key=row["patient"].encode()).get(30)
        else:
            row.update(clean(row[k] for k in ("hr","resp","spo2","pulse")))
            save([dict(row, alert=alerts(row))])

    client.on_connect = lambda c, u, f, rc, p: c.subscribe(TOPIC, qos=1)
    client.on_message = receive
    client.loop_forever()


if __name__ == "__main__":
    client.connect("mqtt")
    if os.environ["ROLE"] == "source":
        publish()
    else:
        consume()
