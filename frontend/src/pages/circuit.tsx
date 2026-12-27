import React, { useMemo, useRef, useState } from 'react';
import { COMPS, NETS2, TRUNKS, PIN_LABELS, GROUP_COLOR, GROUP_LABEL, pinByName, routeNet, connectionsOf, netComps, SComp, Group } from '../lib/schematic';
import { Badge, Card } from '../components/ui';

const W = 1460, H = 830;
export function CircuitPage() {
  const [selected, setSelected] = useState<SComp>(COMPS.find(c => c.id === 'mcu')!);
  const [activeNet, setActiveNet] = useState<string | null>(null);
  const [hoverNet, setHoverNet] = useState<string | null>(null);
  const [hidden, setHidden] = useState<Set<Group>>(new Set());
  const [view, setView] = useState({ x: 0, y: 0, w: W });
  const pan = useRef<{ on: boolean; sx: number; sy: number; vx: number; vy: number }>({ on: false, sx: 0, sy: 0, vx: 0, vy: 0 });
  const svgRef = useRef<SVGSVGElement>(null);

  const focusNet = hoverNet || activeNet;
  const litComps = useMemo(() => {
    const s = new Set<string>();
    if (focusNet) netComps(focusNet).forEach(c => s.add(c));
    if (selected) { s.add(selected.id); connectionsOf(selected.id).forEach(c => c.peers.forEach(p => s.add(p))); }
    return s;
  }, [focusNet, selected]);
  const hasFocus = !!focusNet || !!selected;

  const zoom = (f: number) => setView(v => { const w = Math.min(W, Math.max(360, v.w * f)); const cx = v.x + v.w / 2, cy = v.y + (v.w * H / W) / 2; const hh = w * H / W; return { x: Math.max(0, Math.min(W - w, cx - w / 2)), y: Math.max(0, Math.min(H - hh, cy - hh / 2)), w }; });
  const onWheel = (e: React.WheelEvent) => { e.preventDefault(); zoom(e.deltaY > 0 ? 1.15 : 0.87); };
  const onDown = (e: React.PointerEvent) => { if ((e.target as Element).tagName === 'rect' || (e.target as Element).tagName === 'svg') { pan.current = { on: true, sx: e.clientX, sy: e.clientY, vx: view.x, vy: view.y }; (e.currentTarget as Element).setPointerCapture(e.pointerId); } };
  const onMove = (e: React.PointerEvent) => { if (!pan.current.on || !svgRef.current) return; const r = svgRef.current.getBoundingClientRect(); const k = view.w / r.width; setView(v => ({ ...v, x: Math.max(0, Math.min(W - v.w, pan.current.vx - (e.clientX - pan.current.sx) * k)), y: Math.max(0, Math.min(H - v.w * H / W, pan.current.vy - (e.clientY - pan.current.sy) * k)) })); };
  const onUp = () => { pan.current.on = false; };

  const toggleGroup = (g: Group) => setHidden(prev => { const n = new Set(prev); n.has(g) ? n.delete(g) : n.add(g); return n; });
  const compOpacity = (c: SComp) => hidden.has(c.group) ? 0.07 : (focusNet ? (litComps.has(c.id) ? 1 : 0.18) : (!selected || litComps.has(c.id) ? 1 : 0.72));
  const netOpacity = (netId: string, group?: Group) => {
    if (group && hidden.has(group)) return 0.05;
    if (focusNet) return netId === focusNet ? 1 : 0.12;
    if (selected) return connectionsOf(selected.id).some(c => c.netId === netId) ? 1 : 0.55;
    return 0.92;
  };
  const netWidth = (netId: string) => (focusNet === netId || (selected && connectionsOf(selected.id).some(c => c.netId === netId) && !focusNet) ? 3.4 : 1.8);
  const conns = connectionsOf(selected.id);
  const refOf = (id: string) => COMPS.find(c => c.id === id)?.ref || id;

  return <div>
    <h2 className="pageh">Circuit Schematic</h2>
    <p className="sub">Interactive schematic of the NAUTILUS EDGE node — click a block to trace its connections, hover any net to light up everything on it. Unconnected crossings have no dot, per schematic convention.</p>
    <div className="banner warnb">Concept schematic generated from the draft BOM/pin-map in <code>hardware/</code> — for design review only. Not a fabrication netlist: the KiCad ERC/DRC gate still applies before any PCB is made.</div>
    <div className="toolbar" style={{ flexWrap: 'wrap' }}>
      {(Object.keys(GROUP_LABEL) as Group[]).map(g => (
        <button key={g} className={`btn ${!hidden.has(g) ? 'primary' : ''}`} onClick={() => toggleGroup(g)}><span className="dot" style={{ background: GROUP_COLOR[g] }} />{GROUP_LABEL[g]}</button>
      ))}
      <span style={{ width: 12 }} />
      <button className="btn" onClick={() => zoom(0.75)}>＋ Zoom in</button>
      <button className="btn" onClick={() => zoom(1.33)}>－ Zoom out</button>
      <button className="btn" onClick={() => setView({ x: 0, y: 0, w: W })}>Fit</button>
      <span style={{ width: 8 }} />
      <button className="btn" onClick={() => setView({ x: 0, y: 30, w: 780 })}>Power view</button>
      <button className="btn" onClick={() => setView({ x: 280, y: 190, w: 780 })}>Core view</button>
      <button className="btn" onClick={() => setView({ x: 650, y: 280, w: 790 })}>Comms view</button>
      <button className="btn" onClick={() => setView({ x: 10, y: 300, w: 1010 })}>Sensors view</button>
      <button className="btn" onClick={() => { setActiveNet(null); setSelected(COMPS[0]); }}>Reset</button>
      <span className="sub" style={{ margin: 0 }}>Drag background to pan · scroll to zoom</span>
    </div>
    <div className="pcb-layout">
      <div className="schem-wrap">
        <svg ref={svgRef} viewBox={`${view.x} ${view.y} ${view.w} ${view.w * H / W}`} className="schem" onWheel={onWheel} onPointerDown={onDown} onPointerMove={onMove} onPointerUp={onUp} role="img" aria-label="NAUTILUS EDGE circuit schematic">
          <defs>
            <pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="rgba(148,176,205,0.10)" strokeWidth="0.7" /></pattern>
          </defs>
          <rect x={0} y={0} width={W} height={H} fill="url(#grid)" />
          {/* nets: trunks first */}
          {TRUNKS.map(t => (
            <g key={t.id} opacity={netOpacity(t.id)} style={{ cursor: 'pointer' }} onMouseEnter={() => setHoverNet(t.id)} onMouseLeave={() => setHoverNet(null)} onClick={() => setActiveNet(activeNet === t.id ? null : t.id)}>
              <polyline points={t.points.map(p => p.join(',')).join(' ')} fill="none" stroke={t.color} strokeWidth={netWidth(t.id)} strokeLinejoin="round" />
              {t.taps.map((tap, i) => { const P0 = pinByName(tap.pin[0], tap.pin[1]); return <line key={i} x1={P0.x} y1={P0.y} x2={tap.to[0]} y2={tap.to[1]} stroke={t.color} strokeWidth={netWidth(t.id)} />; })}
              {t.dots.map((d, i) => <circle key={i} cx={d[0]} cy={d[1]} r={4} fill={t.color} />)}
              <text x={t.points[0][0] + 4} y={t.points[0][1] - 8} className="sch-netlabel" fill={t.color}>{t.label}</text>
            </g>
          ))}
          {/* 2-pin nets */}
          {NETS2.map(n => {
            const pts = routeNet(n);
            return <g key={n.id} opacity={netOpacity(n.id)} style={{ cursor: 'pointer' }} onMouseEnter={() => setHoverNet(n.id)} onMouseLeave={() => setHoverNet(null)} onClick={() => setActiveNet(activeNet === n.id ? null : n.id)}>
              <polyline points={pts.map(p => p.join(',')).join(' ')} fill="none" stroke={n.color} strokeWidth={netWidth(n.id)} strokeLinejoin="round" />
              <text x={pts[Math.floor(pts.length / 2)][0] + 5} y={pts[Math.floor(pts.length / 2)][1] - 5} className="sch-netlabel" fill={n.color}>{n.label}</text>
            </g>;
          })}
          {/* pin labels (net stubs) */}
          {(() => { let jgIdx = 0; return PIN_LABELS.map((l, i) => {
            const P0 = pinByName(l.pin[0], l.pin[1]); const col = l.color || '#7d8aa0';
            const stagger = l.pin[0] === 'jgpio' ? (jgIdx++ % 3) * 17 : 0;
            const ex = P0.x + P0.dir[0] * (24 + stagger), ey = P0.y + P0.dir[1] * (24 + stagger);
            const wdt = l.text.length * 6.6 + 14;
            const isLit = focusNet === ('lbl:' + l.text);
            return <g key={i} opacity={isLit || !focusNet ? 1 : 0.25} style={{ cursor: 'pointer' }} onMouseEnter={() => setHoverNet('lbl:' + l.text)} onMouseLeave={() => setHoverNet(null)} onClick={() => setActiveNet('lbl:' + l.text)}>
              <line x1={P0.x} y1={P0.y} x2={ex} y2={ey} stroke={col} strokeWidth={1.8} />
              <rect x={ex - wdt / 2} y={ey - 10} width={wdt} height={20} rx={5} fill="#0a1220" stroke={col} strokeWidth={1} />
              <text x={ex} y={ey + 3.5} textAnchor="middle" className="sch-tag" fill={col}>{l.text}</text>
            </g>;
          }); })()}
          {/* components */}
          {COMPS.map(c => (
            <g key={c.id} opacity={compOpacity(c)} style={{ cursor: 'pointer' }} onClick={() => { setSelected(c); setActiveNet(null); }}>
              <rect x={c.x} y={c.y} width={c.w} height={c.h} rx={7} fill="#0e1728" stroke={selected.id === c.id ? '#22d3ee' : GROUP_COLOR[c.group]} strokeWidth={selected.id === c.id ? 2.6 : 1.5} />
              <text x={c.x + 10} y={c.y + 20} className="sch-ref" fill={GROUP_COLOR[c.group]}>{c.ref}</text>
              <text x={c.x + 10} y={c.y + 37} className="sch-name">{c.name}</text>
              {c.symbol === 'fuse' && <path d={`M ${c.x + 10} ${c.y + c.h / 2} q 7 -9 14 0 q 7 9 14 0 q 7 -9 13 0`} fill="none" stroke="#e6eef8" strokeWidth={1.8} />}
              {c.symbol === 'diode' && <g><path d={`M ${c.x + c.w / 2 - 10} ${c.y + 24} L ${c.x + c.w / 2 + 10} ${c.y + 24} L ${c.x + c.w / 2} ${c.y + 42} Z`} fill="none" stroke="#e6eef8" strokeWidth={1.6} /><line x1={c.x + 8} y1={c.y + 24} x2={c.x + c.w - 8} y2={c.y + 24} stroke="#e6eef8" strokeWidth={1.6} /></g>}
              {c.symbol === 'crystal' && <rect x={c.x + 14} y={c.y + 12} width={c.w - 28} height={13} rx={6} fill="none" stroke="#e6eef8" strokeWidth={1.6} />}
              {c.symbol === 'antenna' && <g stroke="#e6eef8" fill="none" strokeWidth={1.6}><path d={`M ${c.x + 90} ${c.y - 6} a 10 10 0 0 1 20 0`} /><path d={`M ${c.x + 84} ${c.y - 13} a 17 17 0 0 1 32 0`} /></g>}
              {c.symbol === 'led' && <g><circle cx={c.x + 35} cy={c.y + 48} r={6} fill="none" stroke="#4ade80" strokeWidth={1.6} /><circle cx={c.x + 95} cy={c.y + 48} r={6} fill="none" stroke="#fbbf24" strokeWidth={1.6} /><circle cx={c.x + 155} cy={c.y + 48} r={6} fill="none" stroke="#f87171" strokeWidth={1.6} /></g>}
              {c.symbol === 'shunt' && <text x={c.x + c.w / 2} y={c.y + 38} textAnchor="middle" className="sch-name">mΩ</text>}
              {c.pins.map(p => {
                const P0 = pinByName(c.id, p.n);
                const tx = P0.x + P0.dir[0] * 13, ty = P0.y + P0.dir[1] * 13;
                const anchor = p.side === 'l' ? 'end' : p.side === 'r' ? 'start' : 'middle';
                const dy = p.side === 't' ? -5 : p.side === 'b' ? 14 : 3.5;
                return <g key={p.n + p.side}>
                  <line x1={P0.x} y1={P0.y} x2={P0.x + P0.dir[0] * 8} y2={P0.y + P0.dir[1] * 8} stroke="#cbd5e1" strokeWidth={2} />
                  <text x={tx} y={P0.y + (p.side === 'l' || p.side === 'r' ? dy : p.side === 't' ? -6 : 13)} textAnchor={anchor} className="sch-pin">{p.n === 'GND' && p.side === 'l' ? '' : p.n}</text>
                </g>;
              })}
            </g>
          ))}
          <text x={28} y={H - 14} className="sch-title">NAUTILUS EDGE · NODE SCHEMATIC · REV SIM-A · CONCEPT — SEE KIcad GATE BEFORE FABRICATION</text>
        </svg>
      </div>
      <aside className="pcb-side">
        <Card title="Blocks" sub="Click to inspect · colour = section">
          <div className="pcb-list" style={{ maxHeight: 330 }}>
            {COMPS.map(c => (
              <button key={c.id} className={`pcb-item ${selected.id === c.id ? 'sel' : ''}`} onClick={() => { setSelected(c); setActiveNet(null); }}>
                <span className="dot" style={{ background: GROUP_COLOR[c.group] }} /><b>{c.ref}</b><span>{c.name}</span>
              </button>
            ))}
          </div>
        </Card>
        <Card title={`${selected.ref} — ${selected.name}`} sub={`${GROUP_LABEL[selected.group]} section`}>
          <Badge tone="cyan">{GROUP_LABEL[selected.group]}</Badge>
          <p className="sub" style={{ marginTop: 10 }}>{selected.desc}</p>
          <ul className="clean">{selected.specs.map(s => <li key={s}>▸ {s}</li>)}</ul>
          <h4 style={{ margin: '14px 0 6px' }}>Connections</h4>
          {conns.length ? <div className="rowwrap">{conns.map((c, i) => (
            <button key={i} className={`btn ${activeNet === c.netId ? 'primary' : ''}`} style={{ borderColor: c.color }} onClick={() => setActiveNet(activeNet === c.netId ? null : c.netId)} title={c.peers.map(refOf).join(', ')}>
              <span className="dot" style={{ background: c.color }} />{c.label}{c.peers.length ? ` ⇄ ${c.peers.map(refOf).join(', ')}` : ''}
            </button>
          ))}</div> : <p className="sub">No nets.</p>}
          {activeNet && <button className="btn" onClick={() => setActiveNet(null)}>Clear net highlight</button>}
        </Card>
        <Card title="How to read" sub="Schematic conventions used here">
          <ul className="clean">
            <li>▸ Solid dot = junction (connected) · crossing without dot = not connected</li>
            <li>▸ Pill tags (e.g. <b style={{ color: '#fb7185' }}>+3.3V</b>, GND) are net labels — same name = same net</li>
            <li>▸ Hover/click any wire to highlight the whole net</li>
            <li>▸ Colours: <span style={{ color: '#fb923c' }}>power</span> · <span style={{ color: '#a78bfa' }}>comms</span> · <span style={{ color: '#4ade80' }}>sensors</span> · <span style={{ color: '#f472b6' }}>debug</span> · <span style={{ color: '#22d3ee' }}>control</span></li>
          </ul>
        </Card>
      </aside>
    </div>
  </div>;
}
