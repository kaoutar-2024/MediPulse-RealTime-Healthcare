# MediPulse — architecture

Independent academic prototype for ISSE-04. Not for clinical use.

## Pipeline

PhysioNet replay / synthetic simulator → MQTT → Kafka → Spark Structured Streaming → Bronze raw objects / Silver Hudi / Gold aggregates and experimental alerts → PostgreSQL → Grafana. Airflow schedules historical reports and model evaluation. MIT-BIH labels are intended for supervised beat classification; BIDMC supplies vital-sign replay.

## Isolation

Use Compose project name `medipulse_solo`, project-scoped networks and volumes, no shared external networks, no Tailscale, and distinct host ports (Grafana 3300, object console 19001, Airflow 18080). Do not connect to the group project's brokers or storage. Keep credentials in an untracked environment file.

## Validation gates

Verify ingestion, persistence, Hudi upserts, streaming recovery, Grafana refresh, labeled model evaluation and Airflow execution before declaring completion. Capture actual running services only.
