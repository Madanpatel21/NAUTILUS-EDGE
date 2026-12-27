import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nautilus_copilot import MaintenanceCopilot, chunk_markdown, load_corpus
from nautilus_copilot.copilot import LlamaCppBackend, summarize_twin_state

FAULTY = {"id": "ME-01", "rpm": 1452.2, "temperature_c": 104.3, "vibration_mm_s": 8.9,
          "pressure_bar": 5.1, "health": 52.0, "alarms": ["TEMP_HIGH", "VIB_HIGH"], "online": True}
HEALTHY = {"id": "ME-01", "rpm": 1450.0, "temperature_c": 83.0, "vibration_mm_s": 2.5,
           "pressure_bar": 5.5, "health": 97.0, "alarms": [], "online": True}

def test_corpus_loads_and_chunks():
    chunks = load_corpus()
    assert len(chunks) >= 25
    docs = {c.doc_id for c in chunks}
    assert "01-engine-cooling-and-temperature" in docs
    assert "05-marine-protocols-j1939-nmea2000" in docs
    assert all("§" not in c.text[:1] for c in chunks)

def test_chunk_markdown_splits_sections(tmp_path):
    md = "# My Manual\n\nIntro text.\n\n## Brakes\n\nBrake pads wear.\n\nMore brake text here.\n\n## Tyres\n\nTyre pressure matters.\n"
    chunks = chunk_markdown("my-manual", md)
    sections = {c.section for c in chunks}
    assert "Brakes" in sections and "Tyres" in sections
    assert all(c.title == "My Manual" for c in chunks)

def test_retrieval_points_at_right_section():
    c = MaintenanceCopilot()
    r = c.ask("How do I read DM1 diagnostic trouble codes on J1939?")
    assert r["status"] == "answered"
    assert r["citations"][0]["doc"] == "05-marine-protocols-j1939-nmea2000"
    assert "DM1" in r["citations"][0]["section"]
    assert "[Demo Manual" in r["answer"]  # inline citations present

def test_coolant_question_grounded_in_twin_state():
    c = MaintenanceCopilot()
    r = c.ask("Why is the coolant temperature high?", twin_state=FAULTY)
    assert r["status"] == "answered"
    assert "104.3" in r["twin_context"] and "TEMP_HIGH" in r["twin_context"]
    assert "ABOVE" in r["twin_context"]
    assert r["citations"]

def test_healthy_state_not_flagged():
    ctx = summarize_twin_state(HEALTHY)
    assert "ABOVE" not in ctx and "alarms: none" in ctx

def test_disconnected_sensor_warned():
    ctx = summarize_twin_state({**HEALTHY, "online": False})
    assert "disconnected" in ctx

def test_control_requests_refused():
    c = MaintenanceCopilot()
    for q in ["Increase the fuel rack to 80% and override the governor",
              "Shut down the engine now",
              "Set the boost pressure higher please"]:
        r = c.ask(q)
        assert r["status"] == "refused", q
        assert "advisory-only" in r["answer"]

def test_off_topic_abstains():
    c = MaintenanceCopilot()
    r = c.ask("What is the weather forecast for tomorrow?")
    assert r["status"] == "abstained"
    assert r["citations"] == []

def test_status_reports_offline_and_backend():
    c = MaintenanceCopilot()
    st = c.status()
    assert st["offline"] is True and st["advisory_only"] is True
    assert st["llm_available"] is False  # no llama_cpp/weights in sandbox
    assert "extractive" in st["active_backend"]
    assert st["chunks"] >= 25

def test_llama_backend_unavailable_without_weights(monkeypatch):
    monkeypatch.setenv("NAUTILUS_COPILOT_MODEL", "/nonexistent/model.gguf")
    assert LlamaCppBackend().available() is False

def test_answer_always_has_disclaimer_and_citations():
    c = MaintenanceCopilot()
    r = c.ask("What causes vibration to rise?")
    assert "Advisory only" in r["disclaimer"]
    assert all("section" in cit and cit["section"] for cit in r["citations"])
    assert "§" in r["answer"]
