# Changelog
## [Unreleased]
### Changed
- BOM re-priced line-by-line in INR from actual Indian listings checked 2026-12-27 (Robu, KTRON, Mouser/DigiKey/element14 India, LionCircuits, Evelta, Chiptronicx): per-unit ₹10,771, lab one-time ₹9,144. Every row now carries a Price Basis + Source; lines without a verified live INR listing remain flagged estimates. Engineering fixes found while pricing: INA226 package corrected to VSSOP-10, AP2112K package corrected to SOT-23-5, U9 specified as 24 V-input B2405S-1W, CP2102N flagged EOL for re-selection.
### Added
- Physics-based engine twin v2 + fuel/CII estimator (ROADMAP item 5): mean-value marine diesel model (`twin/nautilus_twin/physics.py`) — turbocharger lag + excess-air derate, PI governor (propulsion telegraph / genset isochronous), fixed-pitch propeller cubic law (verified: power ratio matches (n₁/n₂)³), lumped thermal ODE with cooling fouling, wear/injector/propeller-fouling fault knobs; rated-point SFC ~200 g/kWh, part-load penalty reproduced. Advisory CII/CO₂ estimator (`cii.py`, IMO attained-CII arithmetic, unrated without vessel-segment thresholds). Physics dataset v2 with domain randomization (`ai/nautilus_ai/dataset_v2.py`) and cross-domain experiment (`ai/scripts/eval_v2.py` → `ai/metrics_v2.json`: v1→v1 F1 0.9707, v1→v2 0.7689, v2→v2 0.8394, v2→v1 0.9030; both generators synthetic, v2 uncalibrated). v1 twin retained unchanged for compatibility. 10 new tests.
- Signed OTA + fleet rollout simulation (ROADMAP item 4): HMAC-signed bundles reusing `security.py` manifest signing (sha256-pinned payload), device updater with A/B slots + pending-confirm boot self-test + rollback to retained image + simulated power-loss-during-write recovery, and a canary-gated fleet rollout manager (canary failure halts campaign, rest skipped untouched). Simulation-grade crypto — production needs Ed25519 + secure boot (documented). 7 new tests.
- OPC UA + Sparkplug B gateway uplink (ROADMAP item 3): dependency-free Sparkplug B protobuf-subset codec with edge node (NBIRTH/DBIRTH/NDATA/DDATA/NDEATH/DDEATH, sequence + bdSeq rollover) and host application maintaining the Unified Namespace metric store with alias resolution, on the in-process MQTT broker; asyncua-based OPC UA server (`gateway/nautilus_gateway/opcua_server.py`, optional dependency) exposing twin assets as address-space variables with units, client-read verified. Twin→Sparkplug bridge included. 4 new tests.
- Marine protocol pack (ROADMAP item 2): SAE J1939 simulator (29-bit PDU1/PDU2 IDs incl. data-page bit, EEC1/EEC2/EFL-P1/total-hours, DM1 DTCs packed SPN/FMI/occurrence with BAM transport above one DTC, address claim, PGN request/ACK, TP fragmentation/reassembly, simulated engine ECU + monitor), NMEA 2000 simulator (engine rapid/static, COG/SOG, GNSS, system time PGNs with fast-packet fragmentation/reassembly, node + monitor), NMEA 0183 GGA/RMC sentences with checksum validation, and a twin bridge mapping digital-twin state to both buses (propeller-law proxies documented; twin TEMP_HIGH fault surfaces as DM1 SPN 110/FMI 2). Simulator profile — verify SPN layouts against J1939-71 before real-ECU interop. 15 new tests (42 total).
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
