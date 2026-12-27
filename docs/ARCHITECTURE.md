# NAUTILUS EDGE — System Architecture
```mermaid
flowchart LR
  VS[Virtual sensors / fault injection] --> HAL[HAL: POSIX · STM32 · ESP32]
  HAL --> FW[Portable firmware core C11]
  FW --> RTOS[RTOS task model]
  RTOS --> GW[Linux gateway service]
  GW --> PROTO[UART·SPI·I2C·CAN FD·Modbus·MQTT sims]
  GW --> DB[(SQLite buffer / PostgreSQL path)]
  GW --> AI[Edge AI: anomaly + health]
  AI --> BE[FastAPI backend]
  BE --> UI[React TS multi-page console]
  TWIN[Digital twin] --> GW
  SEC[Security: RBAC, signed manifests, audit] -.-> FW & GW & BE
```
## Layers
1. **Firmware core** (`firmware/`): deterministic virtual sensors (normal/degrading/fault/disconnected), moving-average + median filtering, commissioning-frozen baseline (200 samples), z-score + absolute-threshold health (temp >95 °C, vibration >7.1 mm/s aligned to ISO 10816-3 zone C), bounded ring diagnostics. No allocation in hot path.
2. **HAL** (`nautilus_hal.h`): function-pointer vtable (`read_sensors`, UART, `now_ms`, watchdog, ADC). POSIX implementation provided; STM32/ESP32 ports documented.
3. **RTOS**: task/priority/queue model in `docs/rtos_task_model.md`; gateway mirrors acquire→process→publish with threads.
4. **Gateway** (`gateway/`): device registry, polling, SQLite store-and-forward, watchdog kicks, diagnostics. Runs anywhere; systemd unit template in `gateway/nautilus-gateway.service` (commented).
5. **Protocols** (`protocols/`): Modbus RTU CRC16 FC03/FC06 + TCP header, CAN ID arbitration, UART loopback, SPI/I2C register emulators, MQTT in-process broker (retained + backoff). On Linux, SocketCAN `vcan0` can replace the CAN sim.
6. **Edge AI** (`ai/`): synthetic dataset (6,000), RandomForest + IsolationForest, PSI drift. Desktop proxy — export path to ONNX/TFLite-Micro documented in `ai/README.md`; not yet quantized/measured on MCU.
7. **Digital twin** (`twin/`): engine/motor/pump/propulsion assets with wear, alarms, estimated SFC (labelled estimate).
8. **Backend** (`backend/`): FastAPI — overview, assets, twin injection, history, events, devices, AI metrics, protocol self-test, efficiency. **Advisory only: no control endpoints exist.**
9. **Frontend** (`frontend/`): React+TS, 14 pages, hash-routed, live twin in-browser (so the demo works with backend offline), all controls functional.
## Data flow
```mermaid
sequenceDiagram
  participant S as Sensor/HAL
  participant F as Firmware core
  participant G as Gateway
  participant B as Backend
  participant U as UI
  S->>F: frame (temp, vib, rpm...)
  F->>F: filter + baseline z-score + health 0..100
  F->>G: queue
  G->>G: persist (SQLite), watchdog kick
  G->>B: telemetry
  B->>U: /api/overview (1 s cadence in demo)
  U->>U: charts, alarms, reports
```
## Capability truth table
See README matrix. Nothing physical has been validated; every hardware-facing item is marked simulated/planned.
