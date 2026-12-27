import * as THREE from 'three';

/* Representative model built from hardware/bom/prototype_bom.csv + pin_mapping.md.
   Geometry is a design visualization — NOT a validated KiCad layout. */
export type PartGroup = 'mcu' | 'comms' | 'power' | 'sensors' | 'debug';
export interface PartInfo { id: string; ref: string; name: string; group: PartGroup; desc: string; specs: string[]; x: number; z: number; }
export const PART_INFO: PartInfo[] = [
  { id:'mcu', ref:'U1', name:'STM32 MCU (QFP-64)', group:'mcu', x:-22, z:-4, desc:'Main sensor-node controller: ADC+DMA acquisition, FDCAN, I2C sensors, health scoring from the portable firmware core.', specs:['Cortex-M7 class','FDCAN1','ADC1 + DMA','IWDG watchdog'] },
  { id:'esp32', ref:'U2', name:'ESP32-WROOM-32 module', group:'comms', x:33, z:-23, desc:'Sub-node radio/MQTT gateway candidate. Antenna keep-out zone is hatched on the silkscreen — no copper under the antenna.', specs:['Wi-Fi / BLE','UART2 console','MQTT over TLS (planned)'] },
  { id:'cantrx', ref:'U3', name:'CAN FD transceiver', group:'comms', x:28, z:0, desc:'SN65HVD230-class CAN FD physical layer to the Linux gateway, 120 Ω termination jumper/volume on terminal J2.', specs:['FDCAN','5 Mbps FD capable','ESD protection'] },
  { id:'rs485', ref:'U4', name:'RS-485 / Modbus transceiver', group:'comms', x:28, z:13, desc:'MAX3485-class half-duplex UART folded to RS-485 for Modbus RTU sensors.', specs:['Modbus RTU','FTDI-style UART2'] },
  { id:'cp2102', ref:'U8', name:'USB-UART bridge', group:'debug', x:-42, z:-3, desc:'CP2102N debug console directly beside the USB-C connector.', specs:['USB-C','115200 baud console'] },
  { id:'powerin', ref:'J1', name:'24 V power inlet', group:'power', x:-47, z:27, desc:'Fused, TVS-protected, reverse-polarity entry for the 24 V ship/machine supply.', specs:['Fuse + TVS','Reverse-polarity FET'] },
  { id:'dcdc', ref:'U9', name:'Isolated DC-DC 24→5 V', group:'power', x:-33, z:27, desc:'Isolated converter creating the 5 V domain; separation from analog routes preserved in layout rules.', specs:['Isolated','≤8 W node budget'] },
  { id:'ldo', ref:'U10', name:'LDO 5→3.3 V', group:'power', x:-17, z:27, desc:'Low-noise 3.3 V rail for MCU, sensors and radio.', specs:['3.3 V domain','SOT-223 + tab'] },
  { id:'ina226', ref:'U6', name:'INA226 power monitor', group:'sensors', x:7, z:8, desc:'Bus voltage/current/power sensing over I2C — feeds efficiency analytics.', specs:['I2C','16-bit ADC'] },
  { id:'shunt', ref:'R-SHUNT', name:'Current shunt', group:'sensors', x:7, z:17, desc:'Four-terminal style shunt for the INA226, sized from load current during bring-up.', specs:['mΩ-class','Kelvin taps'] },
  { id:'tmp117', ref:'U5', name:'TMP117 temperature sensor', group:'sensors', x:-3, z:-25, desc:'±0.1 °C-class digital temperature sensing near the engine interface.', specs:['I2C','±0.1 °C class'] },
  { id:'adxl', ref:'U7', name:'ADXL345 accelerometer', group:'sensors', x:-39, z:-24, desc:'Vibration RMS source for the health score (ISO 10816-3 anchored thresholds).', specs:['I2C/SPI','3-axis MEMS'] },
  { id:'gpio', ref:'J-GPIO', name:'GPIO / expansion header', group:'debug', x:8, z:-35, desc:'Breakout header for daughter sensors and production test.', specs:['12-way','Gold pins'] },
  { id:'buzzer', ref:'BZ1', name:'Status buzzer', group:'debug', x:42, z:25, desc:'Local audible alarm beside the fault LEDs.', specs:['5 V piezo candidate'] },
];
export const GROUP_META: Record<PartGroup, { label: string; color: string }> = {
  mcu: { label: 'Control', color: '#22d3ee' }, comms: { label: 'Comms', color: '#a78bfa' },
  power: { label: 'Power', color: '#fb923c' }, sensors: { label: 'Sensors', color: '#4ade80' }, debug: { label: 'Debug / IO', color: '#f472b6' },
};
const POS: Record<string, [number, number]> = { mcu:[-22,-4], crystal:[-10,-13], esp32:[33,-23], cantrx:[28,0], rs485:[28,13], cp2102:[-42,-3], usbc:[-52,-3], powerin:[-47,27], dcdc:[-33,27], ldo:[-17,27], cap1:[-44,11], cap2:[-36,14], ina226:[7,8], shunt:[7,17], tmp117:[-3,-25], adxl:[-39,-24], gpio:[8,-35], buzzer:[42,25], resetBtn:[-38,7], leds:[-22,10], jcan:[47,0], j485:[47,13] };

