"""Fleet rollout manager (gateway/cloud side, simulated).

Staged rollout semantics: canary devices update first; the campaign proceeds
to the rest only if every canary activates successfully. A rejected /
rolled-back / power-lost canary halts the campaign (remaining devices are
reported 'skipped', untouched). This mirrors production fleet practice
(canary -> soak -> full rollout) without any network/cloud dependency.
"""
from __future__ import annotations
from .device import DeviceUpdater

class FleetManager:
    def __init__(self):
        self.devices = {}  # device_id -> DeviceUpdater

    def register(self, updater: DeviceUpdater):
        self.devices[updater.device_id] = updater
        return updater

    def rollout(self, bundle, canary=1, self_test_map=None, fail_at_map=None):
        """self_test_map/fail_at_map: optional per-device overrides for simulation
        of mixed outcomes (defaults: self-test passes, no power loss)."""
        self_test_map = self_test_map or {}
        fail_at_map = fail_at_map or {}
        order = sorted(self.devices)
        report, halted = [], False
        for i, dev_id in enumerate(order):
            dev = self.devices[dev_id]
            before = dev.active_version
            if halted:
                report.append({"device": dev_id, "from_version": before,
                               "to_version": before, "status": "skipped"})
                continue
            res = dev.update_from_bundle(
                bundle,
                self_test_ok=self_test_map.get(dev_id, True),
                fail_at=fail_at_map.get(dev_id),
            )
            report.append({"device": dev_id, "from_version": before,
                           "to_version": res.get("version", before), "status": res["status"],
                           "reason": res.get("reason", "")})
            if i < canary and res["status"] != "activated":
                halted = True
        activated = sum(1 for r in report if r["status"] == "activated")
        status = "complete" if activated == len(order) else ("halted-at-canary" if halted else "partial")
        return {"status": status, "canary": canary, "activated": activated,
                "total": len(order), "devices": report}
