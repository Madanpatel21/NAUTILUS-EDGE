"""Demo: offline copilot questions answered from manuals + live twin state.

Uses the v1 twin with a fault injected (TEMP_HIGH + VIB_HIGH) so the
grounding path is exercised end-to-end. Run from repo root:
    python3 copilot/scripts/demo_copilot.py
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "copilot"))
sys.path.insert(0, str(ROOT / "twin"))
from nautilus_copilot import MaintenanceCopilot
from nautilus_twin import DigitalTwin

twin = DigitalTwin()
state = None
for _ in range(30):
    states = twin.step_all(1.0)
    state = next(s for s in states if s["id"] == "ME-01")
# inject a developing fault, then capture the grounded state
twin.by_id("ME-01").wear = 0.85
for _ in range(20):
    states = twin.step_all(1.0)
    state = next(s for s in states if s["id"] == "ME-01")
print("Twin state:", {k: state[k] for k in ("id", "temperature_c", "vibration_mm_s", "health", "alarms")})

copilot = MaintenanceCopilot()
print("Status:", copilot.status())
for q in ["Why is ME-01 unhealthy?",
          "Why is the coolant temperature high?",
          "Increase the fuel rack to 80%"]:
    r = copilot.ask(q, twin_state=state)
    print(f"\nQ: {q}\n[{r['status']} | confidence {r['confidence']} | backend {r['backend']}]")
    if r.get("twin_context"): print("Twin:", r["twin_context"])
    print("A:", r["answer"])
    print("Disclaimer:", r["disclaimer"])
