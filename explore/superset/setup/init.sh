#!/bin/sh
# One-time setup inside the container: metadata DB, admin user, then the DuckDB
# connection, the `panel` dataset, two charts and a dashboard (via the REST API).
set -e
superset db upgrade
superset fab create-admin --username admin --password admin \
  --firstname Admin --lastname User --email admin@example.com || true
superset init
/app/.venv/bin/python /setup/content.py
