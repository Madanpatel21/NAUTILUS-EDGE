"""Simulated Linux edge gateway: discovery, buffered polling, SQLite persistence, watchdog, diagnostics.
Runs hardware-independently; on a real gateway the poll source swaps to UART/CAN/Modbus adapters."""
from __future__ import annotations
import contextlib, json, sqlite3, time, threading
from pathlib import Path
class Gateway:
    def __init__(self, db_path=":memory:", twin=None, tracer=None):
        self.db_path=db_path; self.twin=twin; self.tracer=tracer  # duck-typed OTEL tracer (optional)
        self.conn=sqlite3.connect(db_path, check_same_thread=False) if db_path!=":memory:" else sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.execute("CREATE TABLE IF NOT EXISTS telemetry(id INTEGER PRIMARY KEY, ts REAL, device TEXT, payload TEXT)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, ts REAL, device TEXT, event TEXT, detail TEXT)")
        self.conn.commit()
        self.registry=[{"id":"ME-01","type":"STM32 sensor node (simulated)","fw":"fw-core 0.9.0-sim","bus":"CAN FD (virtual)"},
                       {"id":"AUX-MTR-02","type":"ESP32 sensor node (simulated)","fw":"fw-core 0.9.0-sim","bus":"UART (virtual)"},
                       {"id":"GW-EDGE-01","type":"Linux gateway (this process)","fw":"gateway 0.9.0","bus":"MQTT (in-process)"}]
        self.last_kick=time.time(); self.kicks=0; self.alive=True
    def watchdog_kick(self): self.last_kick=time.time(); self.kicks+=1
    def poll_once(self):
        ctx = self.tracer.start_as_current_span("gateway.poll") if self.tracer is not None else contextlib.nullcontext()
        with ctx as sp:
            from nautilus_twin import DigitalTwin
            if self.twin is None: self.twin=DigitalTwin()
            states=self.twin.step_all(1.0); self.watchdog_kick()
            now=time.time()
            for s in states:
                self.conn.execute("INSERT INTO telemetry(ts,device,payload) VALUES(?,?,?)",(now,s["id"],json.dumps(s)))
                for a in s["alarms"]: self.conn.execute("INSERT INTO events(ts,device,event,detail) VALUES(?,?,?,?)",(now,s["id"],a,json.dumps(s)))
            self.conn.commit()
            if sp is not None: sp.set_attribute("gateway.assets", len(states))
            return states
    def run(self, cycles=10, interval=0.2):
        out=[]
        for _ in range(cycles): out.append(self.poll_once()); time.sleep(interval)
        return out
    def stats(self):
        n=self.conn.execute("SELECT COUNT(*) FROM telemetry").fetchone()[0]
        e=self.conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        return {"telemetry_rows":n,"events":e,"watchdog_kicks":self.kicks,"alive":self.alive,"devices":self.registry}
    def recent(self, limit=20):
        rows=self.conn.execute("SELECT ts,device,payload FROM telemetry ORDER BY id DESC LIMIT ?",(limit,)).fetchall()
        return [{"ts":r[0],"device":r[1],"payload":json.loads(r[2])} for r in reversed(rows)]
if __name__=="__main__":
    g=Gateway(); states=g.run(cycles=5,interval=0.05)
    print(json.dumps(g.stats(),indent=2)); print(json.dumps(states[-1][0],indent=2))
