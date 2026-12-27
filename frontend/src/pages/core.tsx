import React,{useMemo,useState} from 'react';
import {Asset,Mode,estSFC} from '../lib/sim';
import {Card,Chart,Health,Badge,Stat} from '../components/ui';
export interface PageProps{assets:Asset[];history:Record<string,Asset[]>;events:{ts:string;device:string;event:string}[];thresholds:{temp:number;vib:number};setMode:(id:string,m:Mode)=>void;setRpm:(id:string,v:number)=>void;selected:string;setSelected:(id:string)=>void;logs:string[];apiOnline:boolean}
const sel=(p:PageProps)=>p.assets.find(a=>a.id===p.selected)||p.assets[0];
export function Overview(p:PageProps){
  const fleet=Math.round(p.assets.reduce((s,a)=>s+a.health,0)/p.assets.length);
  const alarms=p.assets.reduce((s,a)=>s+a.alarms.length,0);
  const a=sel(p); const hist=p.history[a.id]||[];
  return <div>
    <div className="hero"><div><Badge tone="cyan">SIMULATED TELEMETRY · ADVISORY ONLY</Badge><h1>Machinery intelligence,<br/>from sensor to decision.</h1><p>NAUTILUS EDGE fuses virtual sensors, firmware health scoring and Edge-AI anomaly outputs into one operational picture for marine engines, motors, pumps and propulsion. No autonomous control — operators stay in command.</p>
    <div className="herochips"><span>⬢ STM32 / ESP32 firmware core</span><span>⬢ Linux gateway</span><span>⬢ CAN · Modbus · MQTT</span><span>⬢ Edge AI</span></div></div>
    <div className="herocard"><span>Fleet health</span><strong>{fleet}%</strong><Health v={fleet}/><small>{alarms} active alarm(s) · {p.assets.filter(x=>x.online).length}/4 assets online</small><small>Backend: {p.apiOnline?'FastAPI connected':'offline — local twin running'}</small></div></div>
    <div className="grid4"><Stat label="Mean temperature" value={`${(p.assets.reduce((s,a)=>s+a.temp,0)/4).toFixed(1)} °C`} sub="ME/AUX/PUMP/PROP mean"/><Stat label="Max vibration" value={`${Math.max(...p.assets.map(a=>a.vib)).toFixed(2)} mm/s`} sub="ISO zone watch ≥ 7.1" tone={Math.max(...p.assets.map(a=>a.vib))>7.1?'bad':''}/><Stat label="Est. fuel flow" value={`${p.assets.reduce((s,a)=>s+a.fuel,0).toFixed(1)} L/h`} sub="twin estimate"/><Stat label="Active alarms" value={String(alarms)} sub="see Event History" tone={alarms?'bad':'ok'}/></div>
    <div className="grid2"><Card title="Live temperature — selected asset" sub={`${a.label} (${a.id}) · ${a.temp.toFixed(1)} °C`}>
      <Chart data={hist.map(h=>h.temp)} label="temperature trend"/>
      <div className="rowwrap">{p.assets.map(x=><button key={x.id} className={x.id===a.id?'btn primary':'btn'} onClick={()=>p.setSelected(x.id)}>{x.id}</button>)}</div></Card>
    <Card title="Asset health" sub="Click an asset for detail"><div className="assetrows">{p.assets.map(x=><button key={x.id} className="assetrow" onClick={()=>p.setSelected(x.id)}><span><b>{x.id}</b> {x.label}</span><Health v={x.health}/><Badge tone={x.alarms.length?'bad':x.online?'ok':'warn'}>{x.alarms[0]||'NORMAL'}</Badge></button>)}</div></Card></div>
  </div>
}
export function Monitoring(p:PageProps){
  const a=sel(p); const hist=p.history[a.id]||[];
  return <div><h2 className="pageh">Machinery Monitoring</h2><p className="sub">Real-time (simulated) telemetry per asset. Inject a fault on the Digital Twin page and watch alarms propagate here.</p>
  <div className="rowwrap">{p.assets.map(x=><button key={x.id} className={x.id===p.selected?'btn primary':'btn'} onClick={()=>p.setSelected(x.id)}>{x.id} · {x.label}</button>)}</div>
  <div className="grid4">{[['Temperature',`${a.temp.toFixed(1)} °C`],['Vibration RMS',`${a.vib.toFixed(2)} mm/s`],['Speed',`${a.rpm.toFixed(0)} RPM`],['Health',`${a.health.toFixed(0)} / 100`]].map(([l,v])=><div key={l} className="stat"><span>{l}</span><strong>{v}</strong></div>)}</div>
  <div className="grid2"><Card title="Temperature trend (°C)" sub={`Alarm threshold ${p.thresholds.temp} °C`}><Chart data={hist.map(h=>h.temp)} color="#fb923c"/></Card>
  <Card title="Vibration trend (mm/s RMS)" sub={`Alarm ≥ ${p.thresholds.vib} mm/s (ISO 10816-3 zone boundary)`}><Chart data={hist.map(h=>h.vib)} color="#f472b6"/></Card>
  <Card title="Electrical & pressure" sub="Current, voltage, pressure, flow"><Chart data={hist.map(h=>h.current)} color="#a78bfa"/><table className="tbl"><tbody>{[['Current',a.current.toFixed(1)+' A'],['Voltage',a.voltage.toFixed(1)+' V'],['Pressure',a.pressure.toFixed(2)+' bar'],['Flow',a.flow.toFixed(1)+' L/min'],['Fuel',a.fuel.toFixed(1)+' L/h'],['Est. SFC',estSFC(a).toFixed(0)+' g/kWh (estimated)'],['Operating hours',String(a.hours)]].map(([k,v])=><tr key={k}><td>{k}</td><td>{v}</td></tr>)}</tbody></table></Card>
  <Card title="Alarms" sub="Current asset">{a.alarms.length?<ul className="clean">{a.alarms.map(x=><li key={x}><Badge tone="bad">{x}</Badge></li>)}</ul>:<div className="empty">No active alarms for {a.id}.</div>}<label className="flabel">RPM command (simulated load)<input type="range" min={600} max={1800} step={10} value={a.rpmCmd} onChange={e=>p.setRpm(a.id,+e.target.value)}/><span>{a.rpmCmd} RPM</span></label></Card></div></div>
}
export function DigitalTwinPage(p:PageProps){
  const [q,setQ]=useState(''); const [sort,setSort]=useState<'health'|'temp'|'vib'>('health');
  const list=useMemo(()=>p.assets.filter(a=>(a.id+a.label+a.kind).toLowerCase().includes(q.toLowerCase())).sort((x,y)=>sort==='health'?x.health-y.health:sort==='temp'?y.temp-x.temp:y.vib-x.vib),[p.assets,q,sort]);
  return <div><h2 className="pageh">Digital Twin</h2><p className="sub">Virtual representations of the vessel machinery. Fault injection is a <b>simulation control</b> — it never commands real equipment.</p>
  <div className="toolbar"><input placeholder="Search assets…" value={q} onChange={e=>setQ(e.target.value)} aria-label="Search assets"/><select value={sort} onChange={e=>setSort(e.target.value as any)} aria-label="Sort assets"><option value="health">Sort: worst health</option><option value="temp">Sort: hottest</option><option value="vib">Sort: vibration</option></select></div>
  <div className="grid2">{list.map(a=><Card key={a.id} title={`${a.id} — ${a.label}`} sub={`${a.kind} · mode: ${a.mode} · ${a.online?'online':'SENSOR OFFLINE'}`} action={<Badge tone={a.alarms.length?'bad':'ok'}>{a.health.toFixed(0)}%</Badge>}>
    <svg viewBox="0 0 320 90" className="diagram" aria-label={`${a.id} diagram`}><rect x="10" y="25" width="300" height="44" rx="10"/><circle cx="70" cy="47" r="16"/><path d="M86 47h60l18-14v28zM164 47h50"/><rect x="214" y="33" width="70" height="28" rx="6"/><text x="18" y="82">{a.rpm.toFixed(0)} RPM · {a.temp.toFixed(0)}°C · {a.vib.toFixed(1)} mm/s</text></svg>
    <div className="rowwrap">{(['normal','degrading','fault','disconnected'] as Mode[]).map(m=><button key={m} className={`btn ${a.mode===m?'primary':''}`} onClick={()=>p.setMode(a.id,m)}>{m}</button>)}</div>
    <small>Wear index {a.wear.toFixed(3)} · Est. SFC {estSFC(a).toFixed(0)} g/kWh (estimated, assumed-rating proxy)</small></Card>)}</div>
  {list.length===0&&<div className="empty">No assets match “{q}”.</div>}</div>
}
