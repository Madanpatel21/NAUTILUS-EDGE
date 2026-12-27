"""MQTT Sparkplug B (spBv1.0) edge-node + host-application simulator.

Transport: the existing in-process MqttBrokerSim (swap for mqtt_client adapter
against a real broker unchanged — publish/subscribe interfaces match).

Wire format: a dependency-free implementation of the Sparkplug B protobuf
schema subset (Payload/Metric with scalar values: Int32/Int64/UInt32/UInt64/
Float/Double/Boolean/String/DateTime/Bytes). Datasets, property sets and
metadata are NOT implemented (documented subset). Before interop with a
third-party Sparkplug host, validate against the Eclipse Tahu reference stack.

Semantics implemented: NBIRTH/DBIRTH certificates with alias registry,
NDATA/DDATA with per-node sequence numbers (seq resets at birth), bdSeq
rollover on reconnect, NDEATH/DDEATH on disconnect, host-side metric store
with alias->name resolution from birth certificates.
"""
from __future__ import annotations
import struct
from dataclasses import dataclass, field

# Sparkplug B DataType enum (subset)
DT_UNKNOWN, DT_INT8, DT_INT16, DT_INT32, DT_INT64 = 0, 1, 2, 3, 4
DT_UINT8, DT_UINT16, DT_UINT32, DT_UINT64 = 5, 6, 7, 8
DT_FLOAT, DT_DOUBLE, DT_BOOLEAN, DT_STRING, DT_DATETIME, DT_BYTES = 9, 10, 11, 12, 13, 14

_DT_BY_PY = [(bool, DT_BOOLEAN), (int, DT_INT64), (float, DT_DOUBLE), (str, DT_STRING), (bytes, DT_BYTES)]
def datatype_of(value) -> int:
    for t, dt in _DT_BY_PY:
        if isinstance(value, t): return dt
    raise TypeError(f"unsupported Sparkplug datatype for {type(value)}")

# --- minimal protobuf wire codec -------------------------------------------
def _varint(v: int) -> bytes:
    v &= (1 << 64) - 1
    out = bytearray()
    while True:
        b = v & 0x7F; v >>= 7
        if v: out.append(b | 0x80)
        else: out.append(b); return bytes(out)
def _tag(field_no, wt): return _varint((field_no << 3) | wt)
def _len_field(field_no, payload: bytes): return _tag(field_no, 2) + _varint(len(payload)) + payload
def _var_field(field_no, v): return _tag(field_no, 0) + _varint(v)

def _read_varint(data, pos):
    result, shift = 0, 0
    while True:
        b = data[pos]; pos += 1
        result |= (b & 0x7F) << shift; shift += 7
        if not (b & 0x80): return result, pos

def _iter_fields(data: bytes):
    """Yield (field_no, wire_type, value): int for varint, bytes for LEN/fixed."""
    pos = 0
    while pos < len(data):
        tag, pos = _read_varint(data, pos)
        no, wt = tag >> 3, tag & 7
        if wt == 0:
            v, pos = _read_varint(data, pos); yield no, wt, v
        elif wt == 2:
            ln, pos = _read_varint(data, pos)
            yield no, wt, data[pos:pos + ln]; pos += ln
        elif wt == 5:
            yield no, wt, data[pos:pos + 4]; pos += 4
        elif wt == 1:
            yield no, wt, data[pos:pos + 8]; pos += 8
        else:
            raise ValueError(f"bad wire type {wt}")

@dataclass
class Metric:
    name: str | None = None
    alias: int | None = None
    timestamp: int = 0
    datatype: int = DT_UNKNOWN
    value: object = None

def encode_metric(m: Metric) -> bytes:
    out = bytearray()
    if m.name: out += _len_field(1, m.name.encode())
    if m.alias is not None: out += _var_field(2, m.alias)
    if m.timestamp: out += _var_field(3, m.timestamp)
    if m.datatype: out += _var_field(4, m.datatype)
    v, dt = m.value, m.datatype
    if v is not None:
        if dt in (DT_INT32, DT_UINT32, DT_INT8, DT_INT16, DT_UINT8, DT_UINT16):
            out += _var_field(5, v & 0xFFFFFFFF)
        elif dt in (DT_INT64, DT_UINT64, DT_DATETIME):
            out += _var_field(6, v)
        elif dt == DT_FLOAT:
            out += _tag(7, 5) + struct.pack("<f", float(v))
        elif dt == DT_DOUBLE:
            out += _tag(8, 1) + struct.pack("<d", float(v))
        elif dt == DT_BOOLEAN:
            out += _var_field(9, 1 if v else 0)
        elif dt == DT_STRING:
            out += _len_field(10, str(v).encode())
        elif dt == DT_BYTES:
            out += _len_field(12, bytes(v))
    return bytes(out)

