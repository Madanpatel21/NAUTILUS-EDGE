import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nautilus_proto import *
def test_modbus_roundtrip():
    d=ModbusDevice(1,{0:842}); r=d.handle(build_rtu(1,3,0,1)); assert r[3:5]==(842).to_bytes(2,"big")
def test_crc_reject():
    try: parse_rtu(build_rtu(1,3,0,1)[:-1]+b"\x00"); assert False
    except ValueError: pass
def test_can_arbitration():
    assert [f.arb_id for f in can_arbitrate([CanFrame(0x200),CanFrame(0x050)])]==[0x050,0x200]
def test_mqtt_retained():
    b=MqttBrokerSim(); b.publish("nautilus/x",b"hi",retain=True); got=[]; b.subscribe("nautilus/#",lambda t,p:got.append(p)); assert got==[b"hi"]
def test_uart_spi_i2c():
    u=UartLoopback(); u.write(b"AT\n"); assert u.read(3)==b"AT\n"; assert u.read()==b""
    s=SpiDevice(); s.regs[0x10]=0xAB; assert s.transfer(bytes([0x10]))[0]==0xAB
    assert I2cDevice(0x48).probe()
def test_backoff():
    assert MqttBrokerSim.backoff(2,base=0.5)==2.0
