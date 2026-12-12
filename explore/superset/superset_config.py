# Local demo only: fixed secret, SQLite metadata DB in the container volume.
SECRET_KEY = "local-demo-only-change-me-3b5f0f2a"
SQLALCHEMY_DATABASE_URI = "sqlite:////app/superset_home/superset.db"
FEATURE_FLAGS = {"DASHBOARD_RBAC": False}
WTF_CSRF_ENABLED = True
