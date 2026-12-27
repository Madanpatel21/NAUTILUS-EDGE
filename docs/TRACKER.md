# Implementation tracker (living document — updated each cycle)
Status key: ✅ done+tested · 🟡 simulated/partial · ⏳ planned · ⛔ lacks external test (see BLOCKERS.md)

| Area | Status | Evidence |
|---|---|---|
| C firmware core + POSIX HAL | ✅ | CTest 13/13, ASan+UBSan clean |
| STM32/ESP32 HAL layers | 🟡 stubs compile, hardware fills TODO | `firmware/targets/*/hal_*.c` |
| RTOS task model + POSIX sim | ✅ | `nautilus_rtos_sim`: normal 100/100 frames; stall → supervisor reset = 1 (CTest) |
| Virtual sensors + fault injection | ✅ | firmware + twin modes |
| Protocols (Modbus/CAN/UART/SPI/I2C/MQTT sim) | ✅ | pytest |
| Signed OTA + fleet rollout sim | ✅ sim | HMAC-signed bundles (security.py reuse), A/B slots, boot-confirm rollback, power-loss recovery, canary-gated rollout; 7 tests. Production: Ed25519 + secure boot (THREAT_MODEL) | `ota/nautilus_ota/` |
| OPC UA + Sparkplug B uplink | ✅ sim | Sparkplug codec/edge/host (births, seq/bdSeq, alias store) + asyncua OPC UA server w/ client-read test (optional dep, importorskip) | `protocols/nautilus_proto/sparkplug.py`, `gateway/nautilus_gateway/opcua_server.py` |
| Marine protocols: J1939 + NMEA 2000 + 0183 | ✅ sim profile | EEC1/EFL/DM1-over-BAM, address claim/request, TP+fast-packet reassembly, GNSS/COG/engine PGNs; twin bridge (fault→DM1 SPN110). 15 tests; verify SPN layouts vs J1939-71 before real ECU interop | `protocols/nautilus_proto/{j1939,nmea2000,marine_bridge}.py` |
| Real MQTT adapter (paho) | 🟡 code + offline tests; live publish untested w/o broker | B4 |
| Linux gateway sim | ✅ | SQLite buffering, watchdog kicks |
| Digital twin | ✅ | 4 assets, wear/alarms/efficiency |
| Physics engine v2 + CII estimator | ✅ sim | MVM diesel: cubic propeller verified, SFC ~200 g/kWh rated, genset isochronous, wear/fouling faults; attained-CII arithmetic (unrated w/o segment thresholds). Dataset v2 cross-domain: v1→v2 F1 0.769, v2→v2 0.839 (both synthetic) | `twin/nautilus_twin/{physics,cii}.py`, `ai/{nautilus_ai/dataset_v2.py,scripts/eval_v2.py,metrics_v2.json}` |
| Edge AI (desktop) | ✅ | metrics.json (synthetic) |
| Edge export: C inference | ✅ | parity 100% (n=500), 0.322 µs/sample host x86 |
| Edge export: ONNX | ✅ | parity 100%, 68,966 bytes |
| Int8 quantization | ✅ | int8 forest 9,330 B est flash (float32 29,856 B), F1 0.9706 vs 0.9707, 99.78% agree; int16 11,196 B identical F1; C-vs-sim maxdiff 1e-06; distilled MLP int8 TFLite 4,576 B (agree 100% n=500). MCU latency/RAM TBD on board (B6). `ai/edge_model/quantize_edge.py`+`verify_int8.py`+`export_tflite.py` |
| Backend FastAPI | ✅ | TestClient + live curl |
| Persistence SQLite→Postgres | 🟡 SQLite ✅ tested; Postgres ⛔ no server | B3 |
| Zephyr RTOS demo + CI (native_posix/QEMU) | ✅ sim | `firmware/zephyr/nautilus_edge` on Zephyr v3.7.0 LTS (west.yml pin, zephyr.yml workflow); native_posix_64 built+run locally in sandbox (banner/frames/watchdog/FAULT alarms verified); qemu_cortex_m3 job CI-side (no ARM toolchain in sandbox) | `firmware/zephyr/`, `west.yml`, `.github/workflows/zephyr.yml` |
| Offline maintenance copilot (RAG) | ✅ sim | BM25 over manuals + twin grounding, citations, abstention, control-refusal guardrails; extractive default + optional local GGUF (llama.cpp) fallback-reported; demo corpus synthetic. 13 tests (11 unit + 2 API) | `copilot/nautilus_copilot/`, `copilot/manuals/`, `/api/copilot/*` |
| TSDB adapters (QuestDB/TimescaleDB) + OpenTelemetry | ✅ sim | `backend/app/tsdb.py` line-protocol/hypertable adapters behind store interface (fake-transport tests, no live server — B3-class); OTel spans + `/metrics`; compose `--profile tsdb` | `backend/app/{tsdb,observability}.py`, 8 tests |
| Frontend 14 pages | ✅ | production build clean |
| Security RBAC/signing/audit | ✅ (simulation-grade crypto) | pytest incl. tamper test |
| Docker deployment | 🟡 YAML validated; run blocked (no daemon) | B2 |
| KiCad PCB | 🟡 design package drafted; layout gated | B5 |
| Bill of Materials | ✅ 35 lines / ₹10,771 per unit + ₹9,144 lab; re-priced 2026-12-27 line-by-line from Indian listings (Robu/KTRON/Mouser/DigiKey/element14 IN etc.) with per-row Price Basis+Source — 15 live, 3 flagged-listing, 17 flagged estimates (nothing estimate-based shown as live); generated CSV+XLSX+web page from one source (`scripts/generate_bom.py`); interactive costing/search/export screenshot-verified | `hardware/bom/`, frontend `bom` page |
| Circuit schematic web page | ✅ SVG, pin-derived Manhattan routing, net/trunk highlighting, section views, screenshot-verified | frontend `circuit` page, `lib/schematic.ts` |
| PCB 3D web viewer | ✅ interactive (Three.js): orbit/zoom/click-select, exploded slider, X-ray, section filters; screenshot-verified (docs/pcb-3d-*.png) | frontend `pcb3d` page, `lib/pcbModel.ts` |
| CI (GitHub Actions) | ✅ workflow committed | `.github/workflows/ci.yml` |
| Coverage | ✅ measured 86.2% weighted source | docs/coverage.json |
| Benchmarks | ✅ measured | docs/benchmarks.json |
| GitHub remote push | ⛔ needs maintainer credentials | B9 |

| Roadmap H1/H2/H3 proposals | ✅ sequential items 1–8 done | IACS E26/E27 mapping and other H1 bullets (AAS export, WebSocket streaming, fuzzing, SBOM…) remain in `docs/ROADMAP.md` |

## Release status
v0.9.0-sim: **software-complete simulation release**. Not hardware-validated. See ACCEPTANCE_REPORT.
