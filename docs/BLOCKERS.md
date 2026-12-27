# Blocker register — items that genuinely require external resources
| # | Item | Why blocked here | Safe alternative shipped | Unblock step |
|---|---|---|---|---|
| B1 | Run STM32/ESP32 firmware on boards | No physical boards/sensors | Portable C core + POSIX HAL + compiled HAL stubs + same unit tests host-side | Procure boards per `hardware/bom/`; implement Cube/IDF HAL fills |
| B2 | Execute docker-compose stack | No Docker daemon in sandbox | Compose + Dockerfiles validated as YAML; backend tested via TestClient/uvicorn | `docker compose -f deployment/docker-compose.yml up --build` on a Docker host |
| B3 | Postgres integration test | No Postgres server reachable | SQLite default (tested); PostgresStore code-path + compose service | Start compose postgres, set `NAUTILUS_DB_URL`, run persistence tests |
| B4 | Live MQTT publish test | No broker in sandbox | In-process broker sim (tested) + paho adapter + Mosquitto compose service | Start mosquitto service, run publish smoke |
| B5 | KiCad layout + 3D export | No KiCad in sandbox; layout needs ERC review anyway | BOM/pin-map/power docs + bring-up gate in `hardware/kicad/README.md` | Install KiCad 8+, create project, ERC→layout→DRC→export |
| B6 | MCU latency/RAM for edge model | No target board | C-export parity (100%) + host latency measured & labelled host-only | Flash `edge_infer` core-only loop on STM32H7/ESP32-S3, measure with DWT CYCCNT |
| B7 | Field-data model validation | No machinery data (and none fabricated) | Synthetic pipeline fully reproducible | Collect labelled fleet data under data-sharing agreement |
| B8 | cppcheck/clang-tidy local run | Tools not installed in sandbox | ASan+UBSan clean; CI recommendation documented | `apt install cppcheck clang-tidy` or CI job |
| B9 | Push to GitHub / create remote | No credentials (by design — never fabricate) | Local git repo, clean tree, GitHub-ready structure + CI | `git remote add origin <url> && git push` by maintainer |
