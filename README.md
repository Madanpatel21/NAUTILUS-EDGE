# ⬢ NAUTILUS EDGE
### AI-powered embedded intelligence & industrial edge platform for machinery monitoring and predictive maintenance

> **Status: hardware-independent simulation build (v0.9.0-sim).** Every number in this repo comes from simulators and synthetic data. Nothing here has been validated on physical machinery — and nothing claims to be. The system is **advisory only**: it has no propulsion or safety-critical control outputs.

![platform](https://img.shields.io/badge/platform-Linux%20%7C%20STM32%20%7C%20ESP32-22d3ee) ![ci](https://img.shields.io/badge/tests-C%20%2B%20Python%20CI-blue) ![hardware](https://img.shields.io/badge/hardware-NOT%20validated-fbbf24)

## The problem
Marine and industrial machinery fails expensively and often silently: bearing wear shows up as vibration, cooling problems as temperature creep, electrical faults as current drift — hours before a breakdown. NAUTILUS EDGE watches those signals at the edge, scores machinery health, detects anomalies, and tells operators *what is degrading and how fast*, before it becomes a port call or a factory stop.

## What this repo actually contains
A working, tested vertical slice — **sensor physics → firmware health scoring → Linux gateway → protocol simulators → digital twin → Edge-AI evaluation → API → 14-page operator console** — built so real STM32/ESP32 nodes can be dropped in behind the same HAL later.

| Module | Implementation | Evidence |
|---|---|---|
| Firmware core (C11) | Virtual sensors, filters, commissioning-frozen baseline, z-score + ISO-anchored thresholds, ring diagnostics | `firmware/`, CTest 3/3 suites, ASan+UBSan clean |
| HAL | Function-pointer vtable; POSIX impl; STM32/ESP32 porting guides | `firmware/include/nautilus_hal.h` |
| RTOS model + POSIX sim | Task pipeline (acquire→process→comms) + supervisor that catches a stalled task — CTest-verified fault injection | `firmware/rtos_sim/`, `docs/rtos_task_model.md` |
| Linux gateway | Registry, polling, SQLite store-and-forward, watchdog kicks | `gateway/` |
| Protocols | Modbus RTU/TCP (CRC16), CAN arbitration, UART/SPI/I2C emulators, MQTT broker sim, **SAE J1939** (EEC1/EEC2, DM1-over-BAM, TP), **NMEA 2000/0183** (fast-packet, GNSS), **Sparkplug B** codec/node/host, **OPC UA** server (asyncua) | `protocols/`, pytest |
| Digital twin | Engine/motor/pump/propulsion with wear, fault injection, labelled efficiency estimates; **physics-based diesel v2** (turbo lag, PI governor, propeller cubic law, thermal ODE) + **IMO attained-CII estimator** | `twin/`, pytest |
| Edge AI | Synthetic 6k dataset, RandomForest + IsolationForest, PSI drift; compact forest exported to **standalone C (100% parity)** and **ONNX (100% parity)**; **int8/int16 quantization** (int8: 9,330 B est. flash, F1 0.9706) + distilled full-int8 **TFLite** model (4,576 B); physics dataset v2 cross-domain eval | `ai/metrics.json`, `ai/edge_model/` |
| Backend | FastAPI: overview, twin injection, history/events, devices, AI metrics, protocol self-test, DB stats, **copilot API**; SQLite default, Postgres + **QuestDB/TimescaleDB adapters** behind one store interface; **OpenTelemetry spans + Prometheus `/metrics`** | `backend/`, `deployment/` (Docker stack) |
| Frontend | React + TypeScript, **14 pages**, live twin, fault injection, reports download, RBAC demo, theme | `frontend/` |
| Security | RBAC, audit log, HMAC-signed manifests, device identity sim, threat model | `security/` |
| Signed OTA + fleet sim | HMAC bundles (sha256-pinned), A/B slots, boot-confirm rollback, power-loss recovery, canary-gated rollout | `ota/` |
| Offline copilot | BM25 RAG over manuals grounded in live twin state — citations, abstention, control-request refusal; optional local GGUF via llama.cpp | `copilot/` |
| Zephyr RTOS app | Same C core as Zephyr threads (msgq/atomics/supervisor); built & run on `native_posix_64`, QEMU Cortex-M3 in CI (Zephyr v3.7.0 LTS, `west.yml`) | `firmware/zephyr/`, `.github/workflows/zephyr.yml` |
| Hardware package | BOM, pin mapping (draft), power architecture, KiCad gate + bring-up checklist; **interactive 3D PCB web viewer** (orbit/exploded/X-ray, click-to-inspect) + **interactive circuit schematic** (pin-accurate nets, click-to-trace) | `hardware/`, frontend page “PCB 3D Design” |

### Capability truth table
- ✅ **Implemented & tested (simulation):** everything above, incl. marine protocols (J1939/NMEA 2000), Sparkplug B + OPC UA, physics twin v2 + CII, int8/int16 edge quantization + TFLite, signed OTA sim, TSDB adapters (fake-transport tested), offline copilot, Zephyr app.
- 🟡 **Simulated / CI-side:** QEMU Cortex-M3 Zephyr run (workflow-defined; first CI run pending), live QuestDB/TimescaleDB servers, MQTT/TLS uplink.
- ⏳ **Planned:** on-target STM32/ESP32 HALs + measured MCU latency/RAM, KiCad layout → ERC/DRC → fab, bench/HIL validation (see `docs/ROADMAP.md`, `docs/BLOCKERS.md`).
- ⛔ **Not claimed:** physical validation, real-world predictive accuracy (all datasets synthetic), production deployment, electrical compatibility of the draft PCB design.

## Architecture
```mermaid
flowchart LR
  VS[Virtual sensors] --> HAL[HAL vtable]
  HAL --> FW[Portable C firmware core]
  FW --> GW[Linux gateway + SQLite]
  GW --> P[Modbus · CAN · UART · SPI · I2C · MQTT sims]
  GW --> AI[Edge AI anomaly detection]
  TWIN[Digital twin] --> GW
  GW --> API[FastAPI]
  API --> UI[React TS console — 14 pages]
```
Full diagrams: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Quick start (offline-capable after install)
```bash
# 1) Firmware core + tests
cmake -S firmware -B firmware/build && cmake --build firmware/build -j4
ctest --test-dir firmware/build --output-on-failure
./firmware/build/nautilus_sim 42 600 degrading   # CSV telemetry stream

# 2) Python stack + tests (protocols, twin, gateway, AI, API, security)
pip install -r requirements.txt
PYTHONPATH=protocols:twin:gateway:ai:backend:security:copilot:ota \
  python3 -m pytest protocols/tests twin/tests ai/tests gateway/tests backend/tests security/test_security.py ota/tests copilot/tests -q

# 3) Train the Edge-AI model (regenerates ai/metrics.json + model.joblib)
PYTHONPATH=protocols:twin:gateway:ai python3 ai/scripts/train.py

# 4) Backend (terminal 1)          5) Frontend (terminal 2)
PYTHONPATH=protocols:twin:gateway:ai:backend uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
cd frontend && npm install && npm run dev        # http://localhost:5173
```
Or run everything headless: `./scripts/run_all.sh`.

## Try this in the UI
1. **Digital Twin** → inject `fault` on ME-01 → watch **Monitoring** alarms, **Events**, and health decay.
2. **Predictive Maintenance** → read the model card (synthetic-data metrics, honestly labelled).
3. **Communication Diagnostics** → re-run the live Modbus/CAN self-test.
4. **Firmware** → verify the signed-manifest demo with real WebCrypto SHA-256.
5. **Reports** → download a diagnostic report generated from live twin state.
6. **Settings** → lower the vibration threshold and watch alarms react instantly.

## Measured results (this build, this machine — see ACCEPTANCE_REPORT)
- C tests: **3/3 CTest suites** (core checks + RTOS normal/stall supervision; ASan+UBSan clean) · Python: **84 passed** · Frontend: production build clean.
- Edge export: C inference parity **100%**, ONNX parity **100%** (host-measured latency ~0.32 µs/sample on x86 — MCU TBD).
- Edge AI (synthetic, 1,800-sample holdout): precision **0.9979**, recall **0.9756**, F1 **0.9866**, FPR **0.0008** — *synthetic data; not real-world accuracy.*
- Throughput: C sim ≈ **615k steps/s**; gateway ≈ **24k samples/s** (in-memory SQLite, localhost).

## Roadmap
Sequential Horizon-1 items 1–8 are implemented (int8 quantization → marine protocols → OPC UA/Sparkplug → OTA → physics twin + CII → TSDB/OTel → offline copilot → Zephyr/QEMU CI). Next: STM32H7/ESP32-S3 HAL bring-up → KiCad layout + ERC/DRC gate → bench validation vs. the same test vectors used here → field pilot on one auxiliary motor before any propulsion-adjacent deployment. Full plan: [`docs/ROADMAP.md`](docs/ROADMAP.md); live status: [`docs/TRACKER.md`](docs/TRACKER.md); blockers: [`docs/BLOCKERS.md`](docs/BLOCKERS.md).

## Companion cloud app — SENTRIX (Salesforce)
NAUTILUS EDGE is the device/edge side of one integrated system. Its cloud counterpart **SENTRIX** (Salesforce-native asset/service platform: Platform Events telemetry ingestion, threshold-based health scoring, automated work orders/SLA) lives in a separate repo: https:https://github.com/Madanpatel21/Sentrix.git — edge-detected faults become tracked Salesforce service actions.

## Contributing / license
Issues and PRs welcome (see `.github/` templates in roadmap). MIT — see `LICENSE`. No secrets belong in this repo, ever.
