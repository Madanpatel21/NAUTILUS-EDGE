"""NMEA 2000 (IEC 61162-3) simulator on CAN 29-bit IDs + NMEA 0183 sentence helpers.

Shares the J1939 29-bit ID/PGN structure (see j1939.py). Payloads bigger than
8 bytes use the NMEA 2000 *fast-packet* protocol. Byte layouts/scales below are
the commonly published PGN definitions, implemented as a simulator profile —
verify against the official NMEA 2000 PGN list / device manuals before interop
with real equipment. Advisory monitoring only (no control PGNs are generated).
"""
from __future__ import annotations
from .buses import CanFrame
from .j1939 import make_id, parse_id

PGN_SYSTEM_TIME = 126992        # System Time
PGN_COG_SOG_RAPID = 129026      # COG/SOG Rapid Update
PGN_GNSS_POSITION = 129029      # GNSS Position Data
PGN_ENGINE_RAPID = 127488       # Engine Parameters, Rapid Update
PGN_ENGINE_STATIC = 127489      # Engine Parameters, Static

def _frame(priority, pgn, sa, data):
    return CanFrame(arb_id=make_id(priority, pgn, sa), data=bytes(data), extended=True)

def _u16le(v): return [v & 0xFF, (v >> 8) & 0xFF]
def _u32le(v): return [(v >> (8 * i)) & 0xFF for i in range(4)]
def _clamp(v, mx): return max(0, min(mx, int(round(v))))

# --- Fast-packet protocol ---------------------------------------------------
# Frame 0: byte0 = (seq<<5)|(num_frames-1), bytes1-2 = total length LE, bytes3-7 data (5 B).
# Frames 1..n: byte0 = (seq<<5)|index, bytes1-7 data (7 B). Max 223 bytes payload.
FAST_MAX = 223

def fastpacket_fragment(sa, pgn, payload: bytes, priority=3, seq=0):
    if len(payload) <= 8:
        return [_frame(priority, pgn, sa, payload)]
    if len(payload) > FAST_MAX:
        raise ValueError("fast-packet payload >223 bytes")
    n_frames = 1 + (len(payload) - 5 + 6) // 7
    frames = []
    first = bytes([(seq << 5) | 0]) + bytes(_u32le(len(payload))[:2]) + payload[:5]  # index 0; total length in bytes 1-2
    frames.append(_frame(priority, pgn, sa, first))
    idx, off = 1, 5
    while off < len(payload):
        chunk = payload[off:off + 7]
        chunk = chunk + b"\xff" * (7 - len(chunk))
        frames.append(_frame(priority, pgn, sa, bytes([(seq << 5) | (idx & 0x1F)]) + chunk))
        idx += 1; off += 7
    return frames

class FastPacketReassembler:
    def __init__(self):
        self.sessions = {}  # (sa,pgn) -> {total, buf, expected}
    def feed(self, frame: CanFrame):
        jid = parse_id(frame.arb_id)
        key = (jid.source, jid.pgn)
        if not frame.data:
            return None
        idx = frame.data[0] & 0x1F
        if idx == 0:
            total = frame.data[1] | (frame.data[2] << 8)
            self.sessions[key] = {"total": total, "buf": bytearray(frame.data[3:8]), "expected": 1}
            if total <= 5:
                s = self.sessions.pop(key)
                return (jid.pgn, bytes(s["buf"][:total]))
            return None
        s = self.sessions.get(key)
        if s is None or idx != s["expected"]:
            return None
        s["buf"] += frame.data[1:8]
        s["expected"] += 1
        if len(s["buf"]) >= s["total"]:
            payload = bytes(s["buf"][:s["total"]])
            del self.sessions[key]
            return (jid.pgn, payload)
        return None

# --- Engine PGNs --------------------------------------------------------------
def build_engine_rapid(sa, instance, rpm, boost_pressure_pa=None, priority=2):
    """127488: B1 instance, B2-3 speed (0.25 rpm/bit), B4-5 boost pressure (100 Pa/bit), B6-8 reserved."""
    speed = 0xFFFF if rpm is None else _clamp(rpm / 0.25, 0xFFFE)
    boost = 0xFFFF if boost_pressure_pa is None else _clamp(boost_pressure_pa / 100.0, 0xFFFE)
    return _frame(priority, PGN_ENGINE_RAPID, sa,
                  [instance & 0xFF] + _u16le(speed) + _u16le(boost) + [0xFF, 0xFF, 0xFF])

