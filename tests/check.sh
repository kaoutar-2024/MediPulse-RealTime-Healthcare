#!/bin/bash
set -eu
for i in {1..90}; do
  if curl -fsS http://localhost:14305/api/dashboards/uid/medipulse | grep -q '5s' &&
    docker compose exec -T postgres psql -U mp -Atc "select count(distinct patient) from vitals where hr>0" | grep -qx 2; then
    docker compose exec -T bridge python -c 'from db import save,connect
r=dict(id="test",patient="test",ts=1,hr=80,resp=16,spo2=98,pulse=80,alert="")
save([r,dict(r,hr=81)])
with connect() as c:
    cur=c.cursor()
    cur.execute("delete from vitals where id=%s returning hr",("test",))
    assert cur.fetchall()==[(81.0,)]'
    exit 0
  fi
  sleep 2
done
exit 1
