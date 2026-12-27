# NAUTILUS EDGE — Roadmap: updated implementations & future technologies

> **Status: proposals, except where marked ✅.** Item 1 below is implemented (see `ai/edge_model/`).
> All items remain **advisory monitoring/diagnostics only** — no autonomous machinery control.
> Everything in Horizon 1 is buildable today in the existing simulation stack (no hardware needed).

## Recommended sequence (highest value first)

| # | Item | Horizon | Why first |
|---|------|---------|-----------|
| 1 | Int8 quantization of the edge forest (+ TFLite Micro export option) | H1 | ✅ Done 2026-12-27: int8 forest 9,330 B est. flash (vs 29,856 B float32), F1 0.9706 vs 0.9707; int16 variant identical F1/100% agreement; distilled MLP → int8 `.tflite` 4,576 B. MCU latency/RAM still TBD on target (B6) |
| 2 | Marine protocol pack: **SAE J1939 + NMEA 2000** simulators | H1 | ✅ Done 2026-12-27: J1939 (EEC1/EEC2, EFL/P1, DM1-over-BAM, address claim/request/ACK, TP reassembly) + NMEA 2000 (engine rapid/static fast-packet, COG/SOG, GNSS, system time) + NMEA 0183 (GGA/RMC); twin bridge maps asset state↔bus, fault→DM1. 15 new tests |
| 3 | **OPC UA + MQTT Sparkplug B** gateway uplink (Unified Namespace) | H1 | ✅ Done 2026-12-27: Sparkplug B codec+edge node+host (births/deaths/seq/bdSeq, alias resolution) on in-process broker; OPC UA server (asyncua) exposing twin assets, client-read verified. Optional deps (asyncua) not in core requirements |
| 4 | **Signed OTA + fleet management** sim (A/B partitions, rollback, cert expiry) | H1 | ✅ Done 2026-12-27: HMAC-signed bundles (reusing security.py), A/B slot updater w/ pending-confirm+rollback+power-loss sim, canary-gated fleet rollout (`ota/nautilus_ota/`). Cert-expiry/device-identity UI remains future (needs PKI) |
| 5 | Physics-based engine sim v2 + hybrid twin (propeller law, fuel/CII estimator) | H1 | ✅ Done 2026-12-27: MVM diesel (turbo lag, λ-derate, PI governor, propeller cubic, thermal ODE, wear/fouling) + CII/CO2 estimator + physics dataset v2 w/ domain randomization; cross-domain experiment (v1→v2 F1 0.769, v2→v2 0.839). Hybrid PINN residual remains future |
| 6 | Time-series DB adapter (TimescaleDB/QuestDB) + OpenTelemetry | H1/H2 | ✅ Done 2026-12-27: `backend/app/tsdb.py` QuestDB line-protocol + TimescaleDB hypertable behind the store interface (injectable transports, fake-tested — no live TSDB in sandbox), compose `--profile tsdb` services; OTel HTTP/tick/gateway-poll spans + Prometheus `/metrics`; graceful no-op without OTEL packages |
| 7 | Offline **LLM maintenance copilot** demo (RAG over manuals, local quantized model) | H1/H2 | ✅ Done 2026-12-27: `copilot/nautilus_copilot/` — BM25 RAG over markdown manuals + live twin grounding, citations on every claim, abstention below relevance threshold, control-request refusals; extractive composer default, optional local GGUF via llama.cpp (`NAUTILUS_COPILOT_MODEL`) with transparent fallback. API: `POST /api/copilot/ask`, `GET /api/copilot/status`. Demo corpus synthetic/simulator-profile (`copilot/manuals/`); drop real manuals via `NAUTILUS_COPILOT_MANUALS`. No live LLM weights in sandbox — backend reports `llm_available:false` honestly |
| 8 | **Zephyr RTOS `native_posix` + QEMU/Renode ARM emulation in CI** | H2 | ✅ Done 2026-12-27: `firmware/zephyr/nautilus_edge` app (acq→msgq→proc + supervisor threads, same portable core) + root `west.yml` pinning Zephyr v3.7.0 LTS + `.github/workflows/zephyr.yml` (native_posix_64 host-toolchain build/run and qemu_cortex_m3 gnuarmemb build/QEMU run, both asserting banner/frames/watchdog lines). **Validated locally in sandbox on native_posix_64** (real run: banner, frames ~84 °C/2.5 mm/s/health ~98, injected stall caught by supervisor, FAULT ramp → alarms); ARM/QEMU job is CI-side only here (no arm toolchain/qemu in sandbox) — first green CI run is the remaining proof |

