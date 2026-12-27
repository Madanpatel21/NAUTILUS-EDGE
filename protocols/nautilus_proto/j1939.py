"""SAE J1939 simulator (CAN 2.0B, 29-bit IDs) — engine ECU + monitor.

Scope & honesty: this is a *simulator profile* implementing the well-known J1939
structures (29-bit ID fields, PDU1/PDU2, BAM transport protocol, DM1 DTC packing,
address claim, request/ack) with the standard SPN scalings for the engine PGNs
below. Byte layouts follow common J1939 practice (J1939-71 SPN definitions);
before talking to a real ECU, verify each SPN's start byte/scaling against
J1939-71 and the engine maker's documentation. Advisory monitoring only —
nothing here sends control commands (no throttle/speed demand TX paths).
"""
from __future__ import annotations
from dataclasses import dataclass
from .buses import CanFrame, VirtualCanBus

# --- 29-bit ID structure -------------------------------------------------
# bits 28-26 priority | 25 reserved | 24 data page | 23-16 PF | 15-8 PS | 7-0 SA
# PF >= 240: PDU2, PS = group extension (part of PGN). PF < 240: PDU1, PS = destination.
@dataclass
class J1939Id:
    priority: int
    pgn: int
    source: int
    dest: int | None = None  # PDU1 only

def parse_id(arb_id: int) -> J1939Id:
    if not (0 <= arb_id < (1 << 29)):
        raise ValueError(f"J1939 ID out of 29-bit range: {arb_id:#x}")
    dp = (arb_id >> 24) & 0x1
    pf = (arb_id >> 16) & 0xFF
    ps = (arb_id >> 8) & 0xFF
    sa = arb_id & 0xFF
    if pf >= 240:
        return J1939Id(priority=(arb_id >> 26) & 0x7, pgn=(dp << 16) | (pf << 8) | ps, source=sa)
    return J1939Id(priority=(arb_id >> 26) & 0x7, pgn=(dp << 16) | (pf << 8), source=sa, dest=ps)

def make_id(priority: int, pgn: int, source: int, dest: int | None = None) -> int:
    dp = (pgn >> 16) & 0x1
    pf = (pgn >> 8) & 0xFF
    if pf >= 240:
        ps = pgn & 0xFF
        if dest is not None:
            raise ValueError("PDU2 PGN has no destination byte")
    else:
        if dest is None:
            raise ValueError("PDU1 PGN requires a destination address")
        ps = dest
    return ((priority & 0x7) << 26) | (dp << 24) | (pf << 16) | (ps << 8) | (source & 0xFF)

def _frame(priority, pgn, sa, data, dest=None):
    return CanFrame(arb_id=make_id(priority, pgn, sa, dest), data=bytes(data), extended=True)

def _clamp_u8(v): return max(0, min(0xFF, int(round(v))))
def _pct_byte(pct):  # J1939 -125 offset, 1 %/bit
    return _clamp_u8(pct + 125)

# --- PGNs (engine profile) ------------------------------------------------
PGN_EEC1 = 61444        # Electronic Engine Controller 1
PGN_EEC2 = 61445        # Electronic Engine Controller 2
PGN_EFL_P1 = 65263      # Engine Fluid Level/Pressure 1
PGN_TOTAL_HOURS = 65253 # Total Engine Hours (SPN 247)
PGN_DM1 = 65226         # Diagnostic Message 1 (active DTCs)
PGN_ADDRESS_CLAIM = 60928
PGN_REQUEST = 59904
PGN_ACK = 59392
PGN_TP_CM = 60160       # Transport Protocol, connection management
PGN_TP_DT = 60159       # Transport Protocol, data transfer

_INVALID16 = 0xFFFF

def build_eec1(sa, rpm, torque_pct, demand_pct=0.0, priority=3):
    """EEC1: B1 demand %torque (-125 offs), B2 actual %torque (-125), B3-4 speed (0.125 rpm/bit, SPN 190)."""
    speed_raw = _INVALID16 if rpm is None else max(0, min(0xFFFE, int(round(rpm / 0.125))))
    data = [_pct_byte(demand_pct), _pct_byte(torque_pct),
            speed_raw & 0xFF, (speed_raw >> 8) & 0xFF, 0xFF, 0xFF, 0xFF, 0xFF]
    return _frame(priority, PGN_EEC1, sa, data)

