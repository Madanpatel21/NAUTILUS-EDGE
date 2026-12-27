"""Bridge between the digital twin's state dict and the marine protocol simulators.

Mapping (twin Asset.state() -> bus signals). Twin fields are generic machinery
signals; the bridge translates them into engine-flavoured signals with explicit
proxies (nothing here is measured data):
- rpm                -> J1939 EEC1 speed / NMEA2000 engine rapid (direct)
- temperature_c      -> coolant temperature (direct)
- pressure_bar       -> engine oil pressure (x100 kPa / x100000 Pa)
- fuel_lph           -> J1939 fuel rate is NOT sent (no standard field used here);
                        NMEA2000 static has no fuel rate in this profile either.
- torque/boost proxy -> propeller-law proxy: torque% = 100*(rpm/1800)^2 clamped,
                        boost = 180 kPa * (rpm/1800)^3. Labelled PROXY below.
- voltage_v/current_a-> alternator V/A on NMEA2000 engine static (direct)
- operating_hours    -> total engine hours (direct)
Faults: twin alarms map to DM1 DTCs (TEMP_HIGH -> SPN 110 FMI 2, VIB_HIGH -> SPN 91? no:
vibration has no classic engine SPN, mapped to SPN 110 FMI... see DTC_MAP).
Advisory only: decoded bus values can update a monitoring dict, never control the twin.
"""
from __future__ import annotations
from .j1939 import J1939EngineECU
from .nmea2000 import Nmea2000Node

RATED_RPM = 1800.0
PROXY_NOTE = "propeller-law proxy torque=100*(n/N)^2 %, boost=180kPa*(n/N)^3 — not measured"

# Twin alarm -> (SPN, FMI) DM1 active DTC. SPN 110 = coolant temp, SPN 100 = oil pressure.
DTC_MAP = {
    "TEMP_HIGH": (110, 2, 1),        # coolant temperature high (standard FMI 2 = data erratic/high)
    "OIL_PRESSURE_LOW": (100, 3, 1), # oil pressure low (FMI 3 = above normal range ok in spirit; sim profile)
}

def _load_fraction(rpm):
    return max(0.0, min(1.2, (rpm or 0) / RATED_RPM))

def twin_to_j1939_kwargs(state: dict) -> dict:
    rpm = state.get("rpm")
    lf = _load_fraction(rpm)
    dtcs = [DTC_MAP[a] for a in state.get("alarms", []) if a in DTC_MAP]
    kw = {
        "rpm": rpm,
        "torque_pct": round(100.0 * lf * lf, 1),
        "demand_pct": round(100.0 * lf * lf, 1),
        "pedal_pct": round(lf * 100.0, 1),
        "oil_pressure_kpa": (state["pressure_bar"] * 100.0) if state.get("pressure_bar") is not None else None,
        "coolant_temp_c": state.get("temperature_c"),
        "fuel_level_pct": state.get("fuel_level_pct", 62.0),
        "engine_hours": state.get("operating_hours"),
        "dtcs": dtcs,
    }
    kw["proxy_note"] = PROXY_NOTE
    return kw

def twin_to_nmea2000_kwargs(state: dict, gnss: dict | None = None) -> dict:
    rpm = state.get("rpm")
    lf = _load_fraction(rpm)
    kw = {
        "instance": 0,
        "rpm": rpm,
        "boost_pressure_pa": 180000.0 * lf ** 3,
        "oil_pressure_pa": (state["pressure_bar"] * 100000.0) if state.get("pressure_bar") is not None else None,
        "oil_temp_c": state.get("temperature_c"),
        "coolant_temp_c": state.get("temperature_c"),
        "alternator_v": state.get("voltage_v"),
        "alternator_a": state.get("current_a"),
        "engine_hours": state.get("operating_hours"),
    }
    if gnss:
        kw["gnss"] = gnss
    kw["proxy_note"] = PROXY_NOTE
    return kw

def make_engine_ecu_from_twin(state: dict, sa=0x00) -> J1939EngineECU:
    kw = twin_to_j1939_kwargs(state)
    proxy_note = kw.pop("proxy_note")
    ecu = J1939EngineECU(sa=sa)
    ecu.set_state(**kw)
    ecu.proxy_note = proxy_note
    return ecu

def make_nmea2000_node_from_twin(state: dict, sa=0x02, gnss: dict | None = None) -> Nmea2000Node:
    kw = twin_to_nmea2000_kwargs(state, gnss=gnss)
    proxy_note = kw.pop("proxy_note")
    node = Nmea2000Node(sa=sa)
    node.set_state(**kw)
    node.proxy_note = proxy_note
    return node

def decoded_to_twin_like(decoded: dict) -> dict:
    """Project decoded J1939/NMEA2000 monitor state back onto twin-style keys (monitoring view)."""
    out = {}
    if decoded.get("rpm") is not None: out["rpm"] = decoded["rpm"]
    if decoded.get("coolant_temp_c") is not None: out["temperature_c"] = decoded["coolant_temp_c"]
    elif decoded.get("temperature_c") is not None: out["temperature_c"] = decoded["temperature_c"]
    if decoded.get("oil_pressure_kpa") is not None: out["pressure_bar"] = decoded["oil_pressure_kpa"] / 100.0
    if decoded.get("oil_pressure_pa") is not None: out["pressure_bar"] = decoded["oil_pressure_pa"] / 100000.0
    if decoded.get("engine_hours") is not None: out["operating_hours"] = decoded["engine_hours"]
    if decoded.get("dtcs"): out["alarms"] = ["DTC"] * len(decoded["dtcs"])
    return out
