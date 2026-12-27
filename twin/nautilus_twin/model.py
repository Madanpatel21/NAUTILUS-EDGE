"""Digital twin: engines, motors, pumps, propulsion. Advisory only — no control output."""
from __future__ import annotations
import math, random
class Asset:
    def __init__(self, aid:str, kind:str, seed=1):
        self.id=aid; self.kind=kind; self.rng=random.Random(seed)
        self.rpm=1450.0; self.temp=78.0; self.vib=2.0; self.pressure=6.0; self.current=35.0
        self.voltage=23.5; self.fuel=14.0; self.flow=95.0; self.hours=12480; self.wear=0.0
        self.online=True; self.mode="normal"; self.t=0
    def set_mode(self, mode): self.mode=mode; self.online = mode!="disconnected"
    def step(self, dt_s=1.0, rpm_cmd=None):
        self.t+=dt_s
        if rpm_cmd is not None: self.rpm_cmd=rpm_cmd
        elif not hasattr(self,"rpm_cmd"): self.rpm_cmd=self.rpm
        load=max(0.0,min(1.2,self.rpm_cmd/1800.0))
        if self.mode=="degrading": self.wear=min(1.0,self.wear+0.0006*dt_s)
        if self.mode=="fault": self.wear=min(1.0,self.wear+0.008*dt_s)
        if self.mode=="recovering": self.wear=max(0.0,self.wear-0.01*dt_s)
        n=lambda a: self.rng.uniform(-a,a)
        self.rpm=self.rpm_cmd+n(8)
        self.temp=62+load*28+self.wear*38+n(1.2)
        self.vib=max(0.05, 1.1+load*1.6+self.wear**2*11+self.rng.uniform(0,0.35))
        self.pressure=6.5-load*1.2-self.wear*2+n(0.1)
        self.current=8+load*42+self.wear*18+n(0.8)
        self.voltage=24-load*1.8-self.wear*2.5+n(0.15)
        self.fuel=2+load*load*22+self.wear*6+n(0.3)
        self.flow=40+load*80-self.wear*15+n(1.5)
        self.hours=int(12480+self.t//3600)
        return self.state()
    def health(self):
        if not self.online: return 0.0
        zt=max(0.0,(self.temp-78)/4); zv=max(0.0,(self.vib-2.2)/0.6)
        pen=zt*3+zv*4 + (18 if self.temp>95 else 0) + (22 if self.vib>7.1 else 0)
        return max(0.0,min(100.0,100-pen))
    def efficiency(self):
        """ESTIMATED SFC. Shaft power is NOT measured: proxy assumes a 110 kW rating at 1800 RPM,
        scaled ~linearly with speed (engine, not propeller-cube law). Diesel density ~840 g/L.
        Replace with a torque-meter/shaft-power measurement on hardware."""
        kw=max(1.0, 110.0*(self.rpm/1800.0))
        sfv=self.fuel*840.0/kw if kw else 0
        return {"est_kw_proxy":round(kw,2),"est_sfc_g_per_kwh":round(sfv,1),"label":"estimated","proxy_basis":"110 kW @ 1800 RPM assumed rating, linear"}
    def state(self):
        alarms=[]
        if not self.online: alarms.append("SENSOR_DISCONNECTED")
        if self.online and self.temp>95: alarms.append("TEMP_HIGH")
        if self.online and self.vib>7.1: alarms.append("VIB_HIGH")
        return {"id":self.id,"kind":self.kind,"mode":self.mode,"online":self.online,"t":self.t,
          "rpm":round(self.rpm,1),"temperature_c":round(self.temp,2),"vibration_mm_s":round(self.vib,2),
          "pressure_bar":round(self.pressure,2),"current_a":round(self.current,2),"voltage_v":round(self.voltage,2),
          "fuel_lph":round(self.fuel,2),"flow_lpm":round(self.flow,1),"operating_hours":self.hours,
          "wear":round(self.wear,4),"health":round(self.health(),1),"alarms":alarms,"efficiency":self.efficiency()}
class DigitalTwin:
    def __init__(self, seed=42):
        self.assets=[Asset("ME-01","marine_engine",seed), Asset("AUX-MTR-02","motor",seed+1),
                     Asset("CW-PUMP-03","pump",seed+2), Asset("PROP-04","propulsion",seed+3)]
    def by_id(self,aid): return next(a for a in self.assets if a.id==aid)
    def step_all(self,dt=1.0): return [a.step(dt) for a in self.assets]
    def inject(self,aid,mode): self.by_id(aid).set_mode(mode)
