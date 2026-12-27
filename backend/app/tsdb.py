"""Time-series DB adapters behind the same insert/count/recent interface as
persistence.SQLiteStore/PostgresStore.

- QuestDBStore: Influx line-protocol ingest (POST /write) + REST /exec queries.
  Transport is injectable (`sender`/`query_fn`) so tests run with fakes — no
  QuestDB server in the sandbox (live test blocked like Postgres, B3).
  Env: NAUTILUS_TSDB_URL=questdb://host:9000
- TimescaleStore: psycopg against TimescaleDB with hypertable DDL, a 1-minute
  continuous aggregate over flattened payload fields, and a 90-day retention
  policy. Connection factory injectable for tests.
  Env: NAUTILUS_TSDB_URL=timescale://user:pass@host:5432/db

Payload flattening: nested dicts (efficiency) become `efficiency_<key>` fields;
lists (alarms) are comma-joined into a string field. Timestamps: QuestDB line
protocol uses integer nanoseconds; Timescale uses TIMESTAMPTZ parameters.
"""
from __future__ import annotations
import json, math, os, time, urllib.parse, urllib.request

def _flatten(payload: dict, prefix="") -> dict:
    out = {}
    for k, v in payload.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(_flatten(v, prefix=f"{key}_"))
        elif isinstance(v, (list, tuple)):
            out[key] = ",".join(str(x) for x in v)
        else:
            out[key] = v
    return out

def _lp_escape_tag(v: str) -> str:
    return str(v).replace("\\", "\\\\").replace(" ", "\\ ").replace(",", "\\,").replace("=", "\\=")