function chipTexture(lines: string[], opts: { bg?: string; fg?: string; w?: number; h?: number } = {}) {
  const w = opts.w || 256, h = opts.h || 256;
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d')!;
  g.fillStyle = opts.bg || '#17191c'; g.fillRect(0, 0, w, h);
  g.strokeStyle = 'rgba(255,255,255,0.10)'; g.strokeRect(6, 6, w - 12, h - 12);
  g.fillStyle = opts.fg || '#cfd8e3'; g.textAlign = 'center';
  g.beginPath(); g.arc(w * 0.16, h * 0.18, Math.min(w, h) * 0.05, 0, 7); g.fillStyle = 'rgba(255,255,255,0.5)'; g.fill();
  g.fillStyle = opts.fg || '#cfd8e3';
  const startY = h / 2 - (lines.length - 1) * 22;
  lines.forEach((ln, i) => { g.font = `${i === 0 ? '700' : '500'} ${i === 0 ? 34 : 24}px Arial`; g.fillText(ln, w / 2, startY + i * 44); });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.center.set(0.5, 0.5); t.rotation = Math.PI; return t;
}
function boardTexture(bottom = false) {
  const W = 1320, H = 960, c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d')!;
  g.fillStyle = bottom ? '#051d2e' : '#072a42'; g.fillRect(0, 0, W, H);
  // subtle pour texture
  g.strokeStyle = 'rgba(255,255,255,0.035)'; g.lineWidth = 1;
  for (let i = -H; i < W; i += 18) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i + H, H); g.stroke(); }
  const X = (x: number) => ((x + 55) / 110) * W, Y = (z: number) => ((z + 40) / 80) * H;
  const trace = (pts: [number, number][], wdt = 5, col = 'rgba(46,160,200,0.75)') => {
    g.strokeStyle = col; g.lineWidth = wdt; g.lineJoin = 'round'; g.beginPath();
    pts.forEach(([x, z], i) => i ? g.lineTo(X(x), Y(z)) : g.moveTo(X(x), Y(z))); g.stroke();
    g.fillStyle = '#d8b45a'; pts.forEach(([x, z]) => { g.beginPath(); g.arc(X(x), Y(z), wdt * 0.9, 0, 7); g.fill(); });
  };
  if (!bottom) {
    trace([POS.powerin, [-40, 27], POS.dcdc, [-25, 27], POS.ldo, [-17, 16], [-14, 4], POS.mcu], 7, 'rgba(251,146,60,0.8)');
    trace([POS.mcu, [-12, -4], [12, -4], [20, -2], POS.cantrx], 4);
    trace([POS.mcu, [-14, -10], [8, -18], [22, -22], [26, -23]], 4);
    trace([POS.mcu, [-26, -10], [-20, -20], POS.tmp117], 3);
    trace([POS.mcu, [-30, -6], [-36, -16], POS.adxl], 3);
    trace([POS.mcu, [-18, 2], [0, 6], POS.ina226, [7, 13], POS.shunt], 4, 'rgba(74,222,128,0.7)');
    trace([POS.mcu, [2, -2], [16, 6], [24, 11], POS.rs485], 4);
    trace([POS.usbc, POS.cp2102, [-36, 0], [-30, -2], POS.mcu], 3, 'rgba(167,139,250,0.7)');
    trace([[-17, 27], [-6, 27], [12, 24], [26, 8], POS.cantrx], 4, 'rgba(251,146,60,0.55)');
    trace([POS.mcu, [-8, -20], [8, -32], POS.gpio], 3);
    // antenna keep-out hatch
    g.save(); g.strokeStyle = 'rgba(248,113,113,0.8)'; g.lineWidth = 2; g.setLineDash([8, 6]);
    g.strokeRect(X(24), Y(-37), X(44) - X(24), Y(-27) - Y(-37)); g.restore();
    g.fillStyle = 'rgba(248,113,113,0.85)'; g.font = '600 17px Arial'; g.textAlign = 'center';
    g.fillText('ANTENNA KEEP-OUT', X(34), Y(-25.5));
    // silkscreen component outlines + refs
    g.strokeStyle = 'rgba(255,255,255,0.55)'; g.lineWidth = 2; g.font = '700 19px Arial'; g.fillStyle = 'rgba(255,255,255,0.85)';
    const box = (key: string, w: number, d: number, ref: string) => { const [x, z] = POS[key]; g.strokeRect(X(x - w / 2), Y(z - d / 2), (w / 110) * W, (d / 80) * H); g.fillText(ref, X(x), Y(z - d / 2 - 1.6)); };
    box('mcu', 13, 13, 'U1'); box('esp32', 19, 17, 'U2'); box('cantrx', 7, 6, 'U3'); box('rs485', 7, 6, 'U4');
    box('dcdc', 13, 11, 'U9'); box('ldo', 8, 5, 'U10'); box('ina226', 6, 6, 'U6'); box('adxl', 5, 5, 'U7'); box('cp2102', 6, 6, 'U8');
    // brand silkscreen along front edge
    g.fillStyle = '#22d3ee'; g.font = '800 34px Arial'; g.textAlign = 'left';
    g.fillText('◉ NAUTILUS EDGE', X(-50), Y(36.5));
    g.fillStyle = 'rgba(255,255,255,0.75)'; g.font = '600 18px Arial';
    g.fillText('REV SIM-A · 24V IN · CONCEPT — NOT FOR FABRICATION', X(-50), Y(39.2));
    // mounting holes
    [[-50, -35], [50, -35], [-50, 35], [50, 35]].forEach(([x, z]) => {
      g.fillStyle = '#d8b45a'; g.beginPath(); g.arc(X(x), Y(z), 17, 0, 7); g.fill();
      g.fillStyle = '#04121e'; g.beginPath(); g.arc(X(x), Y(z), 10, 0, 7); g.fill();
    });
  } else {
    trace([[-40, 20], [0, 20], [30, 6]], 4); trace([[-30, -20], [10, -14], [36, -20]], 4);
    g.fillStyle = 'rgba(255,255,255,0.7)'; g.font = '700 26px Arial'; g.textAlign = 'center';
    g.fillText('NAUTILUS EDGE · REV SIM-A', X(0), Y(30));
    g.font = '600 16px Arial'; g.fillStyle = 'rgba(255,255,255,0.45)';
    g.fillText('2-LAYER CONCEPT · GND POUR · NO COPPER UNDER ANTENNA', X(0), Y(34));
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}