def parse_eec1(data: bytes) -> dict:
    if len(data) < 4: raise ValueError("EEC1 needs >=4 bytes")
    raw = data[2] | (data[3] << 8)
    return {"demand_pct": data[0] - 125, "torque_pct": data[1] - 125,
            "rpm": None if raw == _INVALID16 else raw * 0.125}

def build_eec2(sa, pedal_pct, priority=3):
    """EEC2 (sim profile): B1 accelerator pedal position (SPN 91, 0.4 %/bit)."""
    raw = 0xFF if pedal_pct is None else _clamp_u8(pedal_pct / 0.4)
    return _frame(priority, PGN_EEC2, sa, [raw, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF])

def parse_eec2(data: bytes) -> dict:
    if len(data) < 1: raise ValueError("EEC2 needs >=1 byte")
    return {"pedal_pct": None if data[0] == 0xFF else round(data[0] * 0.4, 1)}

def build_efl_p1(sa, oil_pressure_kpa, coolant_temp_c, fuel_level_pct=None, priority=5):
    """EFL/P1 (sim profile): B2 fuel level (0.4 %/bit), B5 oil pressure (SPN 100, 4 kPa/bit),
    B6 coolant temperature (SPN 110, 1 C/bit, -40 offset). Unused bytes 0xFF (J1939 convention)."""
    def b(v, scale, offs, invalid=0xFF):
        return invalid if v is None else _clamp_u8((v - offs) / scale)
    data = [0xFF, b(fuel_level_pct, 0.4, 0.0), 0xFF, 0xFF,
            b(oil_pressure_kpa, 4.0, 0.0), b(coolant_temp_c, 1.0, -40.0), 0xFF, 0xFF]
    return _frame(priority, PGN_EFL_P1, sa, data)

def parse_efl_p1(data: bytes) -> dict:
    if len(data) < 6: raise ValueError("EFL/P1 needs >=6 bytes")
    return {"fuel_level_pct": None if data[1] == 0xFF else round(data[1] * 0.4, 1),
            "oil_pressure_kpa": None if data[4] == 0xFF else data[4] * 4.0,
            "coolant_temp_c": None if data[5] == 0xFF else data[5] - 40.0}

def build_total_hours(sa, hours, priority=5):
    """PGN 65253 (sim profile): B1-4 total engine hours, 0.05 h/bit (SPN 247)."""
    raw = 0xFFFFFFFF if hours is None else max(0, min(0xFFFFFFFE, int(round(hours / 0.05))))
    data = [(raw >> (8 * i)) & 0xFF for i in range(4)] + [0xFF] * 4
    return _frame(priority, PGN_TOTAL_HOURS, sa, data)

def parse_total_hours(data: bytes) -> dict:
    if len(data) < 4: raise ValueError("total hours needs >=4 bytes")
    raw = int.from_bytes(data[:4], "little")
    return {"engine_hours": None if raw == 0xFFFFFFFF else round(raw * 0.05, 2)}

# --- DM1 active DTCs -------------------------------------------------------
def pack_dtc(spn: int, fmi: int, occurrence: int = 1, cm: int = 0) -> bytes:
    """J1939 DTC packing: SPN (19 bits) | FMI (5 bits) | occurrence (7) | CM (1)."""
    if not (0 <= spn < (1 << 19) and 0 <= fmi < 32 and 0 <= occurrence < 128):
        raise ValueError("SPN/FMI/occurrence out of range")
    return bytes([spn & 0xFF, (spn >> 8) & 0xFF,
                  ((spn >> 16) & 0x07) | ((fmi & 0x1F) << 3),
                  (occurrence & 0x7F) | ((cm & 1) << 7)])

def unpack_dtc(b: bytes) -> dict:
    if len(b) < 4: raise ValueError("DTC needs 4 bytes")
    return {"spn": b[0] | (b[1] << 8) | ((b[2] & 0x07) << 16),
            "fmi": (b[2] >> 3) & 0x1F, "occurrence": b[3] & 0x7F, "cm": (b[3] >> 7) & 1}

def dm1_payload(dtcs):
    data = bytearray([0x20 if dtcs else 0x00])
    for (spn, fmi, occ) in dtcs:
        data += pack_dtc(spn, fmi, occ)
    return bytes(data)

