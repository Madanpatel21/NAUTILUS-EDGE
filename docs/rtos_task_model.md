# RTOS task model (FreeRTOS/Zephyr-compatible, POSIX-simulated)
| Task | Priority | Period | Queue/out | Watchdog |
|---|---|---|---|---|
| Acquisition | High (5) | 100 ms..1 s | sensorQ (depth 16, overwrite-oldest policy) | kicks acquire_alive flag |
| Processing | AboveNormal (4) | event-driven | diagQ | — |
| Comms | Normal (3) | event-driven + 5 s heartbeat | txQ | reconnect with backoff |
| Diagnostics | Low (1) | 5 s | — | stack watermark, log ring |
| Supervisor | High (5) | 500 ms | — | resets node if any alive-flag stale >3× period; feeds IWDG/TWDT only when all healthy |
Deadlock rules: single lock ordering (config > log), no lock held across queue waits, ISR→task via queue only.
Simulation: `gateway` runs the same acquire→process→publish pipeline with Python threads/queues; C core simulated tasks are in `firmware/src/main_sim.c` (single-threaded deterministic build for reproducibility).
Stack sizing (initial, to be measured on target): Acquisition 1024 words, Processing 2048, Comms 3072 (TLS), Diag 1536 — right-size with `uxTaskGetStackHighWaterMark`.
