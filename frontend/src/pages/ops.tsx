import React,{useEffect,useState} from 'react';
import {PageProps} from './core'; import {Card,Chart,Health,Badge} from '../components/ui'; import {estSFC} from '../lib/sim';
const FALLBACK={model:'RandomForest (160 trees, depth 10) — desktop proxy for TinyML/ONNX export',dataset:'synthetic (see dataset.py); NOT real-machinery validated',n:6000,test_n:1800,precision:0.9979,recall:0.9756,f1:0.9866,false_positive_rate:0.0008,confusion:{tp:479,fp:1,tn:1308,fn:12},inference_latency_ms_per_sample_desktop:33.689,isolation_forest_test_anomaly_rate:0.0817};
export function Predictive(p:PageProps){
  const [m,setM]=useState<any>(FALLBACK); const [src,setSrc]=useState('bundled measured run (ai/metrics.json)');
  useEffect(()=>{fetch('/api/ai/metrics').then(r=>r.ok?r.json():Promise.reject()).then(d=>{setM(d);setSrc('FastAPI /api/ai/metrics')}).catch(()=>{})},[]);
  const a=p.assets.find(x=>x.id===p.selected)||p.assets[0];
  const risk=Math.max(0,Math.min(100,(100-a.health)*0.9+(a.mode==='fault'?25:a.mode==='degrading'?12:0)));
  return <div><h2 className="pageh">Predictive Maintenance</h2><p className="sub">Edge-AI anomaly model evaluated on <b>synthetic</b> data. Performance below must never be quoted as real-world accuracy.</p>
  <div className="banner warnb">⚠ Synthetic-data validation only — {m.dataset}. Source: {src}.</div>
  <div className="grid4">{[['Precision',m.precision],['Recall',m.recall],['F1 score',m.f1],['False-positive rate',m.false_positive_rate]].map(([l,v]:any)=><div key={l} className="stat"><span>{l}</span><strong>{Number(v).toFixed(4)}</strong></div>)}</div>
  <div className="grid2"><Card title="Model card" sub={m.model}><table className="tbl"><tbody><tr><td>Train / test</td><td>{m.n} / {m.test_n} samples (70/30 holdout)</td></tr><tr><td>Confusion (TP/FP/TN/FN)</td><td>{m.confusion.tp} / {m.confusion.fp} / {m.confusion.tn} / {m.confusion.fn}</td></tr><tr><td>Desktop inference latency</td><td>{m.inference_latency_ms_per_sample_desktop} ms/sample (measure on MCU after quantization — not yet done)</td></tr><tr><td>IsolationForest anomaly rate</td><td>{(m.isolation_forest_test_anomaly_rate*100).toFixed(1)}% of test set</td></tr></tbody></table></Card>
  <Card title={`Risk estimate — ${a.id}`} sub="Heuristic from twin health + injected mode (advisory)"><div className="bigrisk" style={{color:risk>60?'var(--bad)':risk>35?'var(--warn)':'var(--ok)'}}>{risk.toFixed(0)}%</div><Health v={100-risk}/><button className="btn" onClick={()=>p.setSelected(a.id)}>Inspect {a.id}</button></Card></div>
  <Card title="Health trend" sub="Selected asset health over time"><Chart data={(p.history[a.id]||[]).map(h=>h.health)} color="#4ade80"/></Card></div>
}
export function Analytics(p:PageProps){
  const a=p.assets.find(x=>x.id===p.selected)||p.assets[0]; const h=p.history[a.id]||[];
  const eff=h.map(x=>estSFC(x)); const load=h.map(x=>x.fuel);
  return <div><h2 className="pageh">Efficiency Analytics</h2><p className="sub">Specific fuel consumption is <b>estimated</b> from an assumed 110 kW @ 1800 RPM rating scaled with speed — it is not measured shaft power. Wear-driven degradation should show as rising SFC.</p>
  <div className="rowwrap">{p.assets.map(x=><button key={x.id} className={x.id===a.id?'btn primary':'btn'} onClick={()=>p.setSelected(x.id)}>{x.id}</button>)}</div>
  <div className="grid2"><Card title="Estimated SFC (g/kWh)" sub="Model-derived estimate"><Chart data={eff} color="#fb923c"/></Card><Card title="Fuel flow (L/h)" sub="Twin estimate"><Chart data={load} color="#22d3ee"/></Card></div>
  <Card title="Fleet efficiency snapshot" sub="Estimated values only"><table className="tbl"><thead><tr><th>Asset</th><th>RPM</th><th>Fuel L/h</th><th>Est. SFC g/kWh</th><th>Health</th></tr></thead><tbody>{p.assets.map(x=><tr key={x.id}><td>{x.id}</td><td>{x.rpm.toFixed(0)}</td><td>{x.fuel.toFixed(1)}</td><td>{estSFC(x).toFixed(0)}</td><td>{x.health.toFixed(0)}%</td></tr>)}</tbody></table></Card></div>
}
export function Devices(p:PageProps){
  const rows=[{id:'ME-01',type:'STM32 sensor node (simulated)',fw:'fw-core 0.9.0-sim',bus:'CAN FD (virtual)',owner:'Engine room'}, {id:'AUX-MTR-02',type:'ESP32 sensor node (simulated)',fw:'fw-core 0.9.0-sim',bus:'UART (virtual)',owner:'Aux machinery'}, {id:'GW-EDGE-01',type:'Linux gateway',fw:'gateway 0.9.0',bus:'MQTT topic prefix nautilus/edge',owner:'Network rack'}];
  return <div><h2 className="pageh">Device Management</h2><p className="sub">Registry mirrors <code>gateway/config/gateway.json</code>. Firmware shown is the simulation build — no physical device is registered.</p>
  <Card title="Registered devices" sub="4 twin assets + gateway"><table className="tbl"><thead><tr><th>ID</th><th>Live twin state</th><th>Type</th><th>Firmware</th><th>Bus</th></tr></thead><tbody>
  {rows.map(r=>{const live=p.assets.find(a=>a.id===r.id); return <tr key={r.id}><td><b>{r.id}</b></td><td>{live?<Badge tone={live.online?'ok':'bad'}>{live.online?`ONLINE · ${live.health.toFixed(0)}%`:'OFFLINE'}</Badge>:<Badge>GW</Badge>}</td><td>{r.type}</td><td>{r.fw}</td><td>{r.bus}</td></tr>})}
  {p.assets.filter(a=>!rows.find(r=>r.id===a.id)).map(a=><tr key={a.id}><td><b>{a.id}</b></td><td><Badge tone={a.online?'ok':'bad'}>{a.online?'ONLINE':'OFFLINE'}</Badge></td><td>{a.kind} (twin)</td><td>fw-core 0.9.0-sim</td><td>virtual bus</td></tr>)}
  </tbody></table></Card>
  <Card title="Device identities" sub="Simulated HMAC-derived fingerprints — production uses X.509 in secure element"><p className="mono">ME-01 · AUX-MTR-02 · GW-EDGE-01 — see Security Center to see the signing scheme in code (<code>security/security.py</code>).</p></Card></div>
}
