# Changelog
## [Unreleased]
### Changed
- BOM re-priced line-by-line in INR from actual Indian listings checked 2026-12-27 (Robu, KTRON, Mouser/DigiKey/element14 India, LionCircuits, Evelta, Chiptronicx): per-unit ₹10,771, lab one-time ₹9,144. Every row now carries a Price Basis + Source; lines without a verified live INR listing remain flagged estimates. Engineering fixes found while pricing: INA226 package corrected to VSSOP-10, AP2112K package corrected to SOT-23-5, U9 specified as 24 V-input B2405S-1W, CP2102N flagged EOL for re-selection.
### Added
- Edge-model int8 quantization (ROADMAP item 1): `ai/edge_model/quantize_edge.py` exports uint8-threshold/int8-prob and int16 variants of the 40-tree forest with matching C inference (`edge_infer_int8.c`, `edge_infer_int16.c`, verified by `verify_int8.py`). Int8: 9,330 B est. flash vs 29,856 B float32, F1 0.9706 vs 0.9707, 99.78% class agreement; int16: 11,196 B, identical F1, 100% agreement; compiled-C vs Python sim max prob diff 1e-06. Plus distilled-MLP full-int8 TFLite export (`export_tflite.py`, 4,576 B, separate model — agreement vs float MLP/forest 100% on n=500). MCU latency/RAM remain TBD on target hardware (B6); all host timings labelled host-only.

## [0.9.0-sim] — simulation release
### Added
- Portable C11 firmware core (virtual sensors, filtering, baseline health scoring) + POSIX HAL; STM32/ESP32 HAL skeletons
- POSIX RTOS task-model simulation with queue pipeline and watchdog supervisor (fault-injection tested)
- Protocol simulators: Modbus RTU/TCP, CAN arbitration, UART/SPI/I2C, MQTT (in-process + paho adapter)
- Linux gateway simulation with SQLite store-and-forward
- Digital twin: marine engine, aux motor, cooling pump, propulsion train
- Edge AI: synthetic dataset, RandomForest/IsolationForest evaluation, PSI drift; C-exported forest (100% parity) and ONNX export (100% parity)
- FastAPI backend with SQLite/Postgres-ready persistence layer
- React+TypeScript 14-page operator console (live twin, fault injection, reports, RBAC demo)
- Security module: RBAC, audit log, HMAC-signed manifests, threat model
- Docker deployment stack (Postgres + Mosquitto + backend + frontend/Nginx)
- Hardware design package drafts (BOM, pin mapping, power, bring-up checklist)
### Known limitations
Simulation only — see docs/BLOCKERS.md and docs/ACCEPTANCE_REPORT.md.
