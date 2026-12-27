"""Persistence layer. Default: SQLite (zero-dep, edge-appropriate).
Postgres path: set NAUTILUS_DB_URL=postgresql://user:pass@host:5432/nautilus (deployment/docker-compose.yml).
The Postgres class is exercised only when a server is reachable — see docs/BLOCKERS.md."""
from __future__ import annotations
import json, os, sqlite3, threading, time

class SQLiteStore:
    kind="sqlite"
    def __init__(self, path=":memory:"):
        self.lock=threading.Lock()
        self.conn=sqlite3.connect(path, check_same_thread=False)
        self.conn.execute("CREATE TABLE IF NOT EXISTS telemetry(id INTEGER PRIMARY KEY, ts REAL, device TEXT, payload TEXT)")
        self.conn.commit()
    def insert(self, device, payload:dict):
        with self.lock:
            self.conn.execute("INSERT INTO telemetry(ts,device,payload) VALUES(?,?,?)",(time.time(),device,json.dumps(payload)))
            self.conn.commit()
    def count(self):
        with self.lock: return self.conn.execute("SELECT COUNT(*) FROM telemetry").fetchone()[0]
    def recent(self, limit=20):
        with self.lock: rows=self.conn.execute("SELECT ts,device,payload FROM telemetry ORDER BY id DESC LIMIT ?",(limit,)).fetchall()
        return [{"ts":r[0],"device":r[1],"payload":json.loads(r[2])} for r in reversed(rows)]

class PostgresStore:
    kind="postgres"
    def __init__(self, url):
        import psycopg  # lazy: only needed when deployed against Postgres
        self.conn=psycopg.connect(url)
        self.conn.execute("CREATE TABLE IF NOT EXISTS telemetry(id BIGSERIAL PRIMARY KEY, ts DOUBLE PRECISION, device TEXT, payload JSONB)")
        self.conn.commit()
    def insert(self, device, payload:dict):
        self.conn.execute("INSERT INTO telemetry(ts,device,payload) VALUES(%s,%s,%s::jsonb)",(time.time(),device,json.dumps(payload))); self.conn.commit()
    def count(self): return self.conn.execute("SELECT COUNT(*) FROM telemetry").fetchone()[0]
    def recent(self, limit=20):
        rows=self.conn.execute("SELECT ts,device,payload FROM telemetry ORDER BY id DESC LIMIT %s",(limit,)).fetchall()
        return [{"ts":r[0],"device":r[1],"payload":r[2]} for r in reversed(rows)]

def get_store():
    url=os.environ.get("NAUTILUS_DB_URL","")
    if url.startswith(("postgres://","postgresql://")): return PostgresStore(url)
    path=url.removeprefix("sqlite:///") or ":memory:"
    return SQLiteStore(path)
