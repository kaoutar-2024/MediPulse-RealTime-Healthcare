FROM python:3.11-slim-bookworm AS edge
WORKDIR /app
RUN pip install --no-cache-dir paho-mqtt==2.1.0 kafka-python==2.2.15 psycopg2-binary==2.9.10
COPY *.py ./
CMD ["python","-u","iot.py"]

FROM edge AS analytics
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jre-headless procps && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir pyspark==3.5.3 wfdb==4.2.0 numpy==1.26.4 pandas==2.2.3 boto3==1.35.90
