"""Modbus RTU/TCP framing (subset: FC03 read holding, FC06 write single) + device simulator."""
from __future__ import annotations
def crc16(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ (0xA001 if crc & 1 else 0)
    return crc
def build_rtu(slave:int, fc:int, addr:int, qty_or_val:int) -> bytes:
    body = bytes([slave, fc, (addr>>8)&0xFF, addr&0xFF, (qty_or_val>>8)&0xFF, qty_or_val&0xFF])
    c = crc16(body); return body + bytes([c&0xFF,(c>>8)&0xFF])
def parse_rtu(frame:bytes):
    if len(frame)<4: raise ValueError("short frame")
    body, got = frame[:-2], frame[-2]|(frame[-1]<<8)
    if crc16(body)!=got: raise ValueError("CRC mismatch")
    return body[0], body[1], body[2:]
class ModbusDevice:
    def __init__(self, slave=1, regs=None): self.slave=slave; self.regs=dict(regs or {})
    def handle(self, frame:bytes)->bytes:
        slave,fc,payload = parse_rtu(frame)
        if slave!=self.slave: raise ValueError("wrong slave")
        if fc==3:
            addr=(payload[0]<<8)|payload[1]; qty=(payload[2]<<8)|payload[3]
            vals=[self.regs.get(addr+i,0) for i in range(qty)]
            resp=bytes([slave,fc,qty*2])+b"".join(v.to_bytes(2,"big") for v in vals)
        elif fc==6:
            addr=(payload[0]<<8)|payload[1]; val=(payload[2]<<8)|payload[3]; self.regs[addr]=val; resp=bytes([slave,fc])+payload
        else: raise ValueError(f"unsupported FC {fc}")
        c=crc16(resp); return resp+bytes([c&0xFF,(c>>8)&0xFF])
def tcp_header(tid:int, pdu:bytes, unit=1)->bytes:
    return tid.to_bytes(2,"big")+b"\x00\x00"+(len(pdu)+1).to_bytes(2,"big")+bytes([unit])+pdu