def parse_engine_rapid(data: bytes) -> dict:
    if len(data) < 5: raise ValueError("engine rapid needs >=5 bytes")
    sp = data[1] | (data[2] << 8); bp = data[3] | (data[4] << 8)
    return {"instance": data[0],
            "rpm": None if sp == 0xFFFF else sp * 0.25,
            "boost_pressure_pa": None if bp == 0xFFFF else bp * 100.0}

def engine_static_payload(instance, oil_pressure_pa, oil_temp_c, coolant_temp_c,
                          alternator_v, alternator_a, engine_hours):
    """127489 payload (15 B): instance, oil pressure (100 Pa/bit), oil temp (0.01 K/bit),
    coolant temp (0.01 K/bit), alternator V (0.01/bit), alternator A (0.1/bit), hours (1 s/bit)."""
    def k2(v): return 0xFFFF if v is None else _clamp((v + 273.15) / 0.01, 0xFFFE)
    def p2(v, scale): return 0xFFFF if v is None else _clamp(v / scale, 0xFFFE)
    out = [instance & 0xFF]
    out += _u16le(p2(oil_pressure_pa, 100.0)); out += _u16le(k2(oil_temp_c)); out += _u16le(k2(coolant_temp_c))
    out += _u16le(p2(alternator_v, 0.01)); out += _u16le(p2(alternator_a, 0.1))
    out += _u32le(0xFFFFFFFF if engine_hours is None else _clamp(engine_hours * 3600.0, 0xFFFFFFFE))
    return bytes(out)

def parse_engine_static(data: bytes) -> dict:
    if len(data) < 15: raise ValueError("engine static needs >=15 bytes")
    def u16(i): return data[i] | (data[i + 1] << 8)
    def kelvin(raw): return None if raw == 0xFFFF else round(raw * 0.01 - 273.15, 2)
    hrs = int.from_bytes(data[11:15], "little")
    op, ov = u16(1), u16(7); oa = u16(9)
    return {"instance": data[0],
            "oil_pressure_pa": None if op == 0xFFFF else op * 100.0,
            "oil_temp_c": kelvin(u16(3)), "coolant_temp_c": kelvin(u16(5)),
            "alternator_v": None if ov == 0xFFFF else ov * 0.01,
            "alternator_a": None if oa == 0xFFFF else round(oa * 0.1, 1),
            "engine_hours": None if hrs == 0xFFFFFFFF else round(hrs / 3600.0, 3)}

def build_engine_static_frames(sa, instance, oil_pressure_pa, oil_temp_c, coolant_temp_c,
                               alternator_v, alternator_a, engine_hours, priority=3, seq=0):
    payload = engine_static_payload(instance, oil_pressure_pa, oil_temp_c, coolant_temp_c,
                                    alternator_v, alternator_a, engine_hours)
    return fastpacket_fragment(sa, PGN_ENGINE_STATIC, payload, priority=priority, seq=seq)

# --- Navigation / time PGNs -----------------------------------------------------
def build_system_time(sa, days_since_1970, seconds_since_midnight, priority=3):
    """126992 (sim profile): B1-2 days LE, B3-6 seconds LE, B7-8 reserved/auth."""
    data = _u16le(days_since_1970 & 0xFFFF) + _u32le(seconds_since_midnight & 0xFFFFFFFF) + [0xFF, 0xFF]
    return _frame(priority, PGN_SYSTEM_TIME, sa, data)

def parse_system_time(data: bytes) -> dict:
    if len(data) < 6: raise ValueError("system time needs >=6 bytes")
    return {"days_since_1970": data[0] | (data[1] << 8),
            "seconds_since_midnight": int.from_bytes(data[2:6], "little")}

def build_cog_sog(sa, sid, cog_rad, sog_mps, priority=2):
    """129026: B1 SID, B2-3 COG (1e-4 rad/bit), B4-5 SOG (0.01 m/s/bit)."""
    cog = 0xFFFF if cog_rad is None else _clamp(cog_rad / 1e-4, 0xFFFE)
    sog = 0xFFFF if sog_mps is None else _clamp(sog_mps / 0.01, 0xFFFE)
    return _frame(priority, PGN_COG_SOG_RAPID, sa, [sid & 0xFF] + _u16le(cog) + _u16le(sog) + [0xFF, 0xFF, 0xFF])

def parse_cog_sog(data: bytes) -> dict:
    if len(data) < 5: raise ValueError("COG/SOG needs >=5 bytes")
    cog = data[1] | (data[2] << 8); sog = data[3] | (data[4] << 8)
    return {"sid": data[0], "cog_rad": None if cog == 0xFFFF else cog * 1e-4,
            "sog_mps": None if sog == 0xFFFF else sog * 0.01}