def decode_metric(data: bytes) -> Metric:
    m = Metric()
    for no, wt, v in _iter_fields(data):
        if no == 1: m.name = v.decode()
        elif no == 2: m.alias = v
        elif no == 3: m.timestamp = v
        elif no == 4: m.datatype = v
        elif no == 5: m.value = v
        elif no == 6: m.value = v
        elif no == 7: m.value = struct.unpack("<f", v)[0]
        elif no == 8: m.value = struct.unpack("<d", v)[0]
        elif no == 9: m.value = bool(v)
        elif no == 10: m.value = v.decode()
        elif no == 11: m.value = v
        elif no == 12: m.value = bytes(v)
    if m.datatype == DT_INT32 and isinstance(m.value, int) and m.value >= (1 << 31):
        m.value -= (1 << 32)
    if m.datatype == DT_INT64 and isinstance(m.value, int) and m.value >= (1 << 63):
        m.value -= (1 << 64)
    return m

def encode_payload(metrics, seq=0, timestamp=0, uuid=None) -> bytes:
    out = bytearray()
    if timestamp: out += _var_field(1, timestamp)
    for m in metrics: out += _len_field(2, encode_metric(m))
    out += _var_field(3, seq)
    if uuid: out += _len_field(4, str(uuid).encode())
    return bytes(out)

def decode_payload(data: bytes) -> dict:
    out = {"timestamp": 0, "metrics": [], "seq": 0, "uuid": None}
    for no, wt, v in _iter_fields(data):
        if no == 1: out["timestamp"] = v
        elif no == 2: out["metrics"].append(decode_metric(v))
        elif no == 3: out["seq"] = v
        elif no == 4: out["uuid"] = v.decode()
    return out

def make_metric(name, value, alias=None, timestamp=0, datatype=None) -> Metric:
    return Metric(name=name, alias=alias, timestamp=timestamp,
                  datatype=datatype_of(value) if datatype is None else datatype, value=value)

# --- Sparkplug edge node ------------------------------------------------------
def topic(group, mtype, edge, device=None):
    t = f"spBv1.0/{group}/{mtype}/{edge}"
    return f"{t}/{device}" if device else t

class SparkplugEdgeNode:
    """Edge node gateway: registers device metric specs, publishes births/data/deaths.
    `clock_ms` injectable for deterministic tests."""
    def __init__(self, broker, group_id, edge_node_id, clock_ms=lambda: 0):
        self.broker = broker; self.group = group_id; self.edge = edge_node_id
        self.clock_ms = clock_ms
        self.seq = 0; self.bd_seq = 0
        self.devices = {}  # device_id -> {name: (alias, datatype)}
        self.connected = False

    def _next_seq(self):
        s = self.seq; self.seq = (self.seq + 1) % 256; return s

    def register_device(self, device_id, specs):
        """specs: list of (name, datatype) or (name, datatype, alias). Aliases auto-assigned from 1."""
        reg = {}
        for i, spec in enumerate(specs):
            name, dt = spec[0], spec[1]
            alias = spec[2] if len(spec) > 2 else i + 1
            reg[name] = (alias, dt)
        self.devices[device_id] = reg
        return reg

    def _metrics_from_values(self, device_id, values: dict, with_names: bool):
        reg = self.devices.get(device_id, {})
        out = []
        for name, value in values.items():
            alias, dt = reg.get(name, (None, datatype_of(value)))
            out.append(Metric(name=name if with_names else None, alias=alias,
                              timestamp=int(self.clock_ms()), datatype=dt, value=value))
        return out

    def connect(self):
        self.seq = 0
        bd = make_metric("bdSeq", self.bd_seq, alias=0, timestamp=int(self.clock_ms()), datatype=DT_INT64)
        self.broker.publish(topic(self.group, "NBIRTH", self.edge),
                            encode_payload([bd], seq=self._next_seq(), timestamp=int(self.clock_ms())), retain=False)
        for dev in self.devices:
            self._publish_birth(dev)
        self.connected = True

    def _publish_birth(self, device_id):
        metrics = []
        for name, (alias, dt) in self.devices[device_id].items():
            metrics.append(Metric(name=name, alias=alias, timestamp=int(self.clock_ms()), datatype=dt, value=None))
        self.broker.publish(topic(self.group, "DBIRTH", self.edge, device_id),
                            encode_payload(metrics, seq=self._next_seq(), timestamp=int(self.clock_ms())))

    def publish_data(self, values: dict, device_id=None):
        metrics = self._metrics_from_values(device_id, values, with_names=False)
        mtype = "DDATA" if device_id else "NDATA"
        self.broker.publish(topic(self.group, mtype, self.edge, device_id),
                            encode_payload(metrics, seq=self._next_seq(), timestamp=int(self.clock_ms())))

    def disconnect(self):
        for dev in self.devices:
            self.broker.publish(topic(self.group, "DDEATH", self.edge, dev),
                                encode_payload([], seq=self._next_seq(), timestamp=int(self.clock_ms())))
        bd = make_metric("bdSeq", self.bd_seq, alias=0, timestamp=int(self.clock_ms()), datatype=DT_INT64)
        self.broker.publish(topic(self.group, "NDEATH", self.edge),
                            encode_payload([bd], seq=self._next_seq(), timestamp=int(self.clock_ms())))
        self.bd_seq = (self.bd_seq + 1) % 256
        self.connected = False

