# NAUTILUS EDGE — Engineering Acceptance Report (v0.9.0-sim)
Generated from actual runs in this workspace. **No physical hardware was involved.**

## 1. Implemented modules
Firmware core + POSIX HAL (`firmware/`), STM32/ESP32 target guides (`firmware/targets/`), RTOS task model (`docs/rtos_task_model.md`), Linux gateway sim (`gateway/`), protocol simulators (`protocols/`), digital twin (`twin/`), Edge-AI pipeline (`ai/`), FastAPI backend (`backend/`), React+TS 14-page frontend (`frontend/`), security module (`security/`), hardware design package drafts (`hardware/`).

## 2. Build results (measured)
- C (GCC 14.2, CMake Release): built clean with `-Wall -Wextra -Wpedantic`.
- ASan+UBSan build (`-DNAU_SANITIZE=ON`): built and passed.
- Frontend: `npm run build` (tsc + Vite) — **clean** (175 kB JS / 56.6 kB gzip).
- Backend imports and serves via FastAPI TestClient + live server.

## 3. Automated test results (actual counts)
- C `test_core`: **13/13 checks passed** (determinism, filters, median, disconnect injection, fault alarms, log ring, z-score guard).
- Python pytest (protocols, twin, AI, gateway, API, security): **19 passed, 1 warning** (Starlette deprecation notice from TestClient).
- CI workflow (`.github/workflows/ci.yml`) runs all three suites on push/PR.

## 4. Edge-AI results (synthetic data only)
6,000 synthetic samples, 70/30 holdout (1,800 test): precision 0.9979, recall 0.9756, F1 0.9866, FPR 0.0008, confusion TP479/FP1/TN1308/FN12; desktop inference 33.7 ms/sample (sklearn, single-sample loop — **not** an MCU figure). IsolationForest flagged 8.2% of test set. These numbers describe separability of the synthetic generator, not field accuracy.

## 5. Performance measurements (localhost, this sandbox)
- C simulator: 200,000 steps in 0.33 s ≈ **615k steps/s** including CSV stdout to file.
- Gateway: 200 poll cycles × 4 assets in 0.03 s ≈ **24k samples/s** into in-memory SQLite.
- No CPU/memory profiling on target exists yet (no target).

## 6. Known defects / limitations
- Baseline "learning" is a simplified exponentially-weighted estimator frozen after 200 samples; not full Welford with decay.
- Frontend twin duplicates Python twin logic in TypeScript — drift risk; single-source-of-truth codegen is future work.
- CAN sim models arbitration only (no FD bit-rate switching, no >8-byte classic frames, no error frames).
- MQTT is in-process; no TLS, QoS persistence, or broker failover.
- Health score is a heuristic anchored to temp/vibration thresholds, not a calibrated RUL model.
- `cppcheck`/`clang-tidy` not installed in this sandbox — wired as a CI recommendation, not run locally.
- KiCad layout/3D not created: deliberately gated behind ERC review (see `hardware/kicad/README.md`).

## 7. Security findings
No secrets in repo. RBAC + audit + HMAC manifest signing implemented and unit-tested (including a tamper-detection test that initially caught a test bug — fixed). All crypto is simulation-grade; production requires Ed25519/X.509/secure-boot provisioning. Advisory-only API surface (no control endpoints) is itself a security property. `pip-audit`/`npm audit` should gate releases.

## 8. Simulated vs physically validated
| Capability | Status |
|---|---|
| Virtual sensors, firmware logic, gateway, protocols, twin, AI (synthetic), UI | Simulated & tested in software |
| STM32/ESP32 firmware execution | Not run on hardware — porting guides only |
| Sensors, CAN/Modbus wiring, power, PCB | Not built; draft design package only |
| Predictive accuracy on real machinery | Not validated — synthetic only |

## 9. Remaining hardware requirements
Dev boards (Nucleo-class STM32H7/F7, ESP32-DevKitC), CAN transceiver, accelerometer, temp/current/pressure sensors per `hardware/bom/prototype_bom.csv`, bench supply, logic/SWD debugger. Then: re-verify MPNs, KiCad ERC/DRC, bring-up checklist execution.

## 10. Release readiness
**Ready as a software simulation/portfolio release (v0.9.0-sim). Not ready as a deployable machinery product** — hardware bring-up, on-target validation, production PKI, and field-data model validation are all outstanding by design.

## Addendum — autonomous continuation cycle (measured)
- **RTOS POSIX simulation** (`firmware/rtos_sim/`): CTest now 3/3. Normal run: 100 acquired / 100 processed, 0 supervisor resets. Stall-injection run: supervisor detects acquisition starvation >600 ms and records exactly 1 simulated reset. Host-thread simulation — not MCU timing validation.
- **Edge AI export**: compact forest (40 trees, depth 6; precision 0.9978 / recall 0.9450 / F1 0.9707 on synthetic holdout) exported to (a) standalone C — class agreement 1.0000 vs sklearn (n=500, max prob diff 1e-6), host latency ~0.32 µs/sample (x86 -O2, NOT MCU); (b) ONNX — agreement 1.0000, max diff 0.0, 68,966 bytes. Int8 quantization still pending (blocker B6-adjacent, documented).
- **Persistence**: SQLite tested incl. `/api/db/stats`; PostgresStore implemented + compose service defined, live-Postgres test blocked (no server in sandbox — BLOCKERS B3).
- **Deployment**: docker-compose (Postgres/Mosquitto/backend/frontend) + Dockerfiles + Nginx /api proxy; YAML validated programmatically, containers not run (no Docker daemon — B2).
- **Coverage**: 24 Python tests pass; weighted source coverage **86.2%** (`docs/coverage.json`). Uncovered paths are honest ones (no broker/server/target).
- **Benchmarks**: gateway ~33k samples/s (in-memory SQLite, rerun variance noted), C sim ~591k steps/s (`docs/benchmarks.json`).
- **STM32/ESP32 HAL stubs** compile host-side with -Wall -Wextra (hardware fills remain TODO).
- Reproducibility fix found & fixed this cycle: exporter pipeline made idempotent (`ai/edge_model/run_all_exports.sh`) so parity/latency metrics survive re-runs.