---

## Horizon 1 — Updated implementations (buildable now, simulation-first)

### Firmware / edge platform
- ✅ **Int8/int16 quantization** of the exported forest (per-feature affine threshold codes + uint8 leaf probs; accuracy/size delta vs FP32 in `edge_metrics.json`) and **distilled MLP → full-int8 TFLite** export. *Plugs into: `ai/edge_model/` (`quantize_edge.py`, `verify_int8.py`, `export_tflite.py`).* Done 2026-12-27.
- ✅ **Zephyr RTOS target** alongside POSIX sim: `firmware/zephyr/nautilus_edge/` Zephyr app reusing the portable core unchanged; CI builds/runs `native_posix_64` and `qemu_cortex_m3` (QEMU). *Plugs into: `firmware/targets/` for STM32/ESP32 board support next (H2 hardware phase).* Done 2026-12-27 (native_posix_64 run validated locally; QEMU job CI-side).
- **Rust safety-adjacent modules** — rewrite protocol parsers (Modbus/CAN frame decode) in Rust: memory-safe parsing of untrusted bus data is the #1 firmware bug class. *Plugs into: `protocols/` as a compiled helper or examples.* Effort: M
- ✅ **OTA update simulation**: signed bundles (reuse `security.py` HMAC manifests), A/B slot sim, version rollback, power-loss recovery (`ota/nautilus_ota/`). Done 2026-12-27 (on-device boot-confirm integration remains for the hardware phase).
- **Watchdog + brownout/power-fail handling** in RTOS sim (24 V marine supplies dip during starter cranking — a real-world edge case). Effort: S

### Protocols / interoperability
- ✅ **SAE J1939 + NMEA 2000** simulators feeding the twin (`protocols/nautilus_proto/j1939.py`, `nmea2000.py`, `marine_bridge.py`). Done 2026-12-27 — verify SPN layouts vs J1939-71 before real-ECU interop (simulator profile).
- ✅ **OPC UA server** (asyncua, `gateway/nautilus_gateway/opcua_server.py`) with twin-asset address space, plus **Sparkplug B** MQTT payloads with NBIRTH/DBIRTH certificates (`protocols/nautilus_proto/sparkplug.py`, protobuf-subset codec; datasets/properties not implemented). Done 2026-12-27.
- **CAN XL / CAN FD** frame extensions in the bus sim (larger data fields for modern ECUs). Effort: S
- **Modbus TCP + OPC UA PubSub** variants next to existing Modbus RTU sim. Effort: S

### Digital twin / data
- ✅ **Physics-based engine model v2**: mean-value diesel + propeller cubic law in `twin/nautilus_twin/physics.py` (v1 Asset retained for compatibility); domain-randomized v2 dataset + cross-domain eval (`ai/nautilus_ai/dataset_v2.py`, `ai/scripts/eval_v2.py`, `ai/metrics_v2.json`). Done 2026-12-27. PINN/hybrid residual twin is H3 watchlist.
- **ISO 23247-conformant twin entities** + **Asset Administration Shell (AAS)** JSON export per asset — the emerging interchange standard for twins. Effort: S
- **Hybrid twin**: first-principles model + ML residual correction (physics-informed), with uncertainty bands (conformal prediction) instead of point estimates. Effort: M
- **VDR-style data recorder**: tamper-evident ring-buffer "black box" export (voyage/maintenance forensics). Effort: S
- **Fuel / emissions / CII estimator**: CO₂, NOx-class estimates, Carbon Intensity Indicator — advisory reporting for EU MRV / FuelEU Maritime / IMO DCS. Effort: M

