#!/bin/sh
set -eu
cd "$(dirname "$0")"
docker compose version
export FULL=0
if [ "${1:-lite}" = full ]; then
  export FULL=1
  docker compose --profile full up -d --build
else
  docker compose up -d --build --remove-orphans
fi
