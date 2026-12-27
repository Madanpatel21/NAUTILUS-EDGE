import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nautilus_twin import DigitalTwin
def test_fault_injection_alarms():
    t=DigitalTwin(); t.inject("ME-01","fault")
    s=None
    for _ in range(120): s=t.by_id("ME-01").step(1.0)
    assert s["temperature_c"]>95 or "TEMP_HIGH" in s["alarms"] or s["health"]<60
def test_disconnect():
    t=DigitalTwin(); t.inject("ME-01","disconnected"); s=t.by_id("ME-01").step(1.0)
    assert not s["online"] and s["health"]==0
def test_efficiency_labelled():
    t=DigitalTwin(); s=t.by_id("ME-01").step(1.0); assert s["efficiency"]["label"]=="estimated"
