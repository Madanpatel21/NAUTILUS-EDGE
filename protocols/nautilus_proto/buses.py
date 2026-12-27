"""CAN arbitration simulator, UART loopback, SPI/I2C emulators, in-process MQTT broker.
SocketCAN note: on Linux, vcan can be used externally (`modprobe vcan; ip link add dev vcan0 type vcan`)
and this simulator's arbitration model mirrors CAN ID-priority behaviour without kernel deps."""
from __future__ import annotations
from dataclasses import dataclass, field
import time
@dataclass
class CanFrame: arb_id:int; data:bytes=b""; extended:bool=False; fd:bool=False
def can_arbitrate(frames):
    """Lowest ID wins (standard CAN). Returns frames in transmission order."""
    return sorted(frames, key=lambda f:(f.arb_id, not f.extended))
class VirtualCanBus:
    def __init__(self): self.queue=[]; self.log=[]
    def send(self,f:CanFrame): self.queue.append(f)
    def step(self):
        sent=can_arbitrate(self.queue); self.queue=[]; self.log.extend(sent); return sent
class UartLoopback:
    def __init__(self, baud=115200): self.baud=baud; self.buf=bytearray(); self.timeouts=0
    def write(self,data:bytes): self.buf.extend(data); return len(data)
    def read(self,n=64):
        if not self.buf: self.timeouts+=1; return b""
        out=bytes(self.buf[:n]); del self.buf[:n]; return out
class SpiDevice:
    def __init__(self): self.regs={}
    def transfer(self, data:bytes)->bytes:  # first byte = register addr
        if not data: return b""
        return bytes([self.regs.get(data[0],0)])+data[1:]
class I2cDevice:
    def __init__(self, addr=0x48): self.addr=addr; self.regs={}
    def write(self, reg:int, val:int): self.regs[reg]=val&0xFF
    def read(self, reg:int)->int: return self.regs.get(reg,0)
    def probe(self)->bool: return 0x03<=self.addr<=0x77
class MqttBrokerSim:
    """In-process pub/sub with retained messages + reconnect backoff helper (no external broker required)."""
    def __init__(self): self.subs={}; self.retained={}
    def subscribe(self, topic, cb):
        self.subs.setdefault(topic,[]).append(cb)
        for t,p in list(self.retained.items()):
            if t==topic or (topic.endswith("/#") and t.startswith(topic[:-2])): cb(t,p)
    def publish(self, topic, payload, retain=False):
        if retain: self.retained[topic]=payload
        for cb in list(self.subs.get(topic,[])): cb(topic,payload)
        # wildcard leaf delivery
        for t,cbs in list(self.subs.items()):
            if t.endswith("/#") and topic.startswith(t[:-2]):
                for cb in cbs: cb(topic,payload)
    @staticmethod
    def backoff(attempt:int, base=0.5, cap=30.0): return min(cap, base*(2**attempt))
