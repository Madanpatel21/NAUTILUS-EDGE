import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest
from nautilus_twin.physics import PhysicsEngine, EngineParams
from nautilus_twin.cii import co2_tonnes, attained_cii, cii_rating, voyage_summary, segment_from_engine_log

def run(engine, seconds):
    st = None
    for _ in range(seconds):
        st = engine.step(1.0)
    return st

def test_rated_settle_and_sfc_sane():
    e = PhysicsEngine(); e.set_telegraph(100)
    st = run(e, 150)
    assert st["rpm"] == pytest.approx(1800, rel=0.03)
    assert st["shaft_power_kw"] > 350
    assert 180 <= st["sfc_g_per_kwh"] <= 230  # credible marine diesel band
    assert st["fuel_lph"] > 80

def test_propeller_cubic_law():
    ps = {}
    for tele in (50, 100):
        e = PhysicsEngine(); e.set_telegraph(tele)
        ps[tele] = run(e, 150)
    expected = (ps[100]["rpm"] / ps[50]["rpm"]) ** 3
    assert ps[100]["shaft_power_kw"] / ps[50]["shaft_power_kw"] == pytest.approx(expected, rel=0.15)
    assert ps[100]["boost_pressure_bar"] > ps[50]["boost_pressure_bar"]

def test_part_load_sfc_penalty():
    e100 = PhysicsEngine(); e100.set_telegraph(100); s100 = run(e100, 150)
    e50 = PhysicsEngine(); e50.set_telegraph(50); s50 = run(e50, 150)
    assert s50["sfc_g_per_kwh"] > s100["sfc_g_per_kwh"]

def test_genset_constant_speed_under_load_step():
    g = PhysicsEngine(mode="genset"); g.set_load_kw(200)
    s1 = run(g, 120)
    assert s1["rpm"] == pytest.approx(1500, abs=20)
    g.set_load_kw(400)
    s2 = run(g, 120)
    assert s2["rpm"] == pytest.approx(1500, abs=20)
    assert s2["fuel_lph"] > s1["fuel_lph"]

def test_wear_increases_fuel_and_drops_oil_pressure():
    secs = {}
    for w in (0.0, 0.9):
        e = PhysicsEngine(wear=w); e.set_telegraph(80)
        secs[w] = run(e, 180)
    assert secs[0.9]["fuel_lph"] > secs[0.0]["fuel_lph"] * 1.1
    assert secs[0.9]["oil_pressure_bar"] < secs[0.0]["oil_pressure_bar"]
    assert secs[0.9]["rpm"] == pytest.approx(secs[0.0]["rpm"], abs=15)  # governor holds speed

def test_cooling_fouling_raises_temperature_and_warmup():
    temps = {}
    for cf in (0.0, 0.9):
        e = PhysicsEngine(cooling_fouling=cf); e.set_telegraph(100)
        temps[cf] = run(e, 240)["temperature_c"]
    assert temps[0.9] > temps[0.0] + 5
    e = PhysicsEngine(); e.set_telegraph(75)
    t0 = e.step(1.0)["temperature_c"]; t1 = run(e, 119)["temperature_c"]
    assert t1 > t0 + 10  # cold-start warmup

def test_stop_engine_decays_and_twin_projection():
    e = PhysicsEngine(); e.set_telegraph(80); run(e, 60)
    e.stop_engine(); st = run(e, 60)
    assert st["rpm"] < 50 and st["fuel_lph"] == 0.0
    e2 = PhysicsEngine(); e2.set_telegraph(70); run(e2, 90)
    tw = e2.to_twin_state()
    for k in ("rpm", "temperature_c", "vibration_mm_s", "pressure_bar", "fuel_lph", "operating_hours", "alarms", "efficiency"):
        assert k in tw
    assert tw["efficiency"]["label"] == "physics-model"

def test_cii_arithmetic_and_rating_guard():
    assert co2_tonnes(100.0, "MDO") == pytest.approx(320.6)
    # 1000 t MDO over 10000 nm on 50000 dwt: 3.206e9 g / 5e8 dwt·nm = 6.412
    assert attained_cii(1000.0, 10000.0, 50000.0) == pytest.approx(6.412)
    assert cii_rating(6.412) .startswith("unrated")
    assert cii_rating(6.412, {"A": 5.0, "B": 7.0, "C": 9.0, "D": 12.0}) == "B"
    with pytest.raises(ValueError): attained_cii(100.0, 0.0, 50000.0)
    seg = segment_from_engine_log(hours=10.0, fuel_lph=100.0, avg_speed_kn=12.0)
    assert seg["fuel_tonnes"] == pytest.approx(0.84) and seg["distance_nm"] == pytest.approx(120.0)
    summ = voyage_summary([seg, seg], capacity_dwt=50000.0)
    assert summ["total_fuel_tonnes"] == pytest.approx(1.68) and summ["attained_cii_g_per_dwt_nm"] is not None
