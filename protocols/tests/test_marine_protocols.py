import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "twin"))
import pytest
from nautilus_proto.j1939 import *
from nautilus_proto.nmea2000 import *
from nautilus_proto.marine_bridge import *
from nautilus_proto.buses import CanFrame, VirtualCanBus, can_arbitrate

# --- J1939 ID structure ---
def test_j1939_id_roundtrip_pdu1_pdu2():
    arb = make_id(3, PGN_EEC1, 0x00); j = parse_id(arb)
    assert (j.priority, j.pgn, j.source, j.dest) == (3, PGN_EEC1, 0x00, None)
    arb = make_id(6, PGN_REQUEST, 0x03, dest=0x00); j = parse_id(arb)
    assert (j.priority, j.pgn, j.source, j.dest) == (6, PGN_REQUEST, 0x03, 0x00)
    with pytest.raises(ValueError): make_id(3, PGN_EEC1, 0, dest=5)
    with pytest.raises(ValueError): parse_id(1 << 29)

def test_nmea2000_pgn_with_data_page_bit():
    # PGNs > 65535 carry DP=1 in bit 24 (e.g. 127488 = DP1/PF 0xF2/PS 0x00)
    for pgn in (127488, 127489, 129029, 126992):
        j = parse_id(make_id(3, pgn, 2))
        assert j.pgn == pgn and j.source == 2

# --- J1939 engine PGNs ---
def test_eec1_roundtrip():
    d = parse_eec1(build_eec1(0, 1450.0, 55.0, demand_pct=40.0).data)
    assert d["rpm"] == pytest.approx(1450.0) and d["torque_pct"] == 55 and d["demand_pct"] == 40
    assert parse_eec1(bytes([0xFF, 0xFF, 0xFF, 0xFF]))["rpm"] is None  # invalid marker

def test_efl_and_hours_roundtrip():
    d = parse_efl_p1(build_efl_p1(0, 420.0, 82.0, 62.0).data)
    assert d["oil_pressure_kpa"] == 420.0 and d["coolant_temp_c"] == 82.0
    assert parse_total_hours(build_total_hours(0, 12480.0).data)["engine_hours"] == pytest.approx(12480.0, abs=0.1)

def test_dm1_pack_and_multi_dtc_bam():
    assert unpack_dtc(pack_dtc(110, 2, 3)) == {"spn": 110, "fmi": 2, "occurrence": 3, "cm": 0}
    frames = build_dm1_frames(0, [(110, 2, 3), (100, 3, 1)])
    assert len(frames) > 1  # >1 DTC must use BAM transport
    m = J1939Monitor().feed_all(frames)
    assert [(d["spn"], d["fmi"]) for d in m["dtcs"]] == [(110, 2), (100, 3)]
    assert J1939Monitor().feed_all(build_dm1_frames(0, []))["dtcs"] == []

def test_address_claim_and_request_flow():
    ecu = J1939EngineECU(sa=0); ecu.set_state(rpm=1450, torque_pct=55)
    name = parse_address_claim(ecu.startup_frames()[0].data)["name"]
    assert name == ecu.name
    tx = ecu.handle(build_request(3, 0, PGN_EEC1))
    assert parse_id(tx[0].arb_id).pgn == PGN_ACK
    assert parse_eec1(tx[1].data)["rpm"] == 1450.0
    assert ecu.handle(build_request(3, 5, PGN_EEC1)) == []  # not addressed to us

def test_tp_bam_fragment_reassemble():
    payload = bytes(range(25))
    frames = fragment_bam(0, 65257, payload)
    assert parse_id(frames[0].arb_id).pgn == PGN_TP_CM
    r = TpReassembler(); out = None
    for f in frames: out = r.feed(f) or out
    assert out == (65257, payload)
    with pytest.raises(ValueError): fragment_bam(0, 65257, b"short")

def test_ecu_cyclic_to_monitor():
    ecu = J1939EngineECU(sa=0)
    ecu.set_state(rpm=1800, torque_pct=72, pedal_pct=80, oil_pressure_kpa=480,
                  coolant_temp_c=85, engine_hours=500.0, dtcs=[])
    m = J1939Monitor().feed_all(ecu.cyclic_frames())
    assert m["rpm"] == 1800.0 and m["torque_pct"] == 72 and m["pedal_pct"] == pytest.approx(80.0, abs=0.5)
    assert m["oil_pressure_kpa"] == 480.0 and m["coolant_temp_c"] == 85.0 and m["dtcs"] == []

