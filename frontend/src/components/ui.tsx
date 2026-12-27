import React from 'react';
export function Badge({tone,children}:{tone?:string;children:React.ReactNode}){return <span className={`badge ${tone||''}`}>{children}</span>}
export function Card({title,sub,children,action}:{title:string;sub?:string;children:React.ReactNode;action?:React.ReactNode}){return <section className="card"><header><div><h3>{title}</h3>{sub&&<p>{sub}</p>}</div>{action}</header>{children}</section>}
export function Chart({data,color='#22d3ee',height=110,label}:{data:number[];color?:string;height?:number;label?:string}){
  if(data.length<2) return <div className="empty">Collecting samples…</div>;
  const w=560,h=height,p=6; const min=Math.min(...data),max=Math.max(...data),rng=(max-min)||1;
  const pts=data.map((v,i)=>`${p+i*(w-2*p)/(data.length-1)},${h-p-((v-min)/rng)*(h-2*p)}`).join(' ');
  return <div><svg viewBox={`0 0 ${w} ${h}`} className="chart" role="img" aria-label={label||'chart'}><polyline fill="none" stroke={color} strokeWidth="2.2" points={pts}/><polyline fill="rgba(34,211,238,0.08)" stroke="none" points={`${p},${h-p} ${pts} ${w-p},${h-p}`}/></svg><div className="chartscale"><span>{min.toFixed(1)}</span><span>{max.toFixed(1)}</span></div></div>
}
export function Health({v}:{v:number}){const c=v>=85?'ok':v>=60?'warn':'bad';return <div className="health"><div className="healthbar"><i className={c} style={{width:`${v}%`}}/></div><b>{v.toFixed(0)}%</b></div>}
export function Stat({label,value,sub,tone}:{label:string;value:string;sub?:string;tone?:string}){return <div className="stat"><span>{label}</span><strong className={tone||''}>{value}</strong>{sub&&<small>{sub}</small>}</div>}
