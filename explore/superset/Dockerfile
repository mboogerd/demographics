FROM apache/superset:6.1.0
USER root
# DuckDB driver for SQLAlchemy. DuckDB 1.x reads the v1.0.0 storage format that derive.py writes.
RUN uv pip install --python /app/.venv/bin/python --no-cache "duckdb>=1.4,<2" "duckdb-engine>=0.17"
USER superset