def build_dm1(sa, dtcs, priority=6):
    """DM1 single frame: lamp byte + at most 1 DTC (+0xFF padding to 8 B)."""
    if len(dtcs) > 1:
        raise ValueError("DM1 with >1 DTC needs BAM transport: use build_dm1_frames")
    data = bytearray(dm1_payload(dtcs))
    data += b"\xff" * (8 - len(data))
    return _frame(priority, PGN_DM1, sa, bytes(data[:8]))

def build_dm1_frames(sa, dtcs, priority=6):
    """DM1 as frame list: single frame for <=1 DTC, BAM transport above that (as on real buses)."""
    payload = dm1_payload(dtcs)
    if len(payload) <= 8:
        return [build_dm1(sa, dtcs, priority=priority)]
    return fragment_bam(sa, PGN_DM1, payload, priority=priority)

def parse_dm1(data: bytes) -> dict:
    if len(data) < 1: raise ValueError("DM1 needs >=1 byte")
    dtcs = []
    for i in range(1, len(data) - 3, 4):
        chunk = data[i:i + 4]
        if chunk == b"\xff\xff\xff\xff":
            continue
        dtcs.append(unpack_dtc(chunk))
    return {"lamp_byte": data[0], "dtcs": dtcs}

# --- Address claim / request -------------------------------------------------
def build_address_claim(sa, name: int, priority=6):
    """PGN 60928 (PDU1 to global 255): 8-byte NAME (ISO 11783/J1939 identity)."""
    data = int(name & ((1 << 64) - 1)).to_bytes(8, "little")
    return _frame(priority, PGN_ADDRESS_CLAIM, sa, data, dest=0xFF)

def parse_address_claim(data: bytes) -> dict:
    if len(data) < 8: raise ValueError("NAME needs 8 bytes")
    return {"name": int.from_bytes(data[:8], "little")}

def build_request(sa, dest, requested_pgn, priority=6):
    data = [(requested_pgn >> (8 * i)) & 0xFF for i in range(3)] + [0xFF] * 5
    return _frame(priority, PGN_REQUEST, sa, data, dest=dest)

def parse_request(data: bytes) -> dict:
    if len(data) < 3: raise ValueError("request needs >=3 bytes")
    return {"requested_pgn": data[0] | (data[1] << 8) | (data[2] << 16)}

# --- BAM transport protocol (multi-packet) -----------------------------------
TP_BAM_CONTROL = 32

def fragment_bam(sa, pgn, payload: bytes, priority=7, dest_bam_session=0xFF):
    """Split >8-byte payload into TP.CM (BAM announce) + TP.DT frames. 7 data bytes/DT frame."""
    if len(payload) <= 8:
        raise ValueError("use a single frame for <=8 bytes")
    total = len(payload)
    n_packets = (total + 6) // 7
    cm = [TP_BAM_CONTROL, total & 0xFF, (total >> 8) & 0xFF, n_packets, 0xFF,
          pgn & 0xFF, (pgn >> 8) & 0xFF, (pgn >> 16) & 0xFF]
    frames = [_frame(priority, PGN_TP_CM, sa, cm, dest=0xFF)]
    for i in range(n_packets):
        chunk = payload[i * 7:(i + 1) * 7]
        chunk = chunk + b"\xff" * (7 - len(chunk))
        frames.append(_frame(priority, PGN_TP_DT, sa, bytes([i + 1]) + chunk, dest=0xFF))
    return frames

class TpReassembler:
    """BAM reassembly: feed TP.CM/TP.DT frames, get (pgn, payload) when complete."""
    def __init__(self):
        self.session = None  # (pgn, total, n_packets, buf bytearray, expected_seq)
    def feed(self, frame: CanFrame):
        jid = parse_id(frame.arb_id)
        if jid.pgn == PGN_TP_CM and frame.data and frame.data[0] == TP_BAM_CONTROL:
            total = frame.data[1] | (frame.data[2] << 8)
            pgn = frame.data[5] | (frame.data[6] << 8) | (frame.data[7] << 16)
            self.session = {"pgn": pgn, "total": total, "n": frame.data[3],
                            "buf": bytearray(), "expected": 1, "sa": jid.source}
            return None
        # TP.DT and Request share PF=0xEA (PGN 60159 assumes PS=255); an active BAM
        # session + matching sequence number disambiguates DT frames from Requests.
        if jid.pgn in (PGN_TP_DT, PGN_REQUEST) and self.session is not None:
            s = self.session
            if jid.source != s["sa"] or frame.data[0] != s["expected"]:
                return None  # out-of-order/foreign frame: ignore (sim simplification, no RTS/CTS)
            s["buf"] += frame.data[1:8]
            s["expected"] += 1
            if len(s["buf"]) >= s["total"]:
                payload = bytes(s["buf"][:s["total"]])
                self.session = None
                return (s["pgn"], payload)
        return None

