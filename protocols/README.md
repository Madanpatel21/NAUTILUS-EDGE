# Protocol simulators

Hardware-independent simulators for the NAUTILUS EDGE bus layer. Everything here
runs in-host (no CAN hardware, no broker needed) and is **advisory/monitoring
only** — the stack generates cyclic telemetry frames and decodes them; it never
sends control commands (no throttle, speed-demand or actuator outputs).

| Module | Contents |
|---|---|
| `nautilus_proto/buses.py` | CAN arbitration, UART loopback, SPI/I2C emulators, in-process MQTT broker |
| `nautilus_proto/modbus.py` | Modbus RTU (CRC-16) + TCP header, simulated device |
| `nautilus_proto/mqtt_client.py` | Real paho MQTT adapter (offline-tested; live broker test = BLOCKERS B4) |
| `nautilus_proto/j1939.py` | **SAE J1939**: 29-bit ID/PDU1+PDU2 (+data-page), EEC1/EEC2, EFL/P1, total hours, DM1 DTCs (packed SPN/FMI/occurrence, BAM transport above 1 DTC), address claim, PGN request/ACK, BAM TP fragmentation/reassembly, simulated `J1939EngineECU`, `J1939Monitor` |
| `nautilus_proto/nmea2000.py` | **NMEA 2000** (IEC 61162-3): engine rapid (127488) + static (127489, fast-packet), system time (126992), COG/SOG (129026), GNSS (129029, fast-packet); `Nmea2000Node`/`Nmea2000Monitor`; NMEA 0183 sentences (GGA/RMC, XOR checksum) |
| `nautilus_proto/sparkplug.py` | **MQTT Sparkplug B** (spBv1.0): dependency-free protobuf-subset codec, edge node (NBIRTH/DBIRTH/NDATA/DDATA/NDEATH/DDEATH, seq + bdSeq), host application with alias resolution (Unified Namespace store) |
| `gateway/nautilus_gateway/opcua_server.py` | **OPC UA server** (asyncua, optional dependency): twin assets as address-space objects/variables with units; sync client read verified in tests |
| `nautilus_proto/marine_bridge.py` | Maps digital-twin asset state → J1939 ECU / NMEA 2000 node (documented proxies: propeller-law torque/boost), twin alarms → DM1 DTCs, decoded bus state → twin-style monitoring dict |

## Verification caveat (read before real-hardware interop)
The J1939/NMEA 2000 byte layouts and scalings follow the commonly published SPN/PGN
definitions and are internally round-trip tested, but this is a **simulator profile**:
before connecting to a real ECU/NMEA backbone, verify every SPN start-byte/scaling
against SAE J1939-71 / the NMEA 2000 PGN definitions and the engine maker's docs.
Quantization to bus resolution is expected (e.g. J1939 coolant temp = 1 °C steps).

## Tests
`python3 -m pytest protocols/tests/ -q` — includes twin↔bus integration:
normal twin state round-trips through both protocols; injected twin fault
(`TEMP_HIGH`) surfaces as a DM1 DTC (SPN 110, FMI 2) on the J1939 monitor.
