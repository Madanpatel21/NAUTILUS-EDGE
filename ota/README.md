# NAUTILUS EDGE — OTA update + fleet rollout (simulated)

Signed firmware-update mechanics, simulated end-to-end in Python. No real
firmware images, no network, no device — the "devices" are slot machines that
model the boot/rollback behaviour of a production A/B updater (MCUboot /
ESP-IDF OTA pattern).

## Pieces
- `nautilus_ota/bundle.py` — bundle = manifest {device, version, size, sha256,
  built_at} + payload; integrity via sha256 pinning + HMAC signature reusing
  `security/security.py` (`sign_manifest`/`verify_manifest`).
- `nautilus_ota/device.py` — `DeviceUpdater`: A/B slots, write-to-inactive,
  pending-confirm at boot (self-test + slot hash), swap on success, rollback
  to the retained previous image on failure; simulated power loss mid-write
  leaves the inactive slot `corrupt` and the active slot untouched.
- `nautilus_ota/fleet.py` — `FleetManager`: staged rollout with **canary
  gating** — canaries update first; any canary rejection/rollback/power-loss
  halts the campaign and leaves remaining devices untouched (`skipped`).

## Security honesty
This is **simulation-grade**: a shared HMAC key stands in for production
signing. Before any real deployment: Ed25519 (or ECDSA) signatures verified
by the bootloader, secure boot (STM32CubeProgrammer / ESP32 Secure Boot V2),
per-device keys/certificates anchored in a secure element (ATECC608/TPM),
anti-rollback counters in OTP/RPMB, and TLS-protected transport. Ships also
cannot be visited to fix a bad update — rollback + canary are safety features,
not conveniences. See `security/THREAT_MODEL.md`.

## Tests
`python3 -m pytest ota/tests/ -q` — tamper detection (payload + manifest),
downgrade/wrong-device rejection, self-test rollback, power-loss recovery,
canary-halt and complete fleet rollouts.
