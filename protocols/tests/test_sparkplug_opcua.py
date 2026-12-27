import sys, socket; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "twin"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gateway"))
import pytest
from nautilus_proto.sparkplug import *
from nautilus_proto.buses import MqttBrokerSim

def test_sparkplug_codec_roundtrip_datatypes():
    ms = [make_metric("rpm", 1450.5, alias=1, timestamp=100),
          make_metric("health", 97, alias=2),
          make_metric("neg", -42, datatype=DT_INT64, alias=3),
          make_metric("ok", True, alias=4),
          make_metric("mode", "normal", alias=5),
          make_metric("f32", 1.5, datatype=DT_FLOAT, alias=6),
          make_metric("raw", b"\x01\x02", alias=7)]
    dec = decode_payload(encode_payload(ms, seq=7, timestamp=999))
    assert dec["seq"] == 7 and dec["timestamp"] == 999
    got = {m.name: m.value for m in dec["metrics"]}
    assert got["rpm"] == 1450.5 and got["health"] == 97 and got["neg"] == -42
    assert got["ok"] is True and got["mode"] == "normal" and got["raw"] == b"\x01\x02"

def test_sparkplug_node_host_lifecycle():
    b = MqttBrokerSim(); host = SparkplugHost(b)
    node = SparkplugEdgeNode(b, "nautilus", "GW-EDGE-01", clock_ms=lambda: 1700000000000)
    node.register_device("ME-01", [("rpm", DT_DOUBLE), ("health", DT_INT64)])
    node.connect()
    assert host.is_online("GW-EDGE-01") and host.is_online("GW-EDGE-01", "ME-01")
    assert host.metric("GW-EDGE-01", "bdSeq") == 0
    node.publish_data({"rpm": 1450.0, "health": 97}, device_id="ME-01")
    assert host.metric("GW-EDGE-01", "rpm", device="ME-01") == 1450.0
    assert host.metric("GW-EDGE-01", "health", device="ME-01") == 97
    node.publish_data({"rpm": 1500.0, "health": 90}, device_id="ME-01")  # alias-only DDATA
    assert host.metric("GW-EDGE-01", "rpm", device="ME-01") == 1500.0
    node.disconnect()
    assert not host.is_online("GW-EDGE-01") and not host.is_online("GW-EDGE-01", "ME-01")
    node.connect()  # bdSeq must roll over
    assert host.metric("GW-EDGE-01", "bdSeq") == 1

def test_sparkplug_twin_bridge_end_to_end():
    from nautilus_twin import DigitalTwin
    b = MqttBrokerSim(); host = SparkplugHost(b)
    node = SparkplugEdgeNode(b, "nautilus", "GW-EDGE-01", clock_ms=lambda: 1700000000000)
    node.register_device("ME-01", TWIN_METRIC_SPECS)
    node.connect()
    st = DigitalTwin().step_all(1.0)[0]
    node.publish_data(twin_state_to_sparkplug_values(st), device_id="ME-01")
    assert host.metric("GW-EDGE-01", "rpm", device="ME-01") == pytest.approx(st["rpm"])
    assert host.metric("GW-EDGE-01", "temperature_c", device="ME-01") == pytest.approx(st["temperature_c"])
    assert host.metric("GW-EDGE-01", "health", device="ME-01") == int(round(st["health"]))

def _free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

def test_opcua_gateway_client_reads_twin_state():
    pytest.importorskip("asyncua")
    from nautilus_gateway.opcua_server import OpcUaGateway
    from nautilus_twin import DigitalTwin
    from asyncua import ua
    from asyncua.sync import Client
    port = _free_port()
    gw = OpcUaGateway(port=port)
    try:
        st = DigitalTwin().step_all(1.0)[0]
        gw.update_asset(st); gw.start()
        with Client(f"opc.tcp://127.0.0.1:{port}/nautilus/") as client:
            rpm_id = ua.NodeId.from_string(gw.variable_nodeid("ME-01", "rpm"))
            assert client.get_node(rpm_id).get_value() == pytest.approx(st["rpm"])
            names = [c.read_browse_name().Name for c in client.get_node(ua.NodeIds.ObjectsFolder).get_children()]
            assert "NautilusEdge" in names
            gw.update_asset({**st, "rpm": 777.0})
            assert client.get_node(rpm_id).get_value() == 777.0
            temp_id = ua.NodeId.from_string(gw.variable_nodeid("ME-01", "temperature_c"))
            assert client.get_node(temp_id).get_value() == pytest.approx(st["temperature_c"])
    finally:
        gw.stop()