# --- NMEA 2000 ---
def test_nmea2000_engine_roundtrip_fastpacket():
    frames = build_engine_static_frames(2, 0, 420000, 95.5, 82.0, 27.8, 42.0, 12480.5)
    assert len(frames) == 3  # 15-byte payload = fast packet
    m = Nmea2000Monitor().feed_all(frames)
    assert m["oil_pressure_pa"] == 420000.0
    assert m["coolant_temp_c"] == pytest.approx(82.0, abs=0.05)
    assert m["alternator_v"] == pytest.approx(27.8, abs=0.02)
    assert m["engine_hours"] == pytest.approx(12480.5, abs=0.01)
    r = parse_engine_rapid(build_engine_rapid(2, 0, 1450.0, 120000).data)
    assert r["rpm"] == 1450.0 and r["boost_pressure_pa"] == 120000.0

def test_nmea2000_gnss_and_time_and_cog():
    frames = build_gnss_frames(2, days_since_1970=20400, ms_since_midnight=45296000,
                               lat_deg=13.0827, lon_deg=80.2707, altitude_m=12.5, num_satellites=11)
    m = Nmea2000Monitor().feed_all(frames)
    assert m["gnss"]["lat_deg"] == pytest.approx(13.0827, abs=1e-6)
    assert m["gnss"]["num_satellites"] == 11
    t = parse_system_time(build_system_time(2, 20400, 45296).data)
    assert t == {"days_since_1970": 20400, "seconds_since_midnight": 45296}
    c = parse_cog_sog(build_cog_sog(2, 7, 1.2, 3.4).data)
    assert c["cog_rad"] == pytest.approx(1.2, abs=1e-3) and c["sog_mps"] == pytest.approx(3.4, abs=0.01)
    with pytest.raises(ValueError): fastpacket_fragment(2, PGN_GNSS_POSITION, bytes(224))

def test_nmea0183_gga_rmc_and_checksum():
    s = build_gga(lat_deg=13.0827, lon_deg=80.2707, altitude_m=12.5)
    d = parse_gga(s)
    assert d["lat_deg"] == pytest.approx(13.0827, abs=1e-4) and d["fix"] == 1
    r = parse_rmc(build_rmc(lat_deg=13.0827, lon_deg=80.2707, speed_kn=6.5, course_deg=123.4))
    assert r["speed_kn"] == 6.5 and r["status"] == "A"
    bad = s[:-1] + ("0" if s[-1] != "0" else "1")
    with pytest.raises(ValueError): parse_gga(bad)

# --- Twin bridge (integration) ---
def test_twin_bridge_j1939_normal_and_fault():
    from nautilus_twin import DigitalTwin
    tw = DigitalTwin(); st = tw.step_all(1.0)[0]
    ecu = make_engine_ecu_from_twin(st)
    m = J1939Monitor().feed_all(ecu.cyclic_frames())
    assert m["rpm"] == pytest.approx(st["rpm"], abs=1.0)          # 0.125 rpm/bit
    assert m["coolant_temp_c"] == pytest.approx(st["temperature_c"], abs=1.0)  # 1 C/bit
    assert m["oil_pressure_kpa"] == pytest.approx(st["pressure_bar"] * 100, abs=4.0)
    assert m["dtcs"] == []
    tw.inject("ME-01", "fault")
    st2 = None
    for _ in range(200):
        st2 = tw.step_all(1.0)[0]
        if "TEMP_HIGH" in st2["alarms"]: break
    assert "TEMP_HIGH" in st2["alarms"]
    m2 = J1939Monitor().feed_all(make_engine_ecu_from_twin(st2).cyclic_frames())
    assert [(d["spn"], d["fmi"]) for d in m2["dtcs"]] == [(110, 2)]

def test_twin_bridge_nmea2000_roundtrip():
    from nautilus_twin import DigitalTwin
    tw = DigitalTwin(); st = tw.step_all(1.0)[0]
    node = make_nmea2000_node_from_twin(st)
    m = Nmea2000Monitor().feed_all(node.cyclic_frames())
    assert m["rpm"] == pytest.approx(st["rpm"], abs=0.25)
    assert m["coolant_temp_c"] == pytest.approx(st["temperature_c"], abs=0.05)
    assert m["oil_pressure_pa"] == pytest.approx(st["pressure_bar"] * 100000, abs=100)
    assert decoded_to_twin_like({"rpm": m["rpm"]})["rpm"] == m["rpm"]

def test_marine_arbitration_priority_order():
    frames = [build_address_claim(0, 0x1), build_eec1(0, 1450, 50)] + fragment_bam(0, 65257, bytes(range(20)))
    prios = [parse_id(f.arb_id).priority for f in can_arbitrate(frames)]
    assert prios == sorted(prios) and prios[0] == 3 and prios[-1] == 7

def test_virtual_bus_end_to_end():
    from nautilus_twin import DigitalTwin
    st = DigitalTwin().step_all(1.0)[0]
    bus = VirtualCanBus(); ecu = make_engine_ecu_from_twin(st)
    for f in ecu.startup_frames() + ecu.handle(build_request(3, 0, PGN_EEC1)):
        bus.send(f)
    m = J1939Monitor().feed_all(bus.step())
    assert m["rpm"] == pytest.approx(st["rpm"], abs=1.0) and "name" in m
