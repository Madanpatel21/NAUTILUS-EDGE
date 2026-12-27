import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "twin"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gateway"))
from app.tsdb import QuestDBStore, TimescaleStore, get_tsdb_store

PAYLOAD = {"rpm": 1452.2, "temperature_c": 83.4, "health": 94, "operating_hours": 12480,
           "alarms": [], "efficiency": {"est_kw_proxy": 88.75}}

def test_questdb_line_protocol_format():
    sent = []
    q = QuestDBStore(url="http://127.0.0.1:9000", sender=sent.append,
                     query_fn=lambda sql: {"columns": [{"name": "n"}], "dataset": [[7]]})
    q.insert("ME-01", PAYLOAD, ts=1700000000.0)
    line = sent[0]
    assert line.startswith("telemetry,device=ME-01 ")
    assert "rpm=1452.2" in line and "health=94i" in line and "operating_hours=12480i" in line
    assert "efficiency_est_kw_proxy=88.75" in line  # nested dict flattened
    assert line.rstrip().endswith(str(int(1700000000.0 * 1e9)))
    assert q.count() == 7

def test_questdb_recent_and_range_sql():
    captured = {}
    def fake_query(sql):
        captured["sql"] = sql
        return {"columns": [{"name": "ts"}, {"name": "device"}, {"name": "rpm"}],
                "dataset": [[2, "ME-01", 1500.0], [1, "ME-01", 1450.0]]}
    q = QuestDBStore(sender=lambda body: None, query_fn=fake_query)
    rows = q.recent(2)
    assert [r["payload"]["rpm"] for r in rows] == [1450.0, 1500.0]  # chronological
    assert "ORDER BY ts DESC LIMIT 2" in captured["sql"]
    q.range_query("ME-01", 100.0, 200.0, downsample="1m")
    assert "SAMPLE BY 1m ALIGN TO CALENDAR" in captured["sql"]
    assert "device = 'ME-01'" in captured["sql"]

class FakeConn:
    def __init__(self): self.calls = []
    def execute(self, sql, params=None):
        self.calls.append((sql, params))
        outer = self
        class Cur:
            def fetchone(self):
                if "COUNT" in sql: return (3,)
                return (None,)
            def fetchall(self):
                if "ORDER BY" in sql: return [("t2", "ME-01", {"rpm": 1.0}), ("t1", "ME-01", {"rpm": 0.9})]
                return []
        return Cur()
    def commit(self): self.calls.append(("COMMIT", None))

def test_timescale_ddl_and_crud_sql():
    fake = FakeConn()
    ts = TimescaleStore("postgresql://x", conn_factory=lambda url: fake)
    ddl = " ".join(c[0] for c in fake.calls)
    assert "create_hypertable" in ddl
    assert "telemetry_1m" in ddl and "timescaledb.continuous" in ddl
    assert "add_retention_policy" in ddl
    fake.calls.clear()
    ts.insert("ME-01", PAYLOAD, ts=1700000000.0)
    assert fake.calls[0][0].startswith("INSERT INTO telemetry")
    assert fake.calls[0][1][1] == "ME-01"
    assert ts.count() == 3
    assert [r["payload"]["rpm"] for r in ts.recent(2)] == [0.9, 1.0]  # chronological
    ts.downsampled("ME-01")
    assert "telemetry_1m" in fake.calls[-1][0]

def test_tsdb_factory_env(monkeypatch):
    monkeypatch.setenv("NAUTILUS_TSDB_URL", "questdb://127.0.0.1:9000")
    store = get_tsdb_store()
    assert store.kind == "questdb" and store.url == "http://127.0.0.1:9000"
    monkeypatch.delenv("NAUTILUS_TSDB_URL")
    assert get_tsdb_store() is None
