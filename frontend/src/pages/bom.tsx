import React, { useMemo, useState } from 'react';
import { BOM_ROWS, BOMRow } from '../lib/bomdata';
import { Badge, Card, Stat } from '../components/ui';

const LAB = 'Lab / one-time';
const CATS = ['All', ...Array.from(new Set(BOM_ROWS.map(r => r.cat)))];
const money = (n: number) => `₹${Math.round(n).toLocaleString('en-IN')}`;
type SortKey = 'ref' | 'line-desc' | 'qty-desc' | 'name';

export function BOMPage() {
  const [q, setQ] = useState('');
  const [cat, setCat] = useState('All');
  const [sort, setSort] = useState<SortKey>('ref');
  const [boards, setBoards] = useState(1);
  const [includeLab, setIncludeLab] = useState(false);
  const [selected, setSelected] = useState<BOMRow>(BOM_ROWS[0]);

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase();
    let rows = BOM_ROWS.filter(r =>
      (includeLab || r.cat !== LAB) &&
      (cat === 'All' || r.cat === cat) &&
      (!needle || `${r.ref} ${r.part} ${r.mpn} ${r.mfr} ${r.spec} ${r.basis} ${r.source}`.toLowerCase().includes(needle)));
    rows = [...rows].sort((a, b) =>
      sort === 'line-desc' ? b.qty * b.unit - a.qty * a.unit :
      sort === 'qty-desc' ? b.qty - a.qty :
      sort === 'name' ? a.part.localeCompare(b.part) : a.ref.localeCompare(b.ref));
    return rows;
  }, [q, cat, sort, includeLab]);

  const unitTotal = BOM_ROWS.filter(r => r.cat !== LAB).reduce((s, r) => s + r.qty * r.unit, 0);
  const labTotal = BOM_ROWS.filter(r => r.cat === LAB).reduce((s, r) => s + r.qty * r.unit, 0);
  const filteredTotal = filtered.reduce((s, r) => s + r.qty * r.unit, 0) * boards;
  const partsTotal = BOM_ROWS.filter(r => r.cat !== LAB).reduce((s, r) => s + r.qty, 0);

  const exportCsv = () => {
    const esc = (v: string | number) => `"${String(v).replace(/"/g, '""')}"`;
    const lines = ['Ref,Qty,Category,Part,Manufacturer,MPN,Package,Key Specification,Unit Est INR,Line Est INR,Price Basis,Source,Status,Alternate,Notes'];
    filtered.forEach(r => lines.push([r.ref, r.qty * boards, r.cat, r.part, r.mfr, r.mpn, r.pkg, r.spec, Math.round(r.unit), Math.round(r.qty * boards * r.unit), r.basis, r.source, r.status, r.alt, r.notes].map(esc).join(',')));
    lines.push(`"Prices checked 2026-12-27 - see Price Basis/Source per line; verify before ordering, boards=${boards}"`);
    const blob = new Blob([lines.join('\n')], { type: 'text/csv' });
    const u = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = u; a.download = 'nautilus-edge-bom.csv'; a.click(); URL.revokeObjectURL(u);
  };

  return <div>
    <h2 className="pageh">Bill of Materials</h2>
    <p className="sub">Prototype node BOM — every line from the schematic/PCB design package, with manufacturer part numbers, alternates, and <b>Indian-market INR pricing with a Price Basis + Source on every row</b>. Single source of truth: <code>scripts/generate_bom.py</code> (regenerates the CSV, Excel and this page's data together).</p>
    <div className="banner warnb">Re-priced <b>line-by-line from Indian listings checked 27 Dec 2026</b> (Robu, KTRON, Mouser/DigiKey/element14 India, LionCircuits, Evelta, Chiptronicx). Lines marked <b>Live IN listing</b> come from an actual seller page found that day; lines marked <b>Estimate</b> had no verified live INR listing and keep a flagged budget allowance — nothing estimate-based is presented as a live price. Caveats (out-of-stock, variant/range differs, stale listing) are spelled out per row in <b>Price Basis/Source</b> — click a row for detail. Prices move: re-verify with the supplier before ordering. Excludes assembly, shipping, taxes and calibration. Verify every MPN against its datasheet and the KiCad footprint before ordering (see <code>hardware/docs/bringup_checklist.md</code>).</div>
    <div className="grid4">
      <Stat label="Per-unit estimate" value={money(unitTotal)} sub="excl. lab items, assembly & shipping" />
      <Stat label="Lab one-time" value={money(labTotal)} sub="dev boards + bench kit, buy once" />
      <Stat label="Parts per node" value={String(partsTotal)} sub={`${BOM_ROWS.filter(r => r.cat !== LAB).length} BOM lines`} />
      <Stat label={`Filtered total ×${boards}`} value={money(filteredTotal)} sub={`${filtered.length} line(s) shown`} tone="ok" />
    </div>
    <div className="toolbar" style={{ flexWrap: 'wrap' }}>
      <input placeholder="Search part / MPN / ref…" value={q} onChange={e => setQ(e.target.value)} aria-label="Search BOM" style={{ minWidth: 260 }} />
      <select value={sort} onChange={e => setSort(e.target.value as SortKey)} aria-label="Sort BOM">
        <option value="ref">Sort: Ref A→Z</option><option value="name">Sort: Part name</option>
        <option value="qty-desc">Sort: Qty ↓</option><option value="line-desc">Sort: Line cost ↓</option>
      </select>
      <label style={{ display: 'flex', gap: 7, alignItems: 'center', color: 'var(--mut)', fontSize: 13 }}>
        <input type="checkbox" checked={includeLab} onChange={e => setIncludeLab(e.target.checked)} /> Include lab items
      </label>
      <span style={{ color: 'var(--mut)', fontSize: 13 }}>Build quantity:</span>
      {[1, 5, 10].map(n => <button key={n} className={`btn ${boards === n ? 'primary' : ''}`} onClick={() => setBoards(n)}>{n} board{n > 1 ? 's' : ''}</button>)}
    </div>
    <div className="rowwrap">
      {CATS.map(c => <button key={c} className={`btn ${cat === c ? 'primary' : ''}`} onClick={() => { setCat(c); if (c === LAB) setIncludeLab(true); }}>{c}</button>)}
    </div>
    <div className="bom-layout">
      <Card title={`BOM — ${filtered.length} line${filtered.length !== 1 ? 's' : ''}`} sub={boards > 1 ? `Quantities/costs scaled ×${boards} (no bulk discounts applied)` : 'Quantities per node (×1)'}
        action={<><button className="btn" onClick={() => window.print()}>⎙ Print</button>{' '}<button className="btn primary" onClick={exportCsv}>⬇ Export CSV</button></>}>
        <div className="bom-tablewrap">
          <table className="tbl bom-tbl">
            <thead><tr><th>Ref</th><th>Part</th><th>MPN</th><th>Qty</th><th>Unit est.</th><th>Line est.</th><th>Price basis</th><th>Status</th></tr></thead>
            <tbody>
              {filtered.map(r => (
                <tr key={r.ref} className={selected.ref === r.ref ? 'selrow' : ''} onClick={() => setSelected(r)} style={{ cursor: 'pointer' }}>
                  <td><b>{r.ref}</b></td><td>{r.part}</td><td className="mono-sm">{r.mpn}</td>
                  <td>{r.qty * boards}</td><td>{money(r.unit)}</td><td><b>{money(r.qty * boards * r.unit)}</b></td>
                  <td style={{ fontSize: 12 }}>{r.basis}</td>
                  <td><Badge tone={r.status.includes('pending') ? 'warn' : r.status.includes('Verify') ? 'warn' : 'ok'}>{r.status}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
          {filtered.length === 0 && <div className="empty">No BOM lines match — clear the search or category filter.</div>}
        </div>
        <p className="sub" style={{ fontSize: 12.5 }}>Also downloadable from the repo: <code>hardware/bom/NAUTILUS_EDGE_BOM.csv</code> · <code>.xlsx</code> (formatted, totals, filters) · generated by <code>scripts/generate_bom.py</code></p>
      </Card>
      <aside>
        <Card title={`${selected.ref} — ${selected.part}`} sub={`${selected.cat} · ${selected.pkg}`}>
          <p className="sub">{selected.spec}</p>
          <table className="tbl"><tbody>
            <tr><td>Manufacturer</td><td>{selected.mfr}</td></tr>
            <tr><td>MPN</td><td className="mono-sm">{selected.mpn}</td></tr>
            <tr><td>Alternate</td><td>{selected.alt || '—'}</td></tr>
            <tr><td>Qty / node</td><td>{selected.qty} (×{boards} = {selected.qty * boards})</td></tr>
            <tr><td>Unit est.</td><td>{money(selected.unit)}</td></tr>
            <tr><td>Line est.</td><td><b>{money(selected.qty * boards * selected.unit)}</b></td></tr>
            <tr><td>Price basis</td><td>{selected.basis}</td></tr>
            <tr><td>Source</td><td>{selected.source}</td></tr>
            <tr><td>Status</td><td>{selected.status}</td></tr>
          </tbody></table>
          {selected.notes && <p className="sub" style={{ marginTop: 10 }}>📝 {selected.notes}</p>}
        </Card>
        <Card title="Cost breakdown" sub="Per unit, by category (excl. lab)">
          <table className="tbl"><tbody>
            {CATS.filter(c => c !== 'All' && c !== LAB).map(c => {
              const v = BOM_ROWS.filter(r => r.cat === c).reduce((s, r) => s + r.qty * r.unit, 0);
              return <tr key={c}><td>{c}</td><td>{money(v)}</td><td style={{ width: '45%' }}><div className="healthbar"><i style={{ width: `${unitTotal ? (v / unitTotal) * 100 : 0}%`, background: 'var(--cyan)' }} /></div></td></tr>;
            })}
            <tr><td><b>Total / unit</b></td><td><b>{money(unitTotal)}</b></td><td /></tr>
          </tbody></table>
        </Card>
      </aside>
    </div>
  </div>;
}
