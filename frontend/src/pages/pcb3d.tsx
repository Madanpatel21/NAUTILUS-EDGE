import React, { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { buildPCB, PART_INFO, GROUP_META, EXPLODE_OFFSET, PartInfo } from '../lib/pcbModel';
import { Badge, Card } from '../components/ui';

interface Spherical { r: number; theta: number; phi: number }
const VIEWS: Record<string, Spherical> = {
  Isometric: { r: 148, theta: 0.75, phi: 1.02 }, Top: { r: 165, theta: 0, phi: 0.12 },
  Front: { r: 155, theta: 0, phi: 1.45 }, Bottom: { r: 165, theta: 0.75, phi: 2.85 }, 'End-on': { r: 150, theta: Math.PI / 2, phi: 1.2 },
};

const SHORT_LABELS: Record<string,string> = { mcu:'U1 · STM32', esp32:'U2 · ESP32', cantrx:'U3 · CAN FD', rs485:'U4 · RS-485', cp2102:'U8 · USB-UART', powerin:'J1 · 24V IN', dcdc:'U9 · DC-DC', ldo:'U10 · LDO', ina226:'U6 · INA226', shunt:'R-SHUNT', tmp117:'U5 · TMP117', adxl:'U7 · ADXL345', gpio:'J-GPIO', buzzer:'BZ1 · Buzzer' };
export function PCB3DPage() {
  const mountRef = useRef<HTMLDivElement>(null);
  const labelRefs = useRef<(HTMLButtonElement | null)[]>([]);
  const [selected, setSelected] = useState<PartInfo>(PART_INFO[0]);
  const [auto, setAuto] = useState(false);
  const [labels, setLabels] = useState(true);
  const [xray, setXray] = useState(false);
  const [explode, setExplode] = useState(0);
  const [groupFilter, setGroupFilter] = useState<string>('all');

  const sph = useRef<Spherical>({ ...VIEWS.Isometric });
  const goal = useRef<Spherical>({ ...VIEWS.Isometric });
  const focusGoal = useRef(new THREE.Vector3(0, 0, 0));
  const focusCur = useRef(new THREE.Vector3(0, 0, 0));
  const drag = useRef<{ on: boolean; x: number; y: number; moved: number }>({ on: false, x: 0, y: 0, moved: 0 });
  const stateRef = useRef({ auto, labels, xray, explode: 0, selected: 'mcu' });
  stateRef.current = { auto, labels, xray, explode, selected: selected.id };
  const apiRef = useRef<{ setView: (v: Spherical) => void; focusPart: (id: string) => void } | null>(null);

  const visibleParts = useMemo(() => PART_INFO.filter(p => groupFilter === 'all' || p.group === groupFilter), [groupFilter]);

  useEffect(() => {
    const mount = mountRef.current; if (!mount) return;
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.08;
    mount.appendChild(renderer.domElement);
    renderer.domElement.style.display = 'block'; renderer.domElement.style.touchAction = 'none'; renderer.domElement.style.cursor = 'grab';
    const scene = new THREE.Scene();
    try { const pmrem = new THREE.PMREMGenerator(renderer); scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.05).texture; } catch { /* metals still lit by lights */ }
    const camera = new THREE.PerspectiveCamera(42, 1, 1, 2000);
    scene.add(new THREE.HemisphereLight(0xdfeaff, 0x16202e, 0.85));
    const key = new THREE.DirectionalLight(0xffffff, 2.4); key.position.set(70, 110, 50); key.castShadow = true;
    key.shadow.mapSize.set(2048, 2048); key.shadow.camera.left = -95; key.shadow.camera.right = 95; key.shadow.camera.top = 95; key.shadow.camera.bottom = -95; key.shadow.camera.far = 320;
    scene.add(key);
    const fill = new THREE.DirectionalLight(0x7dd3fc, 0.55); fill.position.set(-80, 35, -70); scene.add(fill);
    const shadowPlane = new THREE.Mesh(new THREE.CircleGeometry(150, 48), new THREE.ShadowMaterial({ opacity: 0.32 }));
    shadowPlane.rotation.x = -Math.PI / 2; shadowPlane.position.y = -18; shadowPlane.receiveShadow = true; scene.add(shadowPlane);
    const grid = new THREE.GridHelper(320, 32, 0x164e63, 0x0e2a3d); grid.position.y = -17.9; (grid.material as THREE.Material).transparent = true; (grid.material as THREE.Material).opacity = 0.35; scene.add(grid);

    const model = buildPCB(); scene.add(model.root);
    const baseY = new Map<string, number>(); model.parts.forEach((g, id) => baseY.set(id, g.position.y));

    const highlight = (id: string) => {
      model.parts.forEach((g, pid) => g.traverse(o => {
        const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | THREE.Material[];
        const apply = (mm: THREE.MeshStandardMaterial) => { if (mm && 'emissive' in mm) { if (pid === id) { mm.emissive.set('#22d3ee'); mm.emissiveIntensity = 0.16; } else { mm.emissiveIntensity = 0; } } };
        if (Array.isArray(m)) m.forEach(x => apply(x as THREE.MeshStandardMaterial)); else if (m) apply(m as THREE.MeshStandardMaterial);
      }));
      // LEDs use emissive for their glow — restore blink intensity after (handled in loop for blink mats)
    };
    apiRef.current = {
      setView: v => { goal.current = { ...v }; },
      focusPart: id => { const p = PART_INFO.find(x => x.id === id); if (p) focusGoal.current.set(p.x, 2, p.z); },
    };

    const el = renderer.domElement;
    const onDown = (e: PointerEvent) => { drag.current = { on: true, x: e.clientX, y: e.clientY, moved: 0 }; el.setPointerCapture(e.pointerId); el.style.cursor = 'grabbing'; };
    const onMove = (e: PointerEvent) => {
      if (!drag.current.on) return;
      const dx = e.clientX - drag.current.x, dy = e.clientY - drag.current.y; drag.current.x = e.clientX; drag.current.y = e.clientY;
      drag.current.moved += Math.abs(dx) + Math.abs(dy);
      goal.current.theta -= dx * 0.0055; goal.current.phi = Math.min(2.95, Math.max(0.08, goal.current.phi - dy * 0.0055));
      sph.current = { ...goal.current };
    };
    const ray = new THREE.Raycaster();
    const onUp = (e: PointerEvent) => {
      el.style.cursor = 'grab';
      if (drag.current.on && drag.current.moved < 6) {
        const rect = el.getBoundingClientRect();
        const nd = new THREE.Vector2(((e.clientX - rect.left) / rect.width) * 2 - 1, -((e.clientY - rect.top) / rect.height) * 2 + 1);
        ray.setFromCamera(nd, camera);
        const hits = ray.intersectObjects(model.root.children, true);
        for (const hit of hits) {
          let o: THREE.Object3D | null = hit.object;
          while (o && !o.userData.partId) o = o.parent;
          const pid = hit.object.userData.partId || o?.userData.partId;
          const info = PART_INFO.find(p => p.id === pid);
          if (info) { setSelected(info); focusGoal.current.set(info.x, 2, info.z); break; }
        }
      }
      drag.current.on = false;
    };
    const onWheel = (e: WheelEvent) => { e.preventDefault(); goal.current.r = Math.min(380, Math.max(65, goal.current.r * Math.exp(e.deltaY * 0.0011))); };
    el.addEventListener('pointerdown', onDown); el.addEventListener('pointermove', onMove); el.addEventListener('pointerup', onUp); el.addEventListener('wheel', onWheel, { passive: false });

    const resize = () => { const w = mount.clientWidth, h = mount.clientHeight; if (!w || !h) return; renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); };
    resize();
    const ro = new ResizeObserver(resize); ro.observe(mount);

    let raf = 0; let prevExplode = -1; let prevXray: boolean | null = null; let prevSelected = '';
    const loop = (t: number) => {
      raf = requestAnimationFrame(loop);
      const st = stateRef.current;
      if (st.auto && !drag.current.on) goal.current.theta += 0.0038;
      sph.current.r += (goal.current.r - sph.current.r) * 0.09;
      sph.current.theta += (goal.current.theta - sph.current.theta) * 0.12;
      sph.current.phi += (goal.current.phi - sph.current.phi) * 0.12;
      focusCur.current.lerp(focusGoal.current, 0.08);
      const { r, theta, phi } = sph.current;
      camera.position.set(
        focusCur.current.x + r * Math.sin(phi) * Math.sin(theta),
        focusCur.current.y + r * Math.cos(phi),
        focusCur.current.z + r * Math.sin(phi) * Math.cos(theta));
      camera.lookAt(focusCur.current);
      // explode easing
      if (Math.abs(st.explode - prevExplode) > 0.0001 || prevExplode < 0) {
        model.parts.forEach((g, id) => { const off = EXPLODE_OFFSET[id] || 10; g.position.y = (baseY.get(id) || 0.8) + off * st.explode; });
        prevExplode = st.explode;
      }
      if (st.xray !== prevXray) { model.ghost.forEach(m => { m.transparent = st.xray; m.opacity = st.xray ? 0.16 : 1; m.depthWrite = !st.xray; }); prevXray = st.xray; }
      if (st.selected !== prevSelected) { highlight(st.selected); prevSelected = st.selected; }
      model.blink.forEach(m => { m.emissiveIntensity = 1.5 + Math.sin(t * 0.006) * 1.1; });
      renderer.render(scene, camera);
      // project labels
      const w = mount.clientWidth, h = mount.clientHeight; const v = new THREE.Vector3();
      PART_INFO.forEach((p, i) => {
        const lab = labelRefs.current[i]; if (!lab) return;
        if (!st.labels) { lab.style.opacity = '0'; lab.style.pointerEvents = 'none'; return; }
        const g = model.parts.get(p.id); if (!g) return;
        v.setFromMatrixPosition(g.matrixWorld); v.y += 8 + ((i * 37) % 4) * 3.2 + (EXPLODE_OFFSET[p.id] || 8) * st.explode;
        const dist = camera.position.distanceTo(v); v.project(camera);
        const behind = v.z > 1 || v.z < -1;
        lab.style.opacity = behind ? '0' : '1'; lab.style.pointerEvents = behind ? 'none' : 'auto';
        const lx = Math.min(w - 56, Math.max(56, (v.x * 0.5 + 0.5) * w)); const ly = Math.min(h - 22, Math.max(20, (-v.y * 0.5 + 0.5) * h));
        lab.style.transform = `translate(-50%,-100%) translate(${lx}px, ${ly}px)`;
        lab.style.zIndex = String(Math.round(1000 - dist));
      });
    };
    raf = requestAnimationFrame(loop);
    return () => {
      cancelAnimationFrame(raf); ro.disconnect();
      el.removeEventListener('pointerdown', onDown); el.removeEventListener('pointermove', onMove); el.removeEventListener('pointerup', onUp); el.removeEventListener('wheel', onWheel);
      renderer.dispose(); mount.removeChild(el);
      scene.traverse(o => { const m = o as THREE.Mesh; m.geometry?.dispose?.(); });
    };
  }, []);

  const pick = (p: PartInfo) => { setSelected(p); apiRef.current?.focusPart(p.id); };
  const resetFocus = () => { focusGoal.current.set(0, 0, 0); };

  return <div>
    <h2 className="pageh">PCB 3D Design</h2>
    <p className="sub">Interactive 3D board built from the NAUTILUS EDGE draft BOM and pin mapping — drag to orbit, scroll to zoom, click any component. Exploded view lifts parts off the board by section.</p>
    <div className="banner warnb">Concept visualization — representative geometry from <code>hardware/bom/prototype_bom.csv</code> + <code>hardware/docs/pin_mapping.md</code>. This is <b>not</b> a validated KiCad layout; do not fabricate from this model. Layout requires ERC/DRC review (see <code>hardware/kicad/README.md</code>).</div>
    <div className="toolbar pcb-tools">
      {Object.keys(VIEWS).map(v => <button key={v} className="btn" onClick={() => apiRef.current?.setView(VIEWS[v])}>{v}</button>)}
      <button className={`btn ${auto ? 'primary' : ''}`} onClick={() => setAuto(!auto)}>⟳ Auto-rotate</button>
      <button className={`btn ${labels ? 'primary' : ''}`} onClick={() => setLabels(!labels)}>Labels</button>
      <button className={`btn ${xray ? 'primary' : ''}`} onClick={() => setXray(!xray)}>X-ray board</button>
      <button className="btn" onClick={resetFocus}>⌂ Reset focus</button>
      <label className="explode-ctl">Exploded view<input type="range" min={0} max={1} step={0.01} value={explode} onChange={e => setExplode(+e.target.value)} aria-label="Exploded view" /><span>{Math.round(explode * 100)}%</span></label>
    </div>
    <div className="pcb-layout">
      <div className="pcb-viewer" ref={mountRef} aria-label="Interactive 3D PCB viewer">
        {PART_INFO.map((p, i) => (
          <button key={p.id} ref={el => { labelRefs.current[i] = el; }} className={`pcb-label ${selected.id === p.id ? 'sel' : ''}`}
            style={{ borderColor: GROUP_META[p.group].color }} onClick={() => pick(p)}>{SHORT_LABELS[p.id] || p.name}</button>
        ))}
        <div className="pcb-hint">Drag to orbit · Scroll to zoom · Click a part to inspect</div>
      </div>
      <aside className="pcb-side">
        <Card title="Components" sub="Click to focus the camera">
          <div className="rowwrap">
            <button className={`btn ${groupFilter === 'all' ? 'primary' : ''}`} onClick={() => setGroupFilter('all')}>All sections</button>
            {(Object.keys(GROUP_META) as (keyof typeof GROUP_META)[]).map(g => (
              <button key={g} className={`btn ${groupFilter === g ? 'primary' : ''}`} onClick={() => setGroupFilter(g)}><span className="dot" style={{ background: GROUP_META[g].color }} />{GROUP_META[g].label}</button>
            ))}
          </div>
          <div className="pcb-list">
            {visibleParts.map(p => (
              <button key={p.id} className={`pcb-item ${selected.id === p.id ? 'sel' : ''}`} onClick={() => pick(p)}>
                <span className="dot" style={{ background: GROUP_META[p.group].color }} /><b>{p.ref}</b><span>{p.name}</span>
              </button>
            ))}
          </div>
        </Card>
        <Card title={`${selected.ref} — ${selected.name}`} sub={`${GROUP_META[selected.group].label} section · (${selected.x}, ${selected.z}) mm on 110×80 board`}>
          <Badge tone="cyan">{GROUP_META[selected.group].label}</Badge>
          <p className="sub" style={{ marginTop: 10 }}>{selected.desc}</p>
          <ul className="clean">{selected.specs.map(s => <li key={s}>▸ {s}</li>)}</ul>
        </Card>
        <Card title="Board at a glance" sub="From the draft design package">
          <div className="grid" style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
            <div className="stat"><span>Footprint</span><strong style={{ fontSize: 17 }}>110 × 80 mm</strong></div>
            <div className="stat"><span>Key parts</span><strong style={{ fontSize: 17 }}>{PART_INFO.length} listed</strong></div>
            <div className="stat"><span>Input</span><strong style={{ fontSize: 17 }}>24 V → 5 V → 3.3 V</strong></div>
            <div className="stat"><span>Buses</span><strong style={{ fontSize: 17 }}>CAN FD · RS-485 · I²C</strong></div>
          </div>
          <p className="sub">Full BOM: <code>hardware/bom/prototype_bom.csv</code> · Pin map: <code>hardware/docs/pin_mapping.md</code></p>
        </Card>
      </aside>
    </div>
  </div>;
}