def _lp_field_value(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return f"{v}i"
    if isinstance(v, float):
        if not math.isfinite(v):
            raise ValueError("non-finite float cannot be ingested as line-protocol field")
        return repr(v)
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'

class QuestDBStore:
    kind = "questdb"
    def __init__(self, url="http://127.0.0.1:9000", table="telemetry", sender=None, query_fn=None):
        self.url = url.rstrip("/")
        self.table = table
        self._sender = sender or self._http_sender
        self._query_fn = query_fn or self._http_query

    # -- transport (real defaults; injectable in tests) -----------------------
    def _http_sender(self, body: str):
        req = urllib.request.Request(f"{self.url}/write?precision=ns", data=body.encode(),
                                     headers={"Content-Type": "text/plain"}, method="POST")
        with urllib.request.urlopen(req, timeout=10) as resp:  # noqa: S310 (configured local service)
            resp.read()
    def _http_query(self, sql: str) -> dict:
        qs = urllib.parse.urlencode({"query": sql})
        with urllib.request.urlopen(f"{self.url}/exec?{qs}", timeout=10) as resp:  # noqa: S310
            return json.loads(resp.read().decode())

    # -- line protocol ---------------------------------------------------------
    def line_for(self, device, payload: dict, ts: float | None = None) -> str:
        ts = time.time() if ts is None else ts
        fields = _flatten(payload)
        field_str = ",".join(f"{k}={_lp_field_value(v)}" for k, v in fields.items() if v is not None)
        return f"{self.table},device={_lp_escape_tag(device)} {field_str} {int(ts * 1e9)}"

    def insert(self, device, payload: dict, ts: float | None = None):
        self._sender(self.line_for(device, payload, ts))

    # -- queries ---------------------------------------------------------------
    def _exec_rows(self, sql: str):
        res = self._query_fn(sql)
        cols = [c["name"] for c in res.get("columns", [])]
        return [dict(zip(cols, row)) for row in res.get("dataset", [])]

    def count(self):
        rows = self._exec_rows(f"SELECT count() AS n FROM {self.table}")
        return int(rows[0]["n"]) if rows else 0

    def recent(self, limit=20):
        rows = self._exec_rows(
            f"SELECT * FROM {self.table} ORDER BY ts DESC LIMIT {int(limit)}")
        out = []
        for r in reversed(rows):
            payload = {k: v for k, v in r.items() if k not in ("ts", "device")}
            out.append({"ts": r.get("ts"), "device": r.get("device"), "payload": payload})
        return out

    def range_query(self, device, start_ts: float, end_ts: float, downsample: str | None = None):
        """QuestDB ranged read; `downsample` like '1m' uses SAMPLE BY ... ALIGN TO CALENDAR."""
        where = (f"device = '{device}' AND ts >= {int(start_ts * 1e9)} "
                 f"AND ts < {int(end_ts * 1e9)}")
        sample = f" SAMPLE BY {downsample} ALIGN TO CALENDAR" if downsample else ""
        return self._exec_rows(f"SELECT * FROM {self.table} WHERE {where}{sample}")

class TimescaleStore:
    kind = "timescaledb"
    def __init__(self, url, conn_factory=None):
        if conn_factory is None:
            import psycopg  # lazy, like PostgresStore
            conn_factory = lambda u: psycopg.connect(u)  # noqa: E731
        self.conn = conn_factory(url)
        self._init_ddl()

    def _init_ddl(self):
        c = self.conn
        c.execute("CREATE TABLE IF NOT EXISTS telemetry(ts TIMESTAMPTZ NOT NULL, device TEXT NOT NULL, payload JSONB NOT NULL)")
        c.execute("SELECT create_hypertable('telemetry','ts', if_not_exists => TRUE)")
        c.execute("CREATE INDEX IF NOT EXISTS telemetry_device_ts_idx ON telemetry(device, ts DESC)")
        c.execute("""CREATE MATERIALIZED VIEW IF NOT EXISTS telemetry_1m WITH (timescaledb.continuous) AS
                     SELECT time_bucket('1 minute', ts) AS bucket, device,
                            avg((payload->>'rpm')::double precision) AS rpm_avg,
                            avg((payload->>'temperature_c')::double precision) AS temperature_c_avg,
                            avg((payload->>'health')::double precision) AS health_avg,
                            count(*) AS samples
                     FROM telemetry GROUP BY bucket, device WITH NO DATA""")
        c.execute("SELECT add_retention_policy('telemetry', INTERVAL '90 days', if_not_exists => TRUE)")
        c.commit()

    def insert(self, device, payload: dict, ts: float | None = None):
        from datetime import datetime, timezone
        when = datetime.fromtimestamp(time.time() if ts is None else ts, tz=timezone.utc)
        self.conn.execute("INSERT INTO telemetry(ts,device,payload) VALUES(%s,%s,%s::jsonb)",
                          (when, device, json.dumps(payload)))
        self.conn.commit()

    def count(self):
        return self.conn.execute("SELECT COUNT(*) FROM telemetry").fetchone()[0]

    def recent(self, limit=20):
        # chronological order, matching SQLiteStore.recent semantics
        rows = self.conn.execute("SELECT ts,device,payload FROM telemetry ORDER BY ts DESC LIMIT %s", (limit,)).fetchall()
        return [{"ts": r[0], "device": r[1], "payload": r[2]} for r in reversed(rows)]

    def downsampled(self, device, bucket="1 minute"):
        return self.conn.execute(
            "SELECT bucket, rpm_avg, temperature_c_avg, health_avg FROM telemetry_1m WHERE device=%s ORDER BY bucket DESC",
            (device,)).fetchall()

def get_tsdb_store():
    """Factory from NAUTILUS_TSDB_URL (questdb:// | timescale:// | timescaledb://). None if unset."""
    url = os.environ.get("NAUTILUS_TSDB_URL", "")
    if url.startswith("questdb://"):
        host = url[len("questdb://"):]
        return QuestDBStore(url=f"http://{host}")
    if url.startswith(("timescale://", "timescaledb://", "postgresql://")):
        return TimescaleStore(url.replace("timescale://", "postgresql://", 1).replace("timescaledb://", "postgresql://", 1))
    return None
