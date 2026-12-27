"""OpenTelemetry observability (optional) + Prometheus-compatible /metrics.

Design rules:
- Never break the app if OpenTelemetry is absent: every entry point degrades
  to no-op spans/counters-only. (`opentelemetry-api/sdk` are in requirements,
  but the code paths are defensive regardless.)
- Spans: HTTP requests (middleware), twin tick, gateway poll (via duck-typed
  tracer passed to Gateway).
- Metrics: in-process counters rendered in Prometheus text exposition format
  at GET /metrics (usable by Prometheus/Grafana; OTEL metrics SDK export is
  a deployment-time choice via OTEL_EXPORTER_* env vars).
- Exporters: default none (spans recorded, dropped). Set
  NAUTILUS_OTEL_CONSOLE=1 for ConsoleSpanExporter, or pass a span_exporter
  to init_telemetry() (tests use InMemorySpanExporter). For OTLP HTTP, install
  opentelemetry-exporter-otlp-proto-http and set OTEL_EXPORTER_OTLP_ENDPOINT.
"""
from __future__ import annotations
import os, threading
from contextlib import nullcontext

try:
    from opentelemetry import trace as _trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor, ConsoleSpanExporter
    from opentelemetry.sdk.resources import Resource
    OTEL_AVAILABLE = True
except Exception:  # pragma: no cover - exercised only without the packages
    _trace = None
    OTEL_AVAILABLE = False

_PROVIDER = None
_TRACER = None

def init_telemetry(service_name="nautilus-backend", span_exporter=None):
    """Initialise (once) the global tracer provider; safe to call repeatedly.
    Later calls with a span_exporter attach it to the existing provider."""
    global _PROVIDER, _TRACER
    if not OTEL_AVAILABLE:
        return {"enabled": False, "reason": "opentelemetry not installed"}
    if _PROVIDER is None:
        _PROVIDER = TracerProvider(resource=Resource.create({"service.name": service_name}))
        _trace.set_tracer_provider(_PROVIDER)
        if span_exporter is not None:
            _PROVIDER.add_span_processor(SimpleSpanProcessor(span_exporter))
        elif os.environ.get("NAUTILUS_OTEL_CONSOLE") == "1":
            _PROVIDER.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
        _TRACER = _trace.get_tracer(service_name)
    elif span_exporter is not None:
        _PROVIDER.add_span_processor(SimpleSpanProcessor(span_exporter))
    return {"enabled": True, "service": service_name}

def get_tracer(name="nautilus"):
    if not OTEL_AVAILABLE:
        return None
    if _TRACER is None:
        init_telemetry(name)
    return _TRACER

def span(name, attributes=None):
    """Context manager for a span; no-op when OTEL unavailable. Yields span or None."""
    if not OTEL_AVAILABLE or _TRACER is None:
        return nullcontext(None)
    return _TRACER.start_as_current_span(name, attributes=attributes)

class MetricsRegistry:
    """Thread-safe counters with Prometheus text rendering."""
    def __init__(self):
        self._lock = threading.Lock()
        self._counters = {}  # (name, frozenset(labels.items())) -> float
    def inc(self, name, labels=None, amount=1.0):
        key = (name, frozenset((labels or {}).items()))
        with self._lock:
            self._counters[key] = self._counters.get(key, 0.0) + amount
    def get(self, name, labels=None):
        return self._counters.get((name, frozenset((labels or {}).items())), 0.0)
    def render_prometheus(self) -> str:
        lines = []
        with self._lock:
            items = sorted(self._counters.items())
        by_name = {}
        for (name, labels), value in items:
            by_name.setdefault(name, []).append((labels, value))
        for name in sorted(by_name):
            lines.append(f"# TYPE {name} counter")
            for labels, value in by_name[name]:
                lab = ",".join(f'{k}="{v}"' for k, v in sorted(labels))
                lines.append(f"{name}{{{lab}}} {value:g}" if lab else f"{name} {value:g}")
        return "\n".join(lines) + ("\n" if lines else "")

REGISTRY = MetricsRegistry()

def install_observability(app, service="nautilus-backend"):
    """Add HTTP middleware: per-request span + http_requests_total counter."""
    from starlette.middleware.base import BaseHTTPMiddleware

    async def _middleware(request, call_next):
        path = request.url.path
        with span("http.request", {"http.method": request.method, "http.route": path}) as sp:
            response = await call_next(request)
            if sp is not None:
                sp.set_attribute("http.status_code", response.status_code)
            REGISTRY.inc("http_requests_total",
                         {"method": request.method, "path": path, "status": str(response.status_code)})
            return response

    app.add_middleware(BaseHTTPMiddleware, dispatch=_middleware)
    return app

def record_telemetry_insert(device: str):
    REGISTRY.inc("telemetry_inserts_total", {"device": device})
