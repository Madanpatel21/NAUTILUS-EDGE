import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.persistence import SQLiteStore, get_store
def test_sqlite_store_roundtrip():
    s=SQLiteStore(":memory:"); s.insert("ME-01",{"temp":80}); s.insert("ME-01",{"temp":81})
    assert s.count()==2 and s.recent(1)[0]["payload"]=={"temp":81}
def test_factory_defaults_sqlite():
    assert get_store().kind=="sqlite"
def test_api_db_stats():
    from fastapi.testclient import TestClient
    from app.main import app
    c=TestClient(app); r=c.get("/api/db/stats"); assert r.status_code==200 and r.json()["kind"]=="sqlite"