# --- Simulated engine ECU ------------------------------------------------------
class J1939EngineECU:
    """Simulated engine ECU at a source address. Produces cyclic frames from a state
    dict and answers Request (PGN 59904) / address-claim traffic like a real ECU.
    State keys: rpm, torque_pct, demand_pct, pedal_pct, oil_pressure_kpa,
    coolant_temp_c, fuel_level_pct, engine_hours, dtcs=[(spn,fmi,occ),...]."""
    NAME = 0x00090000_00000000  # placeholder ISO NAME pattern (identity bits zeroed) - sim only

    def __init__(self, sa=0x00, name=None):
        self.sa = sa
        self.name = self.NAME if name is None else name
        self.state = {}
        self.reassembler = TpReassembler()

    def set_state(self, **kw):
        self.state.update(kw)
        return self.state

    def cyclic_frames(self):
        s = self.state
        frames = [build_eec1(self.sa, s.get("rpm"), s.get("torque_pct", 0.0), s.get("demand_pct", 0.0))]
        if "pedal_pct" in s:
            frames.append(build_eec2(self.sa, s["pedal_pct"]))
        if "oil_pressure_kpa" in s or "coolant_temp_c" in s:
            frames.append(build_efl_p1(self.sa, s.get("oil_pressure_kpa"), s.get("coolant_temp_c"), s.get("fuel_level_pct")))
        if "engine_hours" in s:
            frames.append(build_total_hours(self.sa, s["engine_hours"]))
        frames.extend(build_dm1_frames(self.sa, s.get("dtcs", [])))
        return frames

    def handle(self, frame: CanFrame):
        """Respond to address-claim arbitration / PGN requests. Returns TX frames."""
        jid = parse_id(frame.arb_id)
        if jid.pgn == PGN_REQUEST and jid.dest in (self.sa, 0xFF):
            req = parse_request(frame.data)["requested_pgn"]
            # ACK first (control byte 0 = positive ack in sim profile), then data if single-frame
            ack = _frame(6, PGN_ACK, self.sa,
                         [0, req & 0xFF, (req >> 8) & 0xFF, (req >> 16) & 0xFF, 0xFF, 0xFF, 0xFF, 0xFF], dest=jid.source)
            tx = [ack]
            by_pgn = {parse_id(f.arb_id).pgn: f for f in self.cyclic_frames()}
            if req in by_pgn:
                tx.append(by_pgn[req])
            return tx
        return []

    def startup_frames(self):
        return [build_address_claim(self.sa, self.name)]

# --- Monitor ---------------------------------------------------------------------
class J1939Monitor:
    """Decodes a J1939 bus stream into engine state + DTCs (advisory monitoring)."""
    def __init__(self):
        self.state = {"dtcs": []}
        self.reassembler = TpReassembler()
        self.last_source = None

    def feed(self, frame: CanFrame):
        jid = parse_id(frame.arb_id)
        self.last_source = jid.source
        out = self.reassembler.feed(frame)
        if out is not None:
            pgn, payload = out
            self.state["transport_payloads"] = getattr(self, "transport_payloads", [])
            self.state.setdefault("transport_payloads", [])
            self.state["transport_payloads"].append({"pgn": pgn, "data": payload.hex()})
            if pgn == PGN_DM1:
                self.state.update(parse_dm1(payload))
            return self.state
        if jid.pgn == PGN_EEC1:
            self.state.update(parse_eec1(frame.data))
        elif jid.pgn == PGN_EEC2:
            self.state.update(parse_eec2(frame.data))
        elif jid.pgn == PGN_EFL_P1:
            self.state.update(parse_efl_p1(frame.data))
        elif jid.pgn == PGN_TOTAL_HOURS:
            self.state.update(parse_total_hours(frame.data))
        elif jid.pgn == PGN_DM1:
            self.state.update(parse_dm1(frame.data))
        elif jid.pgn == PGN_ADDRESS_CLAIM:
            self.state.update(parse_address_claim(frame.data))
        return self.state

    def feed_all(self, frames):
        for f in frames:
            self.feed(f)
        return self.state
