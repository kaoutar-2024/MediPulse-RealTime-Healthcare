#!/bin/bash
set -eu
export FULL=1 COMPOSE_PROFILES=full
docker compose exec -T source python -c 'from iot import bidmc; assert len(bidmc("01"))>100'
start=$(date +%s)
for i in {1..120}; do
  if docker compose exec -T postgres psql -U mp -Atc "select exists(select from beats) and exists(select from reports) and exists(select from vitals where ts>$start AND patient LIKE 'BIDMC-%')" | grep -qx t &&
    docker compose exec -T stream python -c 'import boto3
s=boto3.client("s3",endpoint_url="http://minio:9000")
for bucket,ext in zip(["bronze","silver","gold"],["jsonl","parquet","parquet"]):
    assert any(o["Key"].endswith(ext) for o in s.list_objects_v2(Bucket=bucket).get("Contents",[]))'; then
    exit 0
  fi
  sleep 5
done
exit 1
