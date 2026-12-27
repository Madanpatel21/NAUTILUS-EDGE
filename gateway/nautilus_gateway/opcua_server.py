"""OPC UA server (asyncua) exposing twin assets as an OPC UA information model.

Address space: Objects -> NautilusEdge -> <asset_id> -> variables
(rpm, temperature_c, vibration_mm_s, pressure_bar, current_a, voltage_v,
fuel_lph, flow_lpm, health, operating_hours, alarms, mode).
Units are attached as AnalogItem-style properties where applicable.
This is the plant/shore-facing interface (IEC 62541); values are advisory
monitoring data only. Requires the optional `asyncua` package — importorskip
in tests; not in core requirements.txt (export-time/out-of-band dependency,
same policy as tensorflow-cpu for the TFLite export).

Simulated: no certificate-based security mode is configured (None security
policy, local-only bind by default) — production deployment must enable
SignAndEncrypt with application certificates (see security/THREAT_MODEL.md).
"""
from __future__ import annotations
try:
    from asyncua.sync import Server
    from asyncua import ua
    _ASYNCUA_OK = True
except Exception as _e:  # pragma: no cover - exercised only when dep missing
    Server = None
    _ASYNCUA_OK = False

NS_URI = "urn:nautilus-edge:gateway"
VARIABLES = [  # (name, datatype, unit or None)
    ("rpm", ua.VariantType.Double, "rpm"),
    ("temperature_c", ua.VariantType.Double, "Cel"),
    ("vibration_mm_s", ua.VariantType.Double, "mm/s"),
    ("pressure_bar", ua.VariantType.Double, "bar"),
    ("current_a", ua.VariantType.Double, "A"),
    ("voltage_v", ua.VariantType.Double, "V"),
    ("fuel_lph", ua.VariantType.Double, "l/h"),
    ("flow_lpm", ua.VariantType.Double, "l/min"),
    ("health", ua.VariantType.Double, "%"),
    ("operating_hours", ua.VariantType.Int64, "h"),
    ("alarms", ua.VariantType.String, None),
    ("mode", ua.VariantType.String, None),
]

class OpcUaGateway:
    def __init__(self, port=48400, host="127.0.0.1"):
        if not _ASYNCUA_OK:
            raise ImportError("asyncua is required for OpcUaGateway (pip install asyncua) — optional dependency")
        self.endpoint = f"opc.tcp://{host}:{port}/nautilus/"
        self.server = Server()
        self.server.set_endpoint(self.endpoint)
        self.server.set_server_name("NAUTILUS EDGE Gateway (simulation)")
        self.idx = self.server.register_namespace(NS_URI)
        self._vars = {}   # (asset_id, var_name) -> node
        self._assets = {} # asset_id -> object node
        self._root = self.server.nodes.objects.add_object(self.idx, "NautilusEdge")
        self._running = False

    def _ensure_asset(self, asset_id):
        if asset_id in self._assets:
            return self._assets[asset_id]
        obj = self._root.add_object(self.idx, asset_id)
        self._assets[asset_id] = obj
        for name, vtype, unit in VARIABLES:
            var = obj.add_variable(self.idx, name, 0 if vtype == ua.VariantType.Int64 else ("" if vtype == ua.VariantType.String else 0.0), vtype)
            var.set_writable(False)
            if unit:
                var.add_property(self.idx, "unit", unit, ua.VariantType.String)
            self._vars[(asset_id, name)] = var
        return obj

    def update_asset(self, state: dict):
        """Push a twin Asset.state()-shaped dict into the address space."""
        aid = state["id"]
        self._ensure_asset(aid)
        values = {
            "rpm": float(state["rpm"]), "temperature_c": float(state["temperature_c"]),
            "vibration_mm_s": float(state["vibration_mm_s"]), "pressure_bar": float(state["pressure_bar"]),
            "current_a": float(state["current_a"]), "voltage_v": float(state["voltage_v"]),
            "fuel_lph": float(state["fuel_lph"]), "flow_lpm": float(state["flow_lpm"]),
            "health": float(state["health"]), "operating_hours": int(state["operating_hours"]),
            "alarms": ",".join(state.get("alarms", [])), "mode": str(state.get("mode", "")),
        }
        for name, value in values.items():
            self._vars[(aid, name)].write_value(value)
        return values

    def variable_nodeid(self, asset_id, name) -> str:
        return self._vars[(asset_id, name)].nodeid.to_string()

    def start(self):
        self.server.start()
        self._running = True
        return self.endpoint

    def stop(self):
        # Always stop: the sync Server owns a loop thread even before start();
        # skipping stop() leaves a non-daemon thread alive at interpreter exit.
        try:
            self.server.stop()
        except Exception:
            pass
        self._running = False

    def __enter__(self):
        self.start(); return self
    def __exit__(self, *exc):
        self.stop()
