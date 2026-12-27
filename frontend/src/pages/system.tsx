import React,{useState} from 'react';
import {PageProps} from './core'; import {Card,Badge} from '../components/ui'; import {estSFC} from '../lib/sim';
export function Reports(p:PageProps){
  const [kind,setKind]=useState('json');
  const gen=()=>{const report={generated:new Date().toISOString(),mode:'SIMULATED — not a machinery certificate',fleet:p.assets.map(a=>({id:a.id,health:+a.health.toFixed(1),temp_c:+a.temp.toFixed(2),vib_mm_s:+a.vib.toFixed(2),rpm:+a.rpm.toFixed(0),health_pct:+a.health.toFixed(1),alarms:a.alarms,est_sfc_g_per_kwh:+estSFC(a).toFixed(0)})),events:p.events.slice(0,50)};
    const text=kind==='json'?JSON.stringify(report,null,2):`NAUTILUS EDGE — SIMULATED DIAGNOSTIC REPORT\nGenerated ${report.generated}\n\n`+report.fleet.map(a=>`${a.id}  health ${a.health}%  temp ${a.temp_c}C  vib ${a.vib_mm_s}mm/s  estSFC ${a.est_sfc_g_per_kwh}g/kWh  alarms: ${a.alarms.join(',')||'none'}`).join('\n');
    const b=new Blob([text],{type:'text/plain'}); const u=URL.createObjectURL(b); const a=document.createElement('a'); a.href=u; a.download=`nautilus-report.${kind}`; a.click(); URL.revokeObjectURL(u)};
  return <div><h2 className="pageh">Reports & Analytics</h2><p className="sub">Generate a real diagnostic report file from current twin state (JSON or text). Labelled simulated.</p>
  <Card title="Diagnostic report" sub="Downloads from live page state"><div className="rowwrap"><button className={`btn ${kind==='json'?'primary':''}`} onClick={()=>setKind('json')}>JSON</button><button className={`btn ${kind==='txt'?'primary':''}`} onClick={()=>setKind('txt')}>Text</button><button className="btn primary" onClick={gen}>⬇ Generate & download</button></div>
  <table className="tbl"><thead><tr><th>Device</th><th>Health</th><th>Est. SFC labelled</th></tr></thead><tbody>{p.assets.map(a=><tr key={a.id}><td>{a.id}</td><td>{a.health.toFixed(0)}%</td><td>{estSFC(a).toFixed(0)} g/kWh (estimated)</td></tr>)}</tbody></table></Card></div>
}
export function SecurityPage(){
  const [role,setRole]=useState('viewer'); const [act,setAct]=useState('read');
  const ROLES:Record<string,string[]>={admin:['read','write','update','users'],operator:['read','write'],viewer:['read']};
  const allowed=ROLES[role].includes(act);
  return <div><h2 className="pageh">Security Center</h2><p className="sub">Role-based access control demonstrated live in the browser; enforcement code lives in <code>security/security.py</code>. Advisory-only API: there are no machinery-control endpoints to abuse.</p>
  <div className="grid2"><Card title="RBAC checker" sub="Try viewer → update"><label className="flabel">Role<select value={role} onChange={e=>setRole(e.target.value)}><option>admin</option><option>operator</option><option>viewer</option></select></label>
  <label className="flabel">Action<select value={act} onChange={e=>setAct(e.target.value)}><option>read</option><option>write</option><option>update</option><option>users</option></select></label>
  <div className="banner" style={{background:allowed?'var(--okbg)':'var(--badbg)'}}>{allowed?'✓ ALLOWED':'✗ DENIED'} — {role} may {allowed?'':'not '}perform “{act}” (audit-logged in backend security module).</div></Card>
  <Card title="Threat model (summary)" sub="Full model in security/THREAT_MODEL.md"><ul className="clean"><li>Spoofed telemetry → per-device identity + TLS (hardware phase)</li><li>Tampered firmware → signed manifest + secure boot</li><li>Replay → timestamps/nonces</li><li>No secrets in repo — env/secret-manager only</li><li>Rollback via A/B slots</li></ul><Badge tone="warn">SIMULATION CONTROLS — production PKI pending hardware</Badge></Card></div></div>
}
export function SettingsPage(p:PageProps & {thresholds:any;setThresholds:(t:any)=>void;theme:string;toggleTheme:()=>void}){
  const [t,setT]=useState(p.thresholds);
  return <div><h2 className="pageh">Settings</h2><p className="sub">Alarm thresholds apply immediately to the twin health scoring (VIB default 7.1 mm/s ≈ ISO 10816-3 zone C boundary).</p>
  <Card title="Alarm thresholds" sub="Editing changes live alarm behaviour"><label className="flabel">Temperature alarm (°C)<input type="number" value={t.temp} onChange={e=>setT({...t,temp:+e.target.value})}/></label>
  <label className="flabel">Vibration alarm (mm/s RMS)<input type="number" step="0.1" value={t.vib} onChange={e=>setT({...t,vib:+e.target.value})}/></label>
  <button className="btn primary" onClick={()=>p.setThresholds(t)}>Apply thresholds</button></Card>
  <Card title="Appearance" sub="Persisted in this browser"><button className="btn" onClick={p.toggleTheme}>Toggle {p.theme==='dark'?'light':'dark'} theme (now: {p.theme})</button></Card>
  <Card title="Safety posture" sub="Non-negotiable product constraint"><p>Advisory monitoring & diagnostics only. No propulsion, throttle or safety-critical actuation is implemented anywhere in this codebase. Future control requires independent safety engineering and hardware validation.</p></Card></div>
}
export function DocsPage(){
  return <div><h2 className="pageh">Documentation</h2><p className="sub">The repository is the documentation. Key entry points:</p>
  <div className="grid2">{[
    ['README.md','Product intro, architecture diagrams (Mermaid), build/run/test instructions, honest capability matrix.'],
    ['docs/ARCHITECTURE.md','Layered system, firmware, RTOS, gateway, AI pipeline, protocol flows.'],
    ['docs/ACCEPTANCE_REPORT.md','Measured build/test results, known defects, simulated-vs-validated matrix.'],
    ['hardware/docs/','Pin mapping, BOM, power design, bring-up checklist (KiCad gate).'],
    ['security/THREAT_MODEL.md','Threat model, RBAC, signed-OTA design.'],
    ['ai/metrics.json','Measured synthetic-data model metrics + limitations.'],
  ].map(([t,d])=><Card key={t} title={t} sub={d}><p className="mono">nautilus-edge/{t}</p></Card>)}</div></div>
}
