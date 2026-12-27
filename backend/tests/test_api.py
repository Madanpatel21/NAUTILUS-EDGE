import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from app.main import app
c=TestClient(app)
def test_health(): r=c.get("/api/health"); assert r.status_code==200 and r.json()["hardware_validated"] is False
def test_overview(): r=c.get("/api/overview"); assert r.status_code==200 and len(r.json()["assets"])==4
def test_protocols(): r=c.get("/api/protocols/selftest"); assert r.json()["can_arbitration_order"]==[160,258]
