import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "twin"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gateway"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "protocols"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ai"))

def test_metrics_registry_render():
    from app.observability import MetricsRegistry
    r = MetricsRegistry()
    r.inc("http_requests_total", {"method": "GET", "status": "200", "path": "/api/health"})
    r.inc("http_requests_total", {"method": "GET", "status": "200", "path": "/api/health"})
    r.inc("telemetry_inserts_total", {"device": "ME-01"}, amount=4)
    out = r.render_prometheus()
    assert "# TYPE http_requests_total counter" in out
    assert 'http_requests_total{method="GET",path="/api/health",status="200"} 2' in out
    assert 'telemetry_inserts_total{device="ME-01"} 4' in out
    assert r.get("telemetry_inserts_total", {"device": "ME-01"}) == 4

def test_http_spans_and_metrics_endpoint():
    pytest = __import__("pytest")
    pytest.importorskip("opentelemetry")
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
    from app import observability
    exporter = InMemorySpanExporter()
    observability.init_telemetry("nautilus-backend", span_exporter=exporter)
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)
    assert c.get("/api/health").status_code == 200
    assert c.get("/api/overview").status_code == 200  # triggers tick -> inserts
    m = c.get("/metrics")
    assert m.status_code == 200
    text = m.text
    assert "http_requests_total" in text and "telemetry_inserts_total" in text
    names = [s.name for s in exporter.get_finished_spans()]
    assert "http.request" in names and "twin.tick" in names and "gateway.poll" in names
    health_span = next(s for s in exporter.get_finished_spans() if s.name == "http.request")
    assert health_span.attributes.get("http.status_code") == 200

def test_gateway_poll_span_with_duck_typed_tracer():
    pytest = __import__("pytest")
    pytest.importorskip("opentelemetry")
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
    from nautilus_gateway import Gateway
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("gateway-test")
    g = Gateway(tracer=tracer)
    g.poll_once()
    names = [s.name for s in exporter.get_finished_spans()]
    assert "gateway.poll" in names

def test_span_context_noop_safe():
    from app.observability import span
    with span("anything", {"k": "v"}) as sp:
        assert sp is None or hasattr(sp, "set_attribute")
