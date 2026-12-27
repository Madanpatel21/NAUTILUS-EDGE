export type Mode='normal'|'degrading'|'fault'|'disconnected';
export interface Asset{id:string;kind:string;label:string;rpm:number;temp:number;vib:number;pressure:number;current:number;voltage:number;fuel:number;flow:number;hours:number;wear:number;mode:Mode;online:boolean;health:number;alarms:string[];rpmCmd:number}
let seed=42; const rnd=()=>{seed=(seed*1664525+1013904223)>>>0;return seed/4294967296};
const kinds:[string,string,string][]=[['ME-01','marine_engine','Main Engine'],['AUX-MTR-02','motor','Aux Motor'],['CW-PUMP-03','pump','Cooling Water Pump'],['PROP-04','propulsion','Propulsion Train']];
export function makeAssets():Asset[]{return kinds.map(([id,kind,label],i)=>({id,kind,label,rpm:1450,temp:78,vib:2,pressure:6,current:35,voltage:23.5,fuel:14,flow:95,hours:12480+i*310,wear:0.02*i,mode:'normal',online:true,health:98,alarms:[],rpmCmd:1450}))}
export function stepAsset(a:Asset, th:{temp:number;vib:number}):Asset{
  const wear=a.wear+(a.mode==='degrading'?0.0012:a.mode==='fault'?0.012:0);
  const w=Math.min(1,Math.max(0,wear)); const load=Math.min(1.2,Math.max(0,a.rpmCmd/1800)); const n=(x:number)=>(rnd()-0.5)*2*x;
  const online=a.mode!=='disconnected';
  const temp=62+load*28+w*38+n(1.2), vib=Math.max(0.05,1.1+load*1.6+w*w*11+rnd()*0.35);
  const alarms:string[]=[]; if(!online)alarms.push('SENSOR_DISCONNECTED'); if(online&&temp>th.temp)alarms.push('TEMP_HIGH'); if(online&&vib>th.vib)alarms.push('VIB_HIGH');
  let pen=Math.max(0,(temp-78)/4)*3+Math.max(0,(vib-2.2)/0.6)*4+(temp>th.temp?18:0)+(vib>th.vib?22:0);
  const health=online?Math.max(0,Math.min(100,100-pen)):0;
  return {...a,wear:w,online,rpm:a.rpmCmd+n(8),temp,vib,pressure:6.5-load*1.2-w*2+n(0.1),current:8+load*42+w*18+n(0.8),voltage:24-load*1.8-w*2.5+n(0.15),fuel:2+load*load*22+w*6+n(0.3),flow:40+load*80-w*15+n(1.5),alarms,health};
}
export function estSFC(a:Asset){const kw=Math.max(1,110*(a.rpm/1800));return Math.round(a.fuel*840/kw*10)/10}
export async function sha256Hex(s:string){const b=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s));return [...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,'0')).join('')}
