"""Versioned SQL migrations and demo data (one transaction per initialization)."""
from pathlib import Path
from sqlalchemy import create_engine, event, text

ROOT = Path(__file__).resolve().parent

def make_engine(url):
    engine = create_engine(url, pool_pre_ping=True,
        connect_args={"check_same_thread": False} if url.startswith("sqlite") else {})
    if engine.dialect.name == "sqlite":
        @event.listens_for(engine, "connect")
        def enable_fk(dbapi_connection, _):
            dbapi_connection.execute("PRAGMA foreign_keys=ON")
    if engine.dialect.name not in ("sqlite", "postgresql"):
        raise ValueError("Use SQLite or PostgreSQL")
    return engine

def run_script(conn, name):
    for stmt in (ROOT / "migrations" / name).read_text(encoding="utf-8").split(";"):
        if stmt.strip():
            conn.execute(text(stmt))

def initialize(engine, seed=True):
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE IF NOT EXISTS schema_migrations (version VARCHAR(40) PRIMARY KEY)"))
        def applied(version):
            return conn.execute(text("SELECT version FROM schema_migrations WHERE version=:v"), {"v": version}).first()
        def mark(version):
            conn.execute(text("INSERT INTO schema_migrations(version) VALUES (:v)"), {"v": version})
        if not applied("001"):
            run_script(conn, "001_" + engine.dialect.name + ".sql")
            mark("001")
        if seed and not applied("seed_demo"):
            # Never seed a partially populated database with demo data.
            if all(conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar_one() == 0
                   for table in ("products", "customers", "orders", "order_items", "payments")):
                run_script(conn, "seed.sql")
            mark("seed_demo")
