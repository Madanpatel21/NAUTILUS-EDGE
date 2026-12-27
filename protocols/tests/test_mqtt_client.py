import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nautilus_proto.mqtt_client import topic_for, build_message
def test_topic_and_message():
    assert topic_for("GW-EDGE-01","ME-01")=="nautilus/edge/GW-EDGE-01/ME-01/telemetry"
    t,m,q=build_message("GW-EDGE-01","ME-01",{"rpm":1450}); assert b"1450" in m and q==1