def gnss_payload(days_since_1970, ms_since_midnight, lat_deg, lon_deg, altitude_m,
                 num_satellites, hdop=1.0, pdop=1.5, gdop=2.0, gnss_type=2, method=2, integrity=0):
    """129029 payload (28 B, sim profile): days u16, ms u32, lat i32 (1e-7 deg), lon i32,
    altitude i32 (0.01 m), type/method/integrity/nsats u8, HDOP/PDOP/GDOP u16 (0.01)."""
    out = _u16le(days_since_1970 & 0xFFFF) + _u32le(ms_since_midnight & 0xFFFFFFFF)
    out += _u32le(int(round(lat_deg * 1e7)) & 0xFFFFFFFF) + _u32le(int(round(lon_deg * 1e7)) & 0xFFFFFFFF)
    out += _u32le(int(round(altitude_m * 100)) & 0xFFFFFFFF)
    out += [gnss_type & 0xFF, method & 0xFF, integrity & 0xFF, num_satellites & 0xFF]
    out += _u16le(_clamp(hdop / 0.01, 0xFFFF)) + _u16le(_clamp(pdop / 0.01, 0xFFFF)) + _u16le(_clamp(gdop / 0.01, 0xFFFF))
    return bytes(out)

def parse_gnss(data: bytes) -> dict:
    if len(data) < 28: raise ValueError("GNSS payload needs >=28 bytes")
    def i32(i): return int.from_bytes(data[i:i + 4], "little", signed=True)
    def u16(i): return data[i] | (data[i + 1] << 8)
    return {"days_since_1970": u16(0), "ms_since_midnight": int.from_bytes(data[2:6], "little"),
            "lat_deg": i32(6) * 1e-7, "lon_deg": i32(10) * 1e-7, "altitude_m": i32(14) * 0.01,
            "gnss_type": data[18], "method": data[19], "integrity": data[20], "num_satellites": data[21],
            "hdop": u16(22) * 0.01, "pdop": u16(24) * 0.01, "gdop": u16(26) * 0.01}

def build_gnss_frames(sa, priority=3, seq=0, **kw):
    return fastpacket_fragment(sa, PGN_GNSS_POSITION, gnss_payload(**kw), priority=priority, seq=seq)

# --- Node + monitor ---------------------------------------------------------------
class Nmea2000Node:
    """Simulated NMEA 2000 talker (engine + GNSS). State via set_state()."""
    def __init__(self, sa=0x02):
        self.sa = sa; self.state = {}; self._seq = 0
    def set_state(self, **kw):
        self.state.update(kw); return self.state
    def cyclic_frames(self):
        s = self.state; frames = []
        if "rpm" in s:
            frames.append(build_engine_rapid(self.sa, s.get("instance", 0), s["rpm"], s.get("boost_pressure_pa")))
        if "oil_pressure_pa" in s:
            frames += build_engine_static_frames(
                self.sa, s.get("instance", 0), s["oil_pressure_pa"], s.get("oil_temp_c"),
                s.get("coolant_temp_c"), s.get("alternator_v"), s.get("alternator_a"),
                s.get("engine_hours"), seq=self._seq & 0x7)
        if "cog_rad" in s or "sog_mps" in s:
            frames.append(build_cog_sog(self.sa, s.get("sid", 0), s.get("cog_rad"), s.get("sog_mps")))
        if "gnss" in s:
            frames += build_gnss_frames(self.sa, seq=self._seq & 0x7, **s["gnss"])
        if "days_since_1970" in s:
            frames.append(build_system_time(self.sa, s["days_since_1970"], s.get("seconds_since_midnight", 0)))
        self._seq += 1
        return frames

class Nmea2000Monitor:
    """Decodes NMEA 2000 frames (incl. fast-packet) into advisory state dicts."""
    def __init__(self):
        self.state = {}; self.reassembler = FastPacketReassembler()
    def _apply(self, pgn, data):
        if pgn == PGN_ENGINE_RAPID: self.state.update(parse_engine_rapid(data))
        elif pgn == PGN_ENGINE_STATIC: self.state.update(parse_engine_static(data))
        elif pgn == PGN_SYSTEM_TIME: self.state.update(parse_system_time(data))
        elif pgn == PGN_COG_SOG_RAPID: self.state.update(parse_cog_sog(data))
        elif pgn == PGN_GNSS_POSITION: self.state["gnss"] = parse_gnss(data)
        return self.state
    def feed(self, frame: CanFrame):
        jid = parse_id(frame.arb_id)
        # Fast-packet PGNs (>8 B payloads) go through the reassembler first.
        if jid.pgn in (PGN_ENGINE_STATIC, PGN_GNSS_POSITION):
            out = self.reassembler.feed(frame)
            if out is not None:
                pgn, payload = out
                return self._apply(pgn, payload)
            return self.state
        # Single-frame PGNs are applied directly (never fast-packet fragmented).
        if jid.pgn in (PGN_ENGINE_RAPID, PGN_SYSTEM_TIME, PGN_COG_SOG_RAPID):
            return self._apply(jid.pgn, frame.data)
        return self.state
    def feed_all(self, frames):
        for f in frames: self.feed(f)
        return self.state

