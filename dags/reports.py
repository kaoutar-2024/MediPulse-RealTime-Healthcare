import os
import pendulum
from airflow.decorators import dag, task


@dag(start_date=pendulum.datetime(2024, 1, 1, tz="UTC"), schedule="*/5 * * * *",
     catchup=False, max_active_runs=1)
def medipulse():
    @task
    def report():
        import psycopg2
        with psycopg2.connect(os.environ["DB"]) as conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO reports
                SELECT ts::date, patient, count(*), count(*) FILTER (WHERE alert<>''), avg(hr)
                FROM vitals GROUP BY 1,2
                ON CONFLICT(day,patient) DO UPDATE SET samples=excluded.samples,
                alerts=excluded.alerts,mean_hr=excluded.mean_hr
                RETURNING *""")
            for row in cur:
                print(row)

    @task
    def evaluate():
        import psycopg2
        with psycopg2.connect(os.environ["DB"]) as conn:
            cur = conn.cursor()
            cur.execute("""SELECT actual,predicted,count(*) FROM beats GROUP BY 1,2""")
            print("Confusion matrix", cur.fetchall())

    report() >> evaluate()


medipulse()