# --- Sparkplug host application ---------------------------------------------------
class SparkplugHost:
    """Subscribes to spBv1.0/# and maintains the current metric store (Unified Namespace view)."""
    def __init__(self, broker):
        self.nodes = {}   # edge -> {online, bdSeq, metrics{name:val}, aliases{alias:name}, devices{dev:{online,metrics,aliases}}}
        self.broker = broker
        broker.subscribe("spBv1.0/#", self._on_message)

    def _node(self, edge):
        return self.nodes.setdefault(edge, {"online": False, "bdSeq": None, "metrics": {}, "aliases": {}, "devices": {}})
    def _device(self, edge_node, dev):
        return edge_node["devices"].setdefault(dev, {"online": False, "metrics": {}, "aliases": {}})

    def _apply_metrics(self, store, aliases, metrics):
        for m in metrics:
            name = m.name or aliases.get(m.alias)
            if m.alias is not None and m.name:
                aliases[m.alias] = m.name
            if name is not None and m.value is not None:
                store[name] = m.value

    def _on_message(self, topic_str, payload: bytes):
        parts = topic_str.split("/")
        if len(parts) < 4 or parts[0] != "spBv1.0": return
        _, _group, mtype, edge = parts[:4]
        dev = parts[4] if len(parts) > 4 else None
        node = self._node(edge)
        dec = decode_payload(payload)
        node["seq"] = dec["seq"]
        if mtype == "NBIRTH":
            node["online"] = True
            self._apply_metrics(node["metrics"], node["aliases"], dec["metrics"])
            node["bdSeq"] = node["metrics"].get("bdSeq")
        elif mtype == "NDEATH":
            node["online"] = False
            for d in node["devices"].values(): d["online"] = False
        elif mtype == "NDATA":
            self._apply_metrics(node["metrics"], node["aliases"], dec["metrics"])
        elif mtype == "DBIRTH":
            d = self._device(node, dev); d["online"] = True
            self._apply_metrics(d["metrics"], d["aliases"], dec["metrics"])
        elif mtype == "DDATA":
            d = self._device(node, dev)
            self._apply_metrics(d["metrics"], d["aliases"], dec["metrics"])
        elif mtype == "DDEATH":
            d = self._device(node, dev); d["online"] = False

    def metric(self, edge, name, device=None):
        node = self.nodes.get(edge)
        if node is None: return None
        store = node["devices"][device]["metrics"] if device else node["metrics"]
        return store.get(name)

    def is_online(self, edge, device=None):
        node = self.nodes.get(edge)
        if node is None: return False
        return node["devices"][device]["online"] if device else node["online"]

# --- Twin bridge ---------------------------------------------------------------------
TWIN_METRIC_SPECS = [
    ("rpm", DT_DOUBLE), ("temperature_c", DT_DOUBLE), ("vibration_mm_s", DT_DOUBLE),
    ("pressure_bar", DT_DOUBLE), ("current_a", DT_DOUBLE), ("voltage_v", DT_DOUBLE),
    ("fuel_lph", DT_DOUBLE), ("health", DT_INT64), ("operating_hours", DT_INT64),
    ("alarms", DT_STRING),
]

def twin_state_to_sparkplug_values(state: dict) -> dict:
    return {
        "rpm": float(state["rpm"]), "temperature_c": float(state["temperature_c"]),
        "vibration_mm_s": float(state["vibration_mm_s"]), "pressure_bar": float(state["pressure_bar"]),
        "current_a": float(state["current_a"]), "voltage_v": float(state["voltage_v"]),
        "fuel_lph": float(state["fuel_lph"]), "health": int(round(state["health"])),
        "operating_hours": int(state["operating_hours"]), "alarms": ",".join(state.get("alarms", [])),
    }
