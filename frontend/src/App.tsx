import React,{useEffect,useMemo,useRef,useState} from 'react';
import {makeAssets,stepAsset,Asset,Mode} from './lib/sim';
import {Overview,Monitoring,DigitalTwinPage,PageProps} from './pages/core';
import {Predictive,Analytics,Devices} from './pages/ops';
import {Comms,Firmware,ConsolePage,EventsPage} from './pages/diag';
import {Reports,SecurityPage,SettingsPage,DocsPage} from './pages/system';
import {CircuitPage} from './pages/circuit';
import {BOMPage} from './pages/bom';
const PCB3DPage=React.lazy(()=>import('./pages/pcb3d').then(m=>({default:m.PCB3DPage}))); /* three.js loads only on this page */
const PAGES:[string,string,string][]=[
 ['overview','Executive Overview','◈'],['monitoring','Machinery Monitoring','◎'],['twin','Digital Twin','⬢'],['predictive','Predictive Maintenance','✦'],['analytics','Edge AI Analytics','ϟ'],['devices','Device Management','▣'],['pcb3d','PCB 3D Design','⬡'],['circuit','Circuit Schematic','ϟ'],['bom','Bill of Materials','⧉'],['comms','Communication Diagnostics','⇄'],['firmware','Firmware Management','⎔'],['console','Engineering Console','›_'],['events','Event & Fault History','⚠'],['reports','Reports & Analytics','▤'],['security','Security Center','⬣'],['settings','Settings','⚙'],['docs','Documentation','❏']];
export default function App(){
  const [page,setPage]=useState(()=>location.hash.replace('#','')||'overview');
  const [assets,setAssets]=useState<Asset[]>(()=>makeAssets());
  const [history,setHistory]=useState<Record<string,Asset[]>>({});
  const [events,setEvents]=useState<{ts:string;device:string;event:string}[]>([]);
  const [logs,setLogs]=useState<string[]>([]);
  const [selected,setSelected]=useState('ME-01');
  const [thresholds,setThresholds]=useState({temp:95,vib:7.1});
  const [theme,setTheme]=useState(()=>localStorage.getItem('nau-theme')||'dark');
  const [apiOnline,setApiOnline]=useState(false);
  const assetsRef=useRef(assets); assetsRef.current=assets;
  const thRef=useRef(thresholds); thRef.current=thresholds;
  const seenRef=useRef<Set<string>>(new Set());
  useEffect(()=>{document.documentElement.dataset.theme=theme; localStorage.setItem('nau-theme',theme)},[theme]);
  useEffect(()=>{location.hash=page},[page]);
  useEffect(()=>{fetch('/api/health').then(r=>r.ok?r.json():Promise.reject()).then(()=>setApiOnline(true)).catch(()=>setApiOnline(false))},[]);
  useEffect(()=>{const id=setInterval(()=>{
    const next=assetsRef.current.map(a=>stepAsset(a,thRef.current));
    setAssets(next);
    setHistory(h=>{const n={...h}; next.forEach(a=>{n[a.id]=[...(n[a.id]||[]),a].slice(-90)}); return n});
    next.forEach(a=>a.alarms.forEach(al=>{const key=`${a.id}|${al}|${a.mode}`; if(!seenRef.current.has(key)){seenRef.current.add(key); setEvents(e=>[{ts:new Date().toLocaleTimeString(),device:a.id,event:al},...e].slice(0,200)); setLogs(l=>[...l.slice(-60),`[${a.id}] ${al} temp=${a.temp.toFixed(1)}C vib=${a.vib.toFixed(2)}mm/s health=${a.health.toFixed(0)}%`])}}));
    // clear seen for recovered assets
    next.forEach(a=>{if(!a.alarms.length) seenRef.current.forEach(k=>{if(k.startsWith(a.id+'|')) seenRef.current.delete(k)})});
  },1000); return ()=>clearInterval(id)},[]);
  const setMode=(id:string,m:Mode)=>{setAssets(as=>as.map(a=>a.id===id?{...a,mode:m}:a)); seenRef.current.forEach(k=>{if(k.startsWith(id+'|'))seenRef.current.delete(k)});
    fetch(`/api/twin/inject?device=${id}&mode=${m}`,{method:'POST'}).catch(()=>{})};
  const setRpm=(id:string,v:number)=>setAssets(as=>as.map(a=>a.id===id?{...a,rpmCmd:v}:a));
  const props:PageProps={assets,history,events,thresholds,setMode,setRpm,selected,setSelected,logs,apiOnline};
  const title=PAGES.find(x=>x[0]===page)?.[1]||'Overview';
  return <div className="shell">
    <aside className="side">
      <div className="brand"><div className="logo">◉</div><div><b>NAUTILUS</b><span>EDGE</span><small>Embedded Intelligence Platform</small></div></div>
      <nav aria-label="Primary">{PAGES.map(([id,label,ic])=><button key={id} className={page===id?'nav active':'nav'} onClick={()=>setPage(id)}><i>{ic}</i>{label}</button>)}</nav>
      <div className="sidefoot"><Badge2 ok={apiOnline}/><p>Advisory system · Simulated telemetry · No machinery control</p><button className="btn ghost" onClick={()=>setTheme(theme==='dark'?'light':'dark')}>{theme==='dark'?'☀ Light':'☾ Dark'} theme</button></div>
    </aside>
    <main className="main"><header className="topbar"><div><span className="crumb">NAUTILUS EDGE /</span> <b>{title}</b></div><div className="topright"><span className="livepulse"/> {apiOnline?'API CONNECTED':'LOCAL TWIN (API OFFLINE)'} · SIMULATION</div></header>
    <div className="content">
      {page==='overview'&&<Overview {...props}/>}
      {page==='monitoring'&&<Monitoring {...props}/>}
      {page==='twin'&&<DigitalTwinPage {...props}/>}
      {page==='predictive'&&<Predictive {...props}/>}
      {page==='analytics'&&<Analytics {...props}/>}
      {page==='devices'&&<Devices {...props}/>}
      {page==='comms'&&<Comms/>}
      {page==='pcb3d'&&<React.Suspense fallback={<div className="empty">Loading 3D viewer…</div>}><PCB3DPage/></React.Suspense>}
      {page==='circuit'&&<CircuitPage/>}
      {page==='bom'&&<BOMPage/>}
      {page==='firmware'&&<Firmware/>}
      {page==='console'&&<ConsolePage {...props}/>}
      {page==='events'&&<EventsPage {...props}/>}
      {page==='reports'&&<Reports {...props}/>}
      {page==='security'&&<SecurityPage/>}
      {page==='settings'&&<SettingsPage {...props} thresholds={thresholds} setThresholds={setThresholds} theme={theme} toggleTheme={()=>setTheme(theme==='dark'?'light':'dark')}/>}
      {page==='docs'&&<DocsPage/>}
    </div><footer className="foot">NAUTILUS EDGE v0.9.0-sim · Hardware-independent build · <span>Simulated ≠ physically validated</span></footer></main>
  </div>
}
function Badge2({ok}:{ok:boolean}){return <span className={`badge ${ok?'ok':'warn'}`}>{ok?'● Backend online':'● Local simulation'}</span>}
