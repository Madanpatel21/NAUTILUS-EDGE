"""NAUTILUS EDGE backend (FastAPI). Advisory monitoring only — no machinery control outputs."""
from __future__ import annotations
import json, sys, time
from pathlib import Path
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
ROOT = Path(__file__).resolve().parents[2]
for p in ["protocols","twin","gateway","ai","copilot"]:
    sys.path.insert(0, str(ROOT/p))
from nautilus_twin import DigitalTwin
from nautilus_gateway import Gateway
from nautilus_proto import ModbusDevice, build_rtu, VirtualCanBus, CanFrame, MqttBrokerSim
from nautilus_copilot import MaintenanceCopilot
sys.path.insert(0, str(ROOT/"backend"))
from app.persistence import get_store
from app.observability import REGISTRY, get_tracer, init_telemetry, install_observability, record_telemetry_insert, span
from fastapi.responses import PlainTextResponse
app = FastAPI(title="NAUTILUS EDGE API", version="0.9.0-sim")
init_telemetry("nautilus-backend")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
install_observability(app)
twin = DigitalTwin()
gw = Gateway(twin=twin, tracer=get_tracer("gateway"))
store = get_store()
history: list[dict] = []
EVENTS: list[dict] = []
def tick():
    with span("twin.tick"):
        states = gw.poll_once()
        for s in states:
            store.insert(s["id"], s); record_telemetry_insert(s["id"])
            history.append(s)
            for a in s["alarms"]: EVENTS.append({"ts":time.time(),"device":s["id"],"event":a,"state":s})
        if len(history)>4000: del history[:2000]
        if len(EVENTS)>500: del EVENTS[:250]
        return states
@app.get("/api/health")
def health(): return {"status":"ok","phase":"simulation","hardware_validated":False,"ts":time.time()}
@app.get("/metrics", response_class=PlainTextResponse)
def metrics(): return REGISTRY.render_prometheus()
@app.get("/api/overview")
def overview():
    states=tick()
    return {"assets":states,"fleet_health":round(sum(s["health"] for s in states)/len(states),1),
      "active_alarms":sum(len(s["alarms"]) for s in states),"events":EVENTS[-12:][::-1],"mode":"SIMULATED TELEMETRY"}
@app.get("/api/assets")
def assets(): return tick()
@app.post("/api/twin/inject")
def inject(device:str, mode:str):
    twin.inject(device, mode)
    return {"device":device,"mode":mode,"assets":tick()}
@app.get("/api/twin/history")
def hist(device:str|None=None, limit:int=Query(120, ge=1, le=500)):
    rows=[h for h in history if device is None or h["id"]==device]
    return rows[-limit:]
@app.get("/api/events")
def events(): return EVENTS[::-1][:200]
@app.get("/api/devices")
def devices(): return gw.stats()
@app.get("/api/ai/metrics")
def ai_metrics():
    p=ROOT/"ai"/"metrics.json"
    if p.exists(): return json.loads(p.read_text())
    return {"model":"RandomForest","note":"Run ai/scripts/train.py to generate metrics","dataset":"synthetic"}
@app.get("/api/protocols/selftest")
def proto_selftest():
    dev=ModbusDevice(1,{0:842}); resp=dev.handle(build_rtu(1,3,0,1))
    bus=VirtualCanBus(); bus.send(CanFrame(0x102,b"a")); bus.send(CanFrame(0x0A0,b"b")); order=[f.arb_id for f in bus.step()]
    return {"modbus_rtu_hex":resp.hex(),"can_arbitration_order":order,"mqtt":"in-process broker sim"}
@app.get("/api/db/stats")
def db_stats(): return {"kind":store.kind,"rows":store.count(),"recent":store.recent(5)}
copilot = MaintenanceCopilot()
@app.get("/api/copilot/status")
def copilot_status(): return copilot.status()
@app.post("/api/copilot/ask")
def copilot_ask(body: dict):
    with span("copilot.ask"):
        state = None
        device = body.get("device")
        if device and history:
            mine = [h for h in history if h["id"] == device]
            state = mine[-1] if mine else None
        result = copilot.ask(body.get("question", ""), twin_state=state)
        REGISTRY.inc("copilot_questions_total", {"result": result["status"]})
        return result
@app.get("/api/efficiency")
def efficiency(device:str="ME-01"):
    s=twin.by_id(device).state(); return {"device":device,"efficiency":s["efficiency"],"note":"Estimated from electrical proxy — not measured shaft power","state":s}
