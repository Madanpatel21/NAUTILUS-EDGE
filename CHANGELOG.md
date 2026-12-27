# Changelog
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
