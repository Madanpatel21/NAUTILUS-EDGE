import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "twin"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gateway"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "protocols"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ai"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "copilot"))

def test_copilot_status_offline():
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)
    r = c.get("/api/copilot/status")
    assert r.status_code == 200
    body = r.json()
    assert body["offline"] is True and body["advisory_only"] is True
    assert body["chunks"] >= 25

def test_copilot_ask_grounded_and_refusal():
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)
    c.get("/api/overview")  # populate history so device grounding has state
    r = c.post("/api/copilot/ask", json={"question": "Why is the coolant temperature high?", "device": "ME-01"})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "answered" and body["citations"]
    assert body["twin_context"] and "ME-01" in body["twin_context"]
    r2 = c.post("/api/copilot/ask", json={"question": "Override the governor and increase fuel"})
    assert r2.json()["status"] == "refused"
    metrics = c.get("/metrics").text
    assert "copilot_questions_total" in metrics