### Edge AI / analytics
- **Anomaly-detection models** (LSTM/TCN autoencoder) next to the classifier; **SHAP explanations** surfaced in the UI ("why did health drop?"). Effort: M
- **Time-series foundation models** (e.g. Chronos/TimesFM class) evaluated zero-shot as an offline benchmark track — watchlist item, see H3.
- **Drift + data-quality monitors** already partially present; add per-sensor validity windows (frozen/stuck sensor detection per ISO 13373 practice). Effort: S
- **Federated-learning simulation**: multiple virtual vessels train locally, aggregate model updates at shore — no raw data leaves the ship. Effort: M

### Backend / gateway / platform
- ✅ **TimescaleDB + QuestDB adapters** (`backend/app/tsdb.py`) behind the existing store interface (SQLite stays default): QuestDB line-protocol ingest + REST `/exec` (ranged/`SAMPLE BY` reads), TimescaleDB hypertable + 1-min continuous aggregate + 90-day retention. Selected via `NAUTILUS_TSDB_URL`. *Fake-transport tested; live-server run is a B3-class gate.* Done 2026-12-27.
- **NATS JetStream or Redpanda** streaming between gateway and backend (local-first, store-and-forward semantics kept). Effort: M
- ✅ **OpenTelemetry** traces/metrics (`backend/app/observability.py`): HTTP middleware spans, `twin.tick` + `gateway.poll` spans (duck-typed tracer on `Gateway`), in-process counters as Prometheus exposition at `GET /metrics`; exporter via `NAUTILUS_OTEL_CONSOLE=1`/injected exporter; no-op-safe if OTEL packages absent. Done 2026-12-27. Frontend span propagation remains future.
- **Fleet/device management**: provisioning flow, per-device X.509 identity (simulated TPM/secure-element), certificate expiry alerts page. Effort: M
- **gRPC or tRPC-style typed API** for the frontend (replace ad-hoc JSON) — optional, only if polling pain appears. Effort: M

### Frontend / UX
- **WebSocket live streaming** (replace polling) with a visible connection-state badge; reconnect/backfill handling. Effort: S–M
- **3D engine-room twin view** (reuse the PCB-3D Three.js pipeline): clickable machinery with live overlays — training-safe visualisation, not control. Effort: L
- **PWA offline mode** + **i18n** (multinational crews) + crew-role simplified views. Effort: M
- **AR maintenance overlay (mock)**: camera view with twin-anchored hints — demo-only until hardware; see H3.

### Security / compliance-by-design
- **IACS UR E26/E27 cyber-resilience mapping**: ship/onboard-system cyber requirements turned into explicit controls + evidence checklist pages. Effort: S–M (docs + checks)
- **Protocol-parser fuzzing** (libFuzzer/AFL harness in CI) for Modbus/CAN/J1939 decoders. Effort: M
- **SBOM (CycloneDX) generation** + SLSA-style build provenance in CI; `cppcheck`/`clang-tidy` CI jobs (B8). Effort: S
- **Secure-element device identity** (ATECC608-class part already procurable): challenge-response in sim now, silicon later. Effort: S (sim) + BOM +1 chip

---

## Horizon 2 — Pre-hardware upgrades (needs target toolchains / boards to fully validate)

- **Real STM32H7 + ESP32 bring-up** per BOM: CubeIDE/ESP-IDF HAL fills, SWD-flashed firmware, sensor calibration runs (B1). Replace CP2102N (EOL) with FT232RL-class bridge on the PCB spin.
- **KiCad layout → ERC/DRC → fab** (B5), then **HIL (hardware-in-the-loop)** testing: real node + simulated engine signals injected on CAN/J1939.
- **Measured edge-AI latency/RAM** on target (DWT cycle counter) to replace host-only numbers (B6).
- **Containerised gateway on K3s-lite** for the Linux node (vs plain systemd), if fleet OTA of gateway services is needed.
- **Private-network backhaul demo**: ship-to-shore sync via port Wi-Fi / 4G with store-and-forward proof (B4 MQTT live test rides along).

