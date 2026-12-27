"""Security simulations: RBAC, audit log, HMAC-signed firmware manifest (SIMULATION — use Ed25519 + secure boot on hardware)."""
from __future__ import annotations
import hashlib, hmac, json, time
ROLES={"admin":{"read","write","update","users"},"operator":{"read","write"},"viewer":{"read"}}
class AuditLog:
    def __init__(self): self.rows=[]
    def add(self,actor,action,result="ok"): self.rows.append({"ts":time.time(),"actor":actor,"action":action,"result":result})
    def tail(self,n=20): return self.rows[-n:]
def authorize(role,action):
    return action in ROLES.get(role,set())
def sign_manifest(manifest:dict, key:bytes)->str:
    payload=json.dumps(manifest,sort_keys=True).encode(); return hmac.new(key,payload,hashlib.sha256).hexdigest()
def verify_manifest(manifest:dict,key:bytes,sig:str)->bool:
    return hmac.compare_digest(sign_manifest(manifest,key),sig)
def device_identity(device_id:str, secret:bytes)->dict:
    """Simulated per-device identity: HMAC-derived token + fingerprint. Hardware: X.509 cert in secure element."""
    tok=hmac.new(secret,device_id.encode(),hashlib.sha256).hexdigest()
    return {"device_id":device_id,"token_fp":hashlib.sha256(tok.encode()).hexdigest()[:16],"scheme":"simulated-HMAC (not production PKI)"}
THREAT_MODEL=[
 "Spoofed telemetry -> per-device identity + TLS on uplink (hardware phase)",
 "Tampered firmware -> signed manifest + secure boot (STM32CubeProgrammer signing / ESP32 secure boot v2)",
 "Rogue gateway commands -> RBAC + advisory-only API (no control endpoints)",
 "Replay -> timestamp + nonce in production protocol; simulated here by audit timestamps",
 "Credential leak -> no secrets in repo; keys via env/secret manager only",
]