# --- NMEA 0183 sentences (serial) --------------------------------------------------
def nmea0183_checksum(body: str) -> str:
    cs = 0
    for ch in body: cs ^= ord(ch)
    return f"{cs:02X}"

def make_sentence(talker: str, msg_type: str, fields: list) -> str:
    body = ",".join([f"{talker}{msg_type}"] + [str(f) for f in fields])
    return f"${body}*{nmea0183_checksum(body)}"

def parse_sentence(sentence: str) -> dict:
    s = sentence.strip()
    if not (s.startswith("$") and "*" in s):
        raise ValueError("not an NMEA 0183 sentence")
    body, cs = s[1:].split("*", 1)
    if nmea0183_checksum(body) != cs[:2].upper():
        raise ValueError("checksum mismatch")
    parts = body.split(",")
    return {"talker": parts[0][:2], "type": parts[0][2:], "fields": parts[1:]}

def _coord(dec_deg: float, is_lat: bool):
    hemi = ("N" if dec_deg >= 0 else "S") if is_lat else ("E" if dec_deg >= 0 else "W")
    a = abs(dec_deg); deg = int(a); minutes = (a - deg) * 60
    fmt = f"{minutes:07.4f}"  # mm.mmmm zero-padded to 7 chars (2 min digits + dot + 4)
    return f"{deg:02d}{fmt}" if is_lat else f"{deg:03d}{fmt}", hemi

def _parse_coord(raw: str, hemi: str, is_lat: bool):
    if not raw: return None
    deg_digits = 2 if is_lat else 3
    deg = float(raw[:deg_digits]); minutes = float(raw[deg_digits:])
    val = deg + minutes / 60.0
    return -val if hemi in ("S", "W") else val

def build_gga(sa_talker="GP", utc="123519", lat_deg=0.0, lon_deg=0.0, fix=1, num_sats=8,
              hdop=0.9, altitude_m=0.0):
    lat, ns = _coord(lat_deg, True); lon, ew = _coord(lon_deg, False)
    return make_sentence(sa_talker, "GGA", [utc, lat, ns, lon, ew, fix, num_sats, f"{hdop:.1f}",
                                            f"{altitude_m:.1f}", "M", "0.0", "M", "", ""])

def parse_gga(sentence: str) -> dict:
    p = parse_sentence(sentence)
    if p["type"] != "GGA": raise ValueError("not a GGA sentence")
    f = p["fields"]
    return {"utc": f[0], "lat_deg": _parse_coord(f[1], f[2], True), "lon_deg": _parse_coord(f[3], f[4], False),
            "fix": int(f[5]) if f[5] else None, "num_satellites": int(f[6]) if f[6] else None,
            "hdop": float(f[7]) if len(f) > 7 and f[7] else None,
            "altitude_m": float(f[8]) if len(f) > 8 and f[8] else None}

def build_rmc(sa_talker="GP", utc="123519", status="A", lat_deg=0.0, lon_deg=0.0,
              speed_kn=0.0, course_deg=0.0, date="230394"):
    lat, ns = _coord(lat_deg, True); lon, ew = _coord(lon_deg, False)
    return make_sentence(sa_talker, "RMC", [utc, status, lat, ns, lon, ew, f"{speed_kn:.1f}",
                                            f"{course_deg:.1f}", date, "", ""])

def parse_rmc(sentence: str) -> dict:
    p = parse_sentence(sentence)
    if p["type"] != "RMC": raise ValueError("not an RMC sentence")
    f = p["fields"]
    return {"utc": f[0], "status": f[1], "lat_deg": _parse_coord(f[2], f[3], True),
            "lon_deg": _parse_coord(f[4], f[5], False),
            "speed_kn": float(f[6]) if f[6] else None, "course_deg": float(f[7]) if f[7] else None,
            "date": f[8] if len(f) > 8 else None}