const std = (color: string, roughness = 0.55, metalness = 0.1) => new THREE.MeshStandardMaterial({ color, roughness, metalness });
function box(w: number, h: number, d: number, mat: THREE.Material | THREE.Material[], x = 0, y = 0, z = 0, ry = 0) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.position.set(x, y, z); m.rotation.y = ry; m.castShadow = true; m.receiveShadow = true; return m;
}
function chipMats(lines: string[], side = '#101216', bg = '#17191c', fg = '#cfd8e3') {
  const s = std(side, 0.5, 0.05);
  return [s, s, new THREE.MeshStandardMaterial({ map: chipTexture(lines, { bg, fg }), roughness: 0.45, metalness: 0.08 }), std('#0b0c0e'), s, s];
}
function pinsQFP(g: THREE.Group, w: number, d: number, per: number, len = 1.6) {
  const pinMat = std('#c8ccd2', 0.35, 0.85);
  for (let s = 0; s < 4; s++) for (let i = 0; i < per; i++) {
    const off = -((per - 1) / 2) * 0.95 + i * 0.95; let x = 0, z = 0, pw = 0.32, pd = len;
    if (s === 0) { x = off; z = -(d / 2 + len / 2 - 0.3); } if (s === 1) { x = off; z = d / 2 + len / 2 - 0.3; }
    if (s === 2) { x = -(w / 2 + len / 2 - 0.3); z = off; pw = len; pd = 0.32; } if (s === 3) { x = w / 2 + len / 2 - 0.3; z = off; pw = len; pd = 0.32; }
    g.add(box(pw, 0.22, pd, pinMat, x, 0.35, z));
  }
}
function pinsSOIC(g: THREE.Group, d: number, per: number) {
  const pinMat = std('#c8ccd2', 0.35, 0.85);
  for (let s = -1; s <= 1; s += 2) for (let i = 0; i < per; i++) {
    const z = -((per - 1) / 2) * 1.27 + i * 1.27;
    g.add(box(1.5, 0.22, 0.4, pinMat, s * 3.1, 0.35, z));
  } void d;
}
function terminal(g: THREE.Group, w = 10, d = 8, color = '#144a7d') {
  const body = std(color, 0.55, 0.05); g.add(box(w, 4.4, d, body, 0, 2.2, 0));
  g.add(box(w * 0.92, 0.5, d * 0.8, std('#0d2c49', 0.6), 0, 4.55, 0));
  const screw = std('#9aa3ad', 0.35, 0.85);
  [-w / 4, w / 4].forEach(x => { const c = new THREE.Mesh(new THREE.CylinderGeometry(1.55, 1.55, 0.8, 20), screw); c.position.set(x, 4.9, 0); c.castShadow = true; g.add(c);
    g.add(box(2.1, 0.3, 0.45, std('#22262c', 0.5, 0.4), x, 5.32, 0)); });
}
function electrolytic(g: THREE.Group) {
  const body = new THREE.Mesh(new THREE.CylinderGeometry(2.3, 2.3, 5, 24), std('#123a6e', 0.4, 0.2)); body.position.y = 2.5; body.castShadow = true; g.add(body);
  const top = new THREE.Mesh(new THREE.CylinderGeometry(2.3, 2.3, 0.35, 24), std('#c8ccd2', 0.3, 0.85)); top.position.y = 5.1; g.add(top);
}

