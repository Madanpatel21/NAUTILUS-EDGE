import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from security import authorize, sign_manifest, verify_manifest, device_identity, AuditLog
def test_rbac():
    assert authorize("admin","update") and authorize("operator","write") and not authorize("viewer","update")
def test_signed_manifest():
    m={"device":"ME-01","version":"0.9.0-sim"}; s=sign_manifest(m,b"test-key")
    assert verify_manifest(m,b"test-key",s) and not verify_manifest({**m,"version":"9.9"},b"test-key",s)
def test_identity_and_audit():
    a=device_identity("ME-01",b"k"); b=device_identity("ME-01",b"k"); assert a==b and a["device_id"]=="ME-01"
    log=AuditLog(); log.add("op","read"); assert log.tail()[0]["action"]=="read"
