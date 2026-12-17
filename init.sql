CREATE TABLE vitals(
 id text PRIMARY KEY, patient text NOT NULL, ts timestamptz NOT NULL,
 hr double precision, resp double precision, spo2 double precision,
 pulse double precision, alert text NOT NULL, received timestamptz DEFAULT now()
);
CREATE INDEX ON vitals(patient,ts);
CREATE TABLE beats(record text, sample integer, actual integer, predicted integer,
 PRIMARY KEY(record,sample));
CREATE TABLE reports(day date, patient text, samples bigint, alerts bigint,
 mean_hr double precision, PRIMARY KEY(day,patient));
CREATE ROLE viewer LOGIN PASSWORD 'view_local';
GRANT SELECT ON vitals, beats, reports TO viewer;