export interface PCBModel { root: THREE.Group; parts: Map<string, THREE.Group>; ghost: THREE.MeshStandardMaterial[]; blink: THREE.MeshStandardMaterial[]; }
export function buildPCB(): PCBModel {
  const root = new THREE.Group();
  const parts = new Map<string, THREE.Group>(); const ghost: THREE.MeshStandardMaterial[] = []; const blink: THREE.MeshStandardMaterial[] = [];
  const coreMat = std('#062033', 0.65, 0.05); ghost.push(coreMat);
  const core = box(110, 1.6, 80, coreMat, 0, 0, 0); root.add(core);
  const topMat = new THREE.MeshStandardMaterial({ map: boardTexture(false), roughness: 0.5, metalness: 0.12 }); ghost.push(topMat);
  const top = new THREE.Mesh(new THREE.PlaneGeometry(110, 80), topMat);
  top.rotation.x = -Math.PI / 2; top.position.y = 0.81; top.receiveShadow = true; root.add(top);
  const botMat = new THREE.MeshStandardMaterial({ map: boardTexture(true), roughness: 0.55, metalness: 0.1 }); ghost.push(botMat);
  const bot = new THREE.Mesh(new THREE.PlaneGeometry(110, 80), botMat);
  bot.rotation.x = Math.PI / 2; bot.position.y = -0.81; root.add(bot);

  const mk = (id: string) => { const g = new THREE.Group(); const p = POS[id]; g.position.set(p[0], 0.8, p[1]); g.userData.partId = id;
    const info = PART_INFO.find(i => i.id === id); if (info) g.userData.hash = id.split('').reduce((a, c) => a + c.charCodeAt(0), 0);
    root.add(g); parts.set(id, g); return g; };

  // U1 STM32 QFP
  { const g = mk('mcu'); g.add(box(11, 1.3, 11, chipMats(['STM32', 'H743 · U1']), 0, 1.0, 0)); pinsQFP(g, 11, 11, 16); }
  { const g = mk('crystal'); const cr = box(3.4, 0.9, 2.6, std('#c8ccd2', 0.3, 0.9), 0, 0.5, 0, 0.5); g.add(cr); }
  // U2 ESP32 module
  { const g = mk('esp32'); g.add(box(18, 1.6, 16, std('#0f4d2e', 0.5), 0, 0.8, 0));
    g.add(box(15, 2.4, 10, chipMats(['ESP32', 'WROOM-32'], '#8f979f', '#9aa3ab', '#23272c'), 0, 2.6, 2.5));
    [-2.6, 0, 2.6].forEach(x => g.add(box(1.1, 0.5, 5.5, std('#d8b45a', 0.4, 0.7), x, 1.75, -5.8))); }
  // U3 CAN + U4 RS485 SOIC
  [['cantrx', ['SN65', 'HVD230']], ['rs485', ['MAX', '3485']]].forEach(([id, lines]) => { const g = mk(id as string); g.add(box(5, 1.5, 6.4, chipMats(lines as string[]), 0, 1.1, 0)); pinsSOIC(g, 6.4, 4); });
  // U8 CP2102 QFN + USB-C
  { const g = mk('cp2102'); g.add(box(5, 0.9, 5, chipMats(['CP2102N', 'U8']), 0, 0.55, 0)); }
  { const g = mk('usbc'); g.add(box(7, 2.6, 7.5, std('#b9bfc7', 0.3, 0.9), -0.5, 1.5, 0)); g.add(box(1.2, 1.4, 5.2, std('#111827', 0.5), -3.8, 1.5, 0)); }
  // Power
  { const g = mk('powerin'); terminal(g, 11, 9, '#1f7a3d'); }
  { const g = mk('dcdc'); g.add(box(12, 4, 10, std('#2b2f36', 0.45, 0.3), 0, 2.6, 0)); g.add(box(7, 1.2, 5, std('#c8ccd2', 0.3, 0.85), 0, 5.0, 0)); }
  { const g = mk('ldo'); g.add(box(6.5, 1.7, 3.8, std('#14161a', 0.5), 0, 1.0, 0)); g.add(box(3.5, 0.5, 3.8, std('#c8ccd2', 0.3, 0.85), -3.4, 1.6, 0)); }
  { const g = mk('cap1'); electrolytic(g); }
  { const g = mk('cap2'); electrolytic(g); }
  // Sensors
  { const g = mk('ina226'); g.add(box(4.2, 1.1, 4.2, chipMats(['INA226']), 0, 0.8, 0)); }
  { const g = mk('shunt'); g.add(box(7, 1.6, 3.2, std('#c9a15a', 0.4, 0.6), 0, 1.0, 0)); [-3, 3].forEach(x => g.add(box(1, 2.0, 3.2, std('#8a8f96', 0.35, 0.8), x, 1.0, 0))); }
  { const g = mk('tmp117'); g.add(box(2.2, 0.9, 2.2, chipMats(['TMP', '117']), 0, 0.55, 0)); }
  { const g = mk('adxl'); g.add(box(4.2, 1.1, 4.2, chipMats(['ADXL', '345']), 0, 0.8, 0)); }
  // Terminals J-CAN / J-485
  { const g = mk('jcan'); terminal(g, 9, 7.5); }
  { const g = mk('j485'); terminal(g, 9, 7.5); }
  // GPIO header
  { const g = mk('gpio'); g.add(box(30, 2.2, 3, std('#111418', 0.5), 0, 1.4, 0));
    for (let i = 0; i < 12; i++) g.add(box(0.5, 4.5, 0.5, std('#d8b45a', 0.3, 0.9), -13.75 + i * 2.5, 3.4, 0)); }
  // Buzzer, reset, LEDs
  { const g = mk('buzzer'); const b = new THREE.Mesh(new THREE.CylinderGeometry(3.2, 3.2, 2.6, 24), std('#14161a', 0.5)); b.position.y = 1.3; b.castShadow = true; g.add(b);
    const hole = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 0.4, 16), std('#000000', 0.7)); hole.position.y = 2.7; g.add(hole); }
  { const g = mk('resetBtn'); g.add(box(3.4, 1.4, 3.4, std('#3a3f46', 0.5), 0, 0.9, 0)); }
  { const g = mk('leds'); [['#4ade80', -3.2], ['#fbbf24', 0], ['#f87171', 3.2]].forEach(([col, x], i) => {
      const m = new THREE.MeshStandardMaterial({ color: col, emissive: col, emissiveIntensity: i === 0 ? 1.6 : 0.25, roughness: 0.4 }); if (i === 0) blink.push(m);
      g.add(box(1.8, 0.9, 1.0, m, x as number, 0.6, 0)); }); }
  // Scatter passives for realism (deterministic hand-placed spots)
  const passives: [number, number, number][] = [[-32, -14, 0], [-14, 8, 1], [14, -8, 0], [20, 20, 1], [-8, 18, 0], [44, -12, 1], [-48, -18, 0], [2, -16, 1], [-30, 18, 0], [38, 32, 1], [-12, -30, 0], [16, 30, 1], [-46, 2, 0], [24, -34, 0]];
  const passiveGroup = new THREE.Group(); passiveGroup.userData.partId = 'passives'; root.add(passiveGroup);
  const rMat = std('#2a2d33', 0.5), capMat = std('#8a5a2b', 0.5), endMat = std('#c8ccd2', 0.3, 0.85);
  passives.forEach(([x, z, t], i) => {
    const pg = new THREE.Group(); pg.position.set(x, 0.8, z); pg.rotation.y = (i % 4) * Math.PI / 2; pg.userData.partId = 'passives';
    pg.add(box(2.1, 0.9, 1.25, t ? capMat : rMat, 0, 0.55, 0));
    pg.add(box(0.5, 0.95, 1.3, endMat, -1.05, 0.55, 0)); pg.add(box(0.5, 0.95, 1.3, endMat, 1.05, 0.55, 0));
    passiveGroup.add(pg);
  });
  // mounting holes visual
  [[-50, -35], [50, -35], [-50, 35], [50, 35]].forEach(([x, z]) => {
    const ring = new THREE.Mesh(new THREE.CylinderGeometry(2.1, 2.1, 0.25, 24), std('#d8b45a', 0.35, 0.8)); ring.position.set(x, 0.85, z); root.add(ring);
    const hole = new THREE.Mesh(new THREE.CylinderGeometry(1.35, 1.35, 0.3, 24), std('#02080f', 0.8)); hole.position.set(x, 0.88, z); root.add(hole);
  });
  parts.forEach((g, id) => g.traverse(o => { o.userData.partId = id; }));
  return { root, parts, ghost, blink };
}
export const EXPLODE_OFFSET: Record<string, number> = {};
PART_INFO.forEach((p, i) => { EXPLODE_OFFSET[p.id] = 7 + ((p.id.split('').reduce((a, c) => a + c.charCodeAt(0), 0) + i * 7) % 20); });
