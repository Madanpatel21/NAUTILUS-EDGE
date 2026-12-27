import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest
from nautilus_ota import build_bundle, verify_bundle, DeviceUpdater, FleetManager, OTAError, PowerLoss

KEY = b"nautilus-ota-sim-key-do-not-ship"

def bundle_for(dev="ME-01", ver="1.1.0", payload=b"fw-1.1.0-payload", key=KEY):
    return build_bundle(dev, ver, payload, key, built_at=1700000000)

def test_bundle_verify_roundtrip_and_tamper_detection():
    b = bundle_for()
    assert verify_bundle(b, KEY, expected_device="ME-01") == (True, "ok")
    # tamper payload -> sha256 mismatch
    bad = dict(b); raw = bytearray(bytes.fromhex(b["payload_hex"])); raw[0] ^= 0xFF
    bad["payload_hex"] = bytes(raw).hex()
    ok, reason = verify_bundle(bad, KEY, expected_device="ME-01")
    assert not ok and "sha256" in reason
    # tamper manifest version -> signature mismatch
    bad2 = {"manifest": {**b["manifest"], "version": "9.9.9"}, "payload_hex": b["payload_hex"], "signature": b["signature"]}
    ok2, reason2 = verify_bundle(bad2, KEY, expected_device="ME-01")
    assert not ok2 and "signature" in reason2
    # wrong key / wrong device
    assert not verify_bundle(b, b"wrong-key", expected_device="ME-01")[0]
    assert not verify_bundle(b, KEY, expected_device="AUX-MTR-02")[0]

def test_happy_path_update_swaps_slots():
    dev = DeviceUpdater("ME-01", KEY)
    res = dev.update_from_bundle(bundle_for())
    assert res["status"] == "activated" and res["version"] == "1.1.0"
    assert dev.active == "B" and dev.active_payload == b"fw-1.1.0-payload"
    assert dev.slots["A"]["state"] == "inactive-valid"  # old image retained for rollback

def test_downgrade_and_wrong_device_rejected():
    dev = DeviceUpdater("ME-01", KEY, version="2.0.0")
    with pytest.raises(OTAError): dev.apply_bundle(bundle_for(ver="1.1.0"))
    dev2 = DeviceUpdater("AUX-MTR-02", KEY)
    with pytest.raises(OTAError): dev2.apply_bundle(bundle_for(dev="ME-01"))
    assert dev.active_version == "2.0.0" and dev2.active_version == "1.0.0"

def test_failed_self_test_rolls_back():
    dev = DeviceUpdater("ME-01", KEY)
    dev.apply_bundle(bundle_for())
    res = dev.confirm_boot(self_test_ok=False)
    assert res["status"] == "rolled-back"
    assert dev.active_version == "1.0.0" and dev.active == "A"
    assert dev.slots["B"]["state"] == "invalid"

def test_power_loss_during_write_keeps_old_slot_and_recovers():
    dev = DeviceUpdater("ME-01", KEY)
    res = dev.update_from_bundle(bundle_for(), fail_at="write")
    assert res["status"] == "power-loss"
    assert dev.active_version == "1.0.0" and dev.active == "A"
    assert dev.slots["B"]["state"] == "corrupt"
    # device still boots and accepts a later good bundle (slot reused)
    res2 = dev.update_from_bundle(bundle_for(ver="1.2.0", payload=b"fw-1.2.0"))
    assert res2["status"] == "activated" and dev.active_version == "1.2.0"

def test_fleet_canary_failure_halts_rollout():
    fleet = FleetManager()
    for did in ("ME-01", "AUX-MTR-02", "CW-PUMP-03"):
        fleet.register(DeviceUpdater(did, KEY))
    bundle = build_bundle("*", "1.1.0", b"fleet-fw-1.1.0", KEY)  # fleet image (wildcard device)
    out = fleet.rollout(bundle, canary=1, self_test_map={"AUX-MTR-02": False})
    # sorted order: AUX-MTR-02 is canary and fails self-test -> halted, rest skipped
    assert out["status"] == "halted-at-canary"
    by_id = {d["device"]: d for d in out["devices"]}
    assert by_id["AUX-MTR-02"]["status"] == "rolled-back"
    assert by_id["ME-01"]["status"] == "skipped" and by_id["CW-PUMP-03"]["status"] == "skipped"
    assert fleet.devices["ME-01"].active_version == "1.0.0"

def test_fleet_rollout_complete():
    fleet = FleetManager()
    for did in ("ME-01", "AUX-MTR-02"):
        fleet.register(DeviceUpdater(did, KEY))
    bundle = build_bundle("*", "1.1.0", b"fleet-fw-1.1.0", KEY)
    out = fleet.rollout(bundle, canary=1)
    assert out["status"] == "complete" and out["activated"] == 2
    assert all(d.active_version == "1.1.0" for d in fleet.devices.values())
