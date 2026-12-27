"""Signed OTA bundle build/verify (SIMULATION-GRADE crypto).

Reuses security.py's HMAC manifest signing (sign_manifest/verify_manifest).
Integrity chain: sha256(payload) pinned in the manifest + HMAC over the
canonical-JSON manifest. Production must use Ed25519 signatures + secure boot
(STM32CubeProgrammer signing / ESP32 secure boot v2) and per-device keys or
certificates in a secure element — see security/THREAT_MODEL.md. The shared
HMAC key here is a simulation stand-in; never ship it.
"""
from __future__ import annotations
import hashlib, sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_sec = str(_ROOT / "security")
if _sec not in sys.path:
    sys.path.insert(0, _sec)
from security import sign_manifest, verify_manifest  # noqa: E402

class OTAError(Exception):
    """Bundle rejected (signature/hash/device/version policy)."""
class PowerLoss(OTAError):
    """Simulated power loss mid-update (device must stay on the old slot)."""

def parse_version(v: str) -> tuple:
    parts = []
    for p in str(v).split("."):
        digits = "".join(c for c in p if c.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)

def build_bundle(device_id: str, version: str, payload: bytes, key: bytes, built_at: int = 0) -> dict:
    """device_id may be '*' for a fleet image (same hardware revision fleet-wide)."""
    manifest = {
        "device": device_id, "version": version, "size": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "built_at": built_at, "format": "nautilus-ota-sim/1",
    }
    return {"manifest": manifest, "payload_hex": bytes(payload).hex(),
            "signature": sign_manifest(manifest, key)}

def verify_bundle(bundle: dict, key: bytes, expected_device: str | None = None):
    """Return (ok, reason). Checks size, sha256, HMAC signature, device match."""
    try:
        manifest = bundle["manifest"]
        payload = bytes.fromhex(bundle["payload_hex"])
    except Exception as e:
        return False, f"malformed bundle: {e}"
    if len(payload) != manifest.get("size"):
        return False, "size mismatch"
    if hashlib.sha256(payload).hexdigest() != manifest.get("sha256"):
        return False, "sha256 mismatch (payload tampered or truncated)"
    if not verify_manifest(manifest, key, bundle.get("signature", "")):
        return False, "signature mismatch (manifest tampered or wrong key)"
    if expected_device is not None and manifest.get("device") not in (expected_device, "*"):
        return False, f"device mismatch: bundle for {manifest.get('device')!r}, device {expected_device!r}"
    return True, "ok"
