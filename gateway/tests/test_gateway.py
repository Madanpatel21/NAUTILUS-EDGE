import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1])); sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"twin"))
from nautilus_gateway import Gateway
def test_poll_persists():
    g=Gateway(); g.run(cycles=3,interval=0); st=g.stats(); assert st["telemetry_rows"]==12 and st["watchdog_kicks"]==3
