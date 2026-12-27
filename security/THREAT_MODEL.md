# Threat model (summary)
Assets: telemetry integrity, firmware integrity, operator trust in alarms, gateway availability.
Adversaries: network attacker, malicious/compromised node, insider operator misuse.
| Threat | Mitigation (sim → production path) |
|---|---|
| Spoofed telemetry | Simulated HMAC device identity (`security.py`) → X.509 per-device certs in secure element (ATECC608-class), TLS 1.3 MQTT |
| Firmware tampering | HMAC-signed manifest demo → Ed25519, STM32 secure firmware install / ESP32 Secure Boot v2, anti-rollback counters |
| Rogue commands | RBAC (admin/operator/viewer) + **no control endpoints by design** |
| Replay | Production: timestamp+nonce+sequence; sim: audit timestamps |
| Credential leak | No secrets in repo (`.gitignore` + CI secret-scan step recommended); keys via env |
| DoS on gateway | Store-and-forward buffer caps, watchdog supervision, reconnect backoff |
Residual risk: all crypto here is simulation-grade; production PKI/secure-boot provisioning is a hardware-phase gate. Run `pip-audit`/`npm audit` in CI before release.
