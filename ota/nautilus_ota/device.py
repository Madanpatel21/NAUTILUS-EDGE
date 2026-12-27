"""Simulated device-side updater with A/B slots, pending-confirm and rollback.

Slot lifecycle: active -> (new bundle written to inactive slot as 'pending')
-> confirm_boot(self-test) -> 'activated' (slots swap) or 'rolled-back'
(pending discarded, old slot stays active). Simulated power loss during the
write leaves the inactive slot 'corrupt' and the active slot untouched —
the classic safe pattern real bootloaders (MCUboot/ESP-IDF OTA) implement.
Advisory note: this simulates firmware *download/install* mechanics only;
signing here is HMAC-simulation grade (see bundle.py).
"""
from __future__ import annotations
import hashlib
from .bundle import OTAError, PowerLoss, parse_version, verify_bundle

class DeviceUpdater:
    def __init__(self, device_id: str, key: bytes, version="1.0.0", payload: bytes = b"fw-1.0.0"):
        self.device_id = device_id
        self.key = key
        self.slots = {
            "A": {"version": version, "payload": bytes(payload), "state": "active"},
            "B": {"version": None, "payload": None, "state": "empty"},
        }
        self.active = "A"
        self.pending = None
        self.history = []

    @property
    def active_version(self):
        return self.slots[self.active]["version"]
    @property
    def active_payload(self):
        return self.slots[self.active]["payload"]
    def _inactive(self):
        return "B" if self.active == "A" else "A"

    def apply_bundle(self, bundle, fail_at=None, allow_downgrade=False):
        ok, reason = verify_bundle(bundle, self.key, expected_device=self.device_id)
        if not ok:
            self.history.append({"event": "rejected", "reason": reason})
            raise OTAError(reason)
        new_version = bundle["manifest"]["version"]
        if not allow_downgrade and parse_version(new_version) <= parse_version(self.active_version):
            self.history.append({"event": "rejected", "reason": f"version {new_version} not newer than {self.active_version}"})
            raise OTAError(f"version {new_version} not newer than active {self.active_version}")
        payload = bytes.fromhex(bundle["payload_hex"])
        slot = self._inactive()
        if fail_at == "write":
            self.slots[slot] = {"version": new_version, "payload": payload[: len(payload) // 2], "state": "corrupt"}
            self.history.append({"event": "power-loss", "slot": slot})
            raise PowerLoss("power lost during slot write (simulated)")
        self.slots[slot] = {"version": new_version, "payload": payload, "state": "pending",
                            "sha256": bundle["manifest"]["sha256"]}
        self.pending = slot
        self.history.append({"event": "written", "slot": slot, "version": new_version})
        return {"status": "written", "slot": slot, "version": new_version}

    def confirm_boot(self, self_test_ok=True):
        if self.pending is None:
            raise OTAError("no pending update to confirm")
        slot = self.pending
        data = self.slots[slot]
        hash_ok = hashlib.sha256(data["payload"]).hexdigest() == data.get("sha256")
        if self_test_ok and hash_ok:
            self.slots[self.active]["state"] = "inactive-valid"  # retained rollback target
            data["state"] = "active"
            self.active = slot
            self.pending = None
            self.history.append({"event": "activated", "version": data["version"]})
            return {"status": "activated", "version": data["version"]}
        data["state"] = "invalid"
        reason = "self-test failed" if not self_test_ok else "slot hash mismatch at boot"
        self.pending = None
        self.history.append({"event": "rolled-back", "reason": reason, "version": self.active_version})
        return {"status": "rolled-back", "version": self.active_version, "reason": reason}

    def update_from_bundle(self, bundle, self_test_ok=True, fail_at=None, allow_downgrade=False):
        """One-shot helper used by FleetManager: apply + confirm, status dict out."""
        try:
            self.apply_bundle(bundle, fail_at=fail_at, allow_downgrade=allow_downgrade)
        except PowerLoss as e:
            return {"status": "power-loss", "version": self.active_version, "reason": str(e)}
        except OTAError as e:
            return {"status": "rejected", "version": self.active_version, "reason": str(e)}
        return self.confirm_boot(self_test_ok=self_test_ok)