## Horizon 3 — Future technologies watchlist (R&D tracks, not commitments)

| Technology | Marine-edge relevance | Maturity note |
|---|---|---|
| **Time-series foundation models** (Chronos, TimesFM, Moirai-class) | Zero-shot anomaly/forecast on new engine types without retraining | Fast-moving; evaluate offline, distil/quantize before any edge claim |
| **Local LLM copilots** (quantized open models, RAG over engine manuals) | "Why is turbo temperature trending up?" answered from the manual + twin state, fully offline | Demo implemented as H1 #7 (`copilot/`); production hardening (real manuals, tuned local model, eval set) remains this watchlist item. Advisory only; guardrails + citations required; never a control input |
| **Physics-informed neural networks (PINNs)** | Hybrid twins that respect thermodynamics and extrapolate safely | Research-grade; promising for propeller/engine curves |
| **TSN (802.1Qbv/CAS) + CAN XL + 10BASE-T1S Ethernet** | Deterministic shipboard networks; single-pair Ethernet to sensors | Standardising in marine; adopt at PCB respin, not now |
| **OPC UA over TSN / PubSub (UDP)** | Shipyard-grade deterministic semantics to shore systems | Watch OPC Foundation marine profiles |
| **Wireless MEMS sensors + energy harvesting** (BLE/Wiegand, vibration-powered) | Retrofit sensing without 200 m cable runs in engine rooms | Products exist; battery/harvest budgets still tight |
| **Acoustic emission + online oil-debris/quality sensors** | Earliest bearing/combustion fault signals — beyond vibration RMS | Niche but proven in wind turbines; marine trials ongoing industry-wide |
| **Fibre-optic sensing (FBG)** | Strain/temperature in EMI-harsh, explosive spaces | Expensive interrogators; revisit for high-value assets only |
| **Post-quantum crypto readiness** (ML-KEM/ML-DSA) | 25-year vessel life vs harvest-now-decrypt-later | Design crypto-agility now; swap algorithms later |
| **Secure elements / TPM 2.0 + measured boot** | Device identity that survives physical access in port | ATECC608-class now; TPM on Linux gateway |
| **eBPF observability** on the Linux gateway | Zero-instrumentation tracing of third-party services | Linux-only; needs kernel ≥5.x on target |
| **WebAssembly edge functions** | Vendor/crew apps run sandboxed on the gateway without full containers | Ecosystem maturing (WASI); trial-worthy |
| **GaN/SiC power stages** | More efficient 24 V→48 V conversion, less heat in cabinets | Relevant if a 48 V bus spin happens; BOM/cost watch |
| **LEO satellite / private 5G backhaul** | Fleet sync mid-ocean; port private-5G | Starlink-Maritime-class exists; cost/policy per fleet |
| **AR crew assistance** (headset + twin overlay) | Guided inspection anchored to the 3D twin | Hardware-dependent; prototype with phone AR first |
| **Digital-twin training simulators** (Unreal/Omniverse-class rendering) | Crew training on the same twin used for monitoring | High effort; reuse twin *model*, not the web renderer |

## What we explicitly will NOT do
- No autonomous machinery/propulsion control from ML outputs — advisory alarms and recommendations only, until/unless a future safety case with independent protection layers exists.
- No cloud-dependent features: every Horizon-1 item must work offline on the vessel first, sync opportunistically second.
- No synthetic-data accuracy claims: physics-v2 data is still simulation until labelled fleet data exists (B7).

## BOM impact note
Most Horizon-1 items are software-only (₹0 BOM impact). Hardware-touching ones (secure element, bridge re-selection, wireless sensors) must be re-priced from Indian listings the same way the current BOM was — flagged in `hardware/bom/` when adopted, never silently assumed.
