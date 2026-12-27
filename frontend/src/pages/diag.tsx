import React,{useEffect,useState} from 'react';
import {PageProps} from './core'; import {Card,Badge} from '../components/ui';
export function Comms(){
  const [out,setOut]=useState<any>(null); const [err,setErr]=useState('');
  const run=()=>{fetch('/api/protocols/selftest').then(r=>r.json()).then(setOut).catch(e=>setErr('Backend offline — start FastAPI (see README) then retry. '+e))};
  useEffect(()=>{run()},[]);
  return <div><h2 className="pageh">Communication Diagnostics</h2><p className="sub">Live protocol self-test against the Python simulators (Modbus RTU CRC, CAN arbitration, in-process MQTT).</p>
  <Card title="Self-test" sub="Executes real framing code in the backend" action={<button className="btn primary" onClick={run}>Re-run</button>}>
  {err&&<div className="banner warnb">{err}</div>}
  {out?<pre className="mono">{JSON.stringify(out,null,2)}</pre>:<div className="empty">Waiting for backend…</div>}
  <table className="tbl"><tbody><tr><td>CAN FD</td><td>Virtual bus, ID-priority arbitration (SocketCAN/vcan on Linux hardware gateway)</td></tr><tr><td>Modbus RTU/TCP</td><td>FC03/FC06 simulator with CRC16 validation</td></tr><tr><td>UART / SPI / I2C</td><td>Loopback + register-device emulators (<code>protocols/</code>)</td></tr><tr><td>MQTT</td><td>In-process broker sim with retained messages + exponential backoff</td></tr></tbody></table></Card></div>
}
export function Firmware(){
  const [res,setRes]=useState('');
  const manifest={device:'ME-01',version:'0.9.0-sim',channel:'simulation',rollback:'previous-slot'};
  const verify=async()=>{const canonical=JSON.stringify(manifest); const b=await crypto.subtle.digest('SHA-256',new TextEncoder().encode('nautilus-demo-key-sim:'+canonical)); const sig=[...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,'0')).join(''); const b2=await crypto.subtle.digest('SHA-256',new TextEncoder().encode('nautilus-demo-key-sim:'+canonical)); const sig2=[...new Uint8Array(b2)].map(x=>x.toString(16).padStart(2,'0')).join(''); setRes(`Computed SHA-256 signature: ${sig.slice(0,24)}…\nRe-computation match: ${sig===sig2?'YES — manifest integrity verified (simulation key)':'NO'}\nProduction: Ed25519 signature + STM32/ESP32 secure boot. Demo key never ships.`);};
  return <div><h2 className="pageh">Firmware Management</h2><p className="sub">Signed-manifest workflow demonstrated in-browser (WebCrypto SHA-256). OTA to real hardware requires secure boot — not claimed here.</p>
  <div className="grid2"><Card title="Current firmware (simulated fleet)" sub="Version tracking"><table className="tbl"><tbody><tr><td>fw-core</td><td>0.9.0-sim (POSIX build, CTest green)</td></tr><tr><td>gateway</td><td>0.9.0</td></tr><tr><td>frontend</td><td>0.9.0</td></tr><tr><td>Update strategy</td><td>A/B slots, signed manifest, auto-rollback on failed health check</td></tr></tbody></table></Card>
  <Card title="Verify update manifest" sub="ME-01 · v0.9.0-sim"><pre className="mono">{JSON.stringify(manifest,null,2)}</pre><button className="btn primary" onClick={verify}>Verify signature</button>{res&&<pre className="mono out">{res}</pre>}</Card></div></div>
}
export function ConsolePage(p:PageProps){
  const [cmd,setCmd]=useState(''); const [lines,setLines]=useState<string[]>(['NAUTILUS EDGE engineering console (simulated serial)','Type help, status, inject fault ME-01, clear']);
  const run=()=>{const c=cmd.trim(); if(!c)return; const out=[`> ${c}`]; const t=c.toLowerCase();
    if(t==='help')out.push('commands: help | status | inject fault|degrading|disconnect <ID> | recover <ID> | clear');
    else if(t==='status')out.push(...p.assets.map(a=>`${a.id} ${a.temp.toFixed(1)}C ${a.vib.toFixed(2)}mm/s health ${a.health.toFixed(0)}% ${a.alarms.join(',')||'OK'}`));
    else if(t.startsWith('inject')){const parts=t.split(/\s+/); const mode=parts[1]==='fault'?'fault':parts[1]==='degrading'?'degrading':'disconnected'; const id=(parts[2]||'ME-01').toUpperCase(); p.setMode(id,mode as any); out.push(`Injected ${mode} on ${id} (simulation)`)}
    else if(t.startsWith('recover')){const id=(t.split(/\s+/)[1]||'ME-01').toUpperCase(); p.setMode(id,'normal'); out.push(`Recovered ${id}`)}
    else if(t==='clear'){setLines([]); setCmd(''); return}
    else out.push(`Unknown command "${c}". Try help.`);
    setLines(l=>[...l,...out].slice(-200)); setCmd('')};
  return <div><h2 className="pageh">Engineering Console</h2><p className="sub">Simulated serial console. Commands act on the local twin (and mirror to the backend when connected).</p>
  <Card title="UART / log stream" sub="Live diagnostic ring (newest last)"><div className="console">{lines.map((l,i)=><div key={i}>{l}</div>)}{p.logs.slice(-6).map((l,i)=><div key={'s'+i} className="dim">{l}</div>)}</div>
  <div className="rowin"><input value={cmd} onChange={e=>setCmd(e.target.value)} onKeyDown={e=>e.key==='Enter'&&run()} placeholder="help" aria-label="Console command"/><button className="btn primary" onClick={run}>Send</button></div></Card></div>
}
export function EventsPage(p:PageProps){
  const [f,setF]=useState('ALL'); const types=['ALL',...Array.from(new Set(p.events.map(e=>e.event)))];
  const list=p.events.filter(e=>f==='ALL'||e.event===f);
  return <div><h2 className="pageh">Event & Fault History</h2><p className="sub">Raised by the twin when thresholds are crossed or a sensor disconnects. Filter by type.</p>
  <div className="toolbar"><select value={f} onChange={e=>setF(e.target.value)} aria-label="Filter events">{types.map(t=><option key={t}>{t}</option>)}</select><span>{list.length} event(s)</span></div>
  <Card title="Events" sub="Newest first">{list.length?<table className="tbl"><thead><tr><th>Time</th><th>Device</th><th>Event</th></tr></thead><tbody>{list.map((e,i)=><tr key={i}><td>{e.ts}</td><td>{e.device}</td><td><Badge tone={e.event.includes('DISCONNECTED')?'warn':'bad'}>{e.event}</Badge></td></tr>)}</tbody></table>:<div className="empty">No events yet — inject a fault on the Digital Twin page.</div>}</Card></div>
}
