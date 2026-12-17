import os
import psycopg2

SQL = """INSERT INTO vitals(id,patient,ts,hr,resp,spo2,pulse,alert)
VALUES (%(id)s,%(patient)s,to_timestamp(%(ts)s),%(hr)s,%(resp)s,
%(spo2)s,%(pulse)s,%(alert)s)
ON CONFLICT(id) DO UPDATE SET hr=excluded.hr,resp=excluded.resp,
spo2=excluded.spo2,pulse=excluded.pulse,alert=excluded.alert"""


def connect():
    return psycopg2.connect(os.environ["DB"])


def save(rows):
    conn = connect()
    try:
        with conn:
            conn.cursor().executemany(SQL, rows)
    finally:
        conn.close()
