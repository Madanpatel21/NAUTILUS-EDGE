/* NAUTILUS EDGE circuit schematic — representative, built from hardware/bom + pin_mapping.
   Pin positions are derived from component geometry so routed wires always land on pins.
   Concept schematic for design review — NOT a fabrication netlist (KiCad gate applies). */
export type Group = 'power' | 'comms' | 'sensors' | 'debug' | 'mcu';
export interface Pin { n: string; side: 'l' | 'r' | 't' | 'b'; at: number }
export interface SComp { id: string; ref: string; name: string; group: Group; x: number; y: number; w: number; h: number; desc: string; specs: string[]; pins: Pin[]; symbol?: 'fuse' | 'diode' | 'crystal' | 'led' | 'antenna' | 'shunt' }
export const GROUP_COLOR: Record<Group, string> = { power: '#fb923c', comms: '#a78bfa', sensors: '#4ade80', debug: '#f472b6', mcu: '#22d3ee' };
export const GROUP_LABEL: Record<Group, string> = { power: 'Power', comms: 'Comms', sensors: 'Sensors', debug: 'Debug / IO', mcu: 'Control' };

const P = (n: string, side: Pin['side'], at: number): Pin => ({ n, side, at });
export const COMPS: SComp[] = [
  { id:'j1', ref:'J1', name:'24V IN', group:'power', x:36, y:92, w:104, h:84, desc:'Ship/machine 24 V entry. Fused and TVS-clamped; reverse-polarity protection lives on the board entry.', specs:['24 V rail','F1 fuse','D1 TVS to GND'], pins:[P('24V_IN','r',30), P('GND','r',58)] },
  { id:'f1', ref:'F1', name:'FUSE', group:'power', x:178, y:106, w:66, h:32, symbol:'fuse', desc:'Series fuse on the 24 V feed ahead of the isolated DC-DC.', specs:['Slo-blo, sized at bring-up'], pins:[P('IN','l',16), P('OUT','r',16)] },
  { id:'d1', ref:'D1', name:'TVS', group:'power', x:134, y:150, w:52, h:62, symbol:'diode', desc:'Transient suppressor from the 24 V feed to GND.', specs:['24 V standoff class'], pins:[P('K','t',26), P('A','b',26)] },
  { id:'u9', ref:'U9', name:'DC-DC ISO 24→5V', group:'power', x:280, y:82, w:150, h:96, desc:'Isolated converter creating the 5 V domain, galvanically separated from the input.', specs:['Isolated','C1 bulk on output'], pins:[P('VIN','l',40), P('GND','l',70), P('+5V','r',28), P('GND','r',68)] },
  { id:'c1', ref:'C1', name:'470µF', group:'power', x:452, y:128, w:44, h:58, desc:'Bulk capacitance on the 5 V rail.', specs:['470 µF'], pins:[P('+','t',22), P('-','b',22)] },
  { id:'u10', ref:'U10', name:'LDO 3.3V', group:'power', x:545, y:84, w:128, h:76, desc:'Low-noise 3.3 V rail for MCU, sensors, radio and transceivers.', specs:['5 V → 3.3 V','C2 output cap'], pins:[P('IN','l',26), P('GND','b',64), P('OUT','r',30)] },
  { id:'c2', ref:'C2', name:'10µF', group:'power', x:708, y:118, w:44, h:58, desc:'LDO output decoupling.', specs:['10 µF'], pins:[P('+','t',22), P('-','b',22)] },
  { id:'mcu', ref:'U1', name:'STM32 MCU', group:'mcu', x:560, y:300, w:220, h:260, desc:'Sensor-node controller. Runs the portable firmware core: ADC+DMA acquisition, I2C sensors, CAN FD / RS-485 / UART comms, health scoring.', specs:['FDCAN1','USART2 RS-485','USART UART to ESP32','I2C1 sensors','ADC1 pressure','SWD debug','IWDG watchdog'], pins:[
    P('VDD_3V3','t',170), P('PA9','t',200),
    P('NRST','l',96), P('SWDIO','l',134), P('SWCLK','l',156), P('LED_DRV','l',184), P('DBG_TX','l',206), P('DBG_RX','l',228),
    P('CAN_TX','r',38), P('CAN_RX','r',62), P('485_TX','r',100), P('485_RX','r',124), P('485_DE','r',148), P('ESP_TX','r',182), P('ESP_RX','r',206),
    P('PA8_BUZZ','b',42), P('SCL','b',72), P('SDA','b',102), P('OSC1','b',138), P('OSC2','b',172), P('ADC_IN','b',200)] },
  { id:'xt1', ref:'Y1', name:'CRYSTAL', group:'mcu', x:672, y:578, w:96, h:34, symbol:'crystal', desc:'Main HSE crystal with load caps to GND (caps inside MCU subsystem).', specs:['HSE crystal'], pins:[P('OSC1','t',28), P('OSC2','t',64), P('GND','b',48)] },
  { id:'esp32', ref:'U2', name:'ESP32-WROOM-32', group:'comms', x:1020, y:300, w:190, h:150, symbol:'antenna', desc:'Radio sub-node: UART telemetry to the STM32, Wi-Fi/BLE + MQTT uplink path (TLS on hardware). Antenna keep-out applies.', specs:['UART0/2','Wi-Fi / BLE','EN RC reset'], pins:[
    P('RXD','l',48), P('TXD','l',80), P('EN','l',112), P('3V3','t',60), P('ANT','t',128), P('GPIO16','r',45), P('GPIO17','r',75)] },
  { id:'cantrx', ref:'U3', name:'CAN FD TRX', group:'comms', x:950, y:470, w:130, h:84, desc:'SN65HVD230-class CAN FD physical layer. Bus side terminates at J2 with a 120 Ω jumper.', specs:['CANH/CANL','120 Ω termination at J2'], pins:[
    P('TXD','l',24), P('RXD','l',52), P('CANH','r',24), P('CANL','r',52), P('VCC','b',34), P('GND','b',96)] },
  { id:'jcan', ref:'J2', name:'CAN BUS', group:'comms', x:1180, y:462, w:100, h:84, desc:'CAN bus terminal: CAN_H / CAN_L to the gateway segment, 120 Ω termination jumper/volume.', specs:['To gateway','120 Ω term.'], pins:[P('CAN_H','l',32), P('CAN_L','l',60)] },
  { id:'rs485', ref:'U4', name:'RS-485 TRX', group:'comms', x:950, y:612, w:130, h:84, desc:'MAX3485-class half-duplex transceiver for Modbus RTU instruments.', specs:['A/B pair','DE direction control'], pins:[
    P('DI','l',24), P('DE','l',42), P('RO','l',66), P('A','r',24), P('B','r',52), P('VCC','b',34), P('GND','b',96)] },
  { id:'j485', ref:'J3', name:'RS-485 BUS', group:'comms', x:1180, y:604, w:100, h:84, desc:'RS-485 / Modbus RTU segment terminal.', specs:['A/B pair'], pins:[P('A','l',32), P('B','l',60)] },
  { id:'adxl', ref:'U7', name:'ADXL345', group:'sensors', x:110, y:650, w:160, h:94, desc:'3-axis accelerometer — vibration RMS source for the health score (ISO 10816-3 anchored).', specs:['I2C 0x53','SCL/SDA bus'], pins:[P('VCC','t',32), P('SCL','t',68), P('SDA','t',104), P('GND','t',140)] },
  { id:'tmp117', ref:'U5', name:'TMP117', group:'sensors', x:330, y:650, w:150, h:94, desc:'Precision digital temperature sensor near the engine interface.', specs:['I2C','±0.1 °C class'], pins:[P('VCC','t',32), P('SCL','t',68), P('SDA','t',104), P('GND','t',140)] },
  { id:'ina226', ref:'U6', name:'INA226', group:'sensors', x:530, y:650, w:150, h:94, desc:'Bus power monitor: reads shunt voltage + bus voltage for current/power/efficiency analytics.', specs:['I2C','Kelvin sense to R1'], pins:[
    P('SCL','t',68), P('SDA','t',104), P('GND','t',140), P('VIN+','r',34), P('VIN-','r',62)] },
  { id:'rpu1', ref:'RPU1', name:'4k7', group:'sensors', x:214, y:548, w:36, h:40, desc:'I2C SCL pull-up to +3.3 V.', specs:['4.7 kΩ'], pins:[P('TOP','t',18), P('BOT','b',18)] },
  { id:'rpu2', ref:'RPU2', name:'4k7', group:'sensors', x:262, y:548, w:36, h:40, desc:'I2C SDA pull-up to +3.3 V.', specs:['4.7 kΩ'], pins:[P('TOP','t',18), P('BOT','b',18)] },
  { id:'shunt', ref:'R1', name:'SHUNT', group:'sensors', x:740, y:662, w:96, h:62, symbol:'shunt', desc:'Current shunt in the load feed; INA226 Kelvin-senses both ends. Value set from measured load current at bring-up.', specs:['mΩ class','Kelvin taps'], pins:[
    P('IN+','l',24), P('IN-','l',50), P('OUT+','r',24), P('OUT-','r',50)] },
  { id:'jload', ref:'J-LOAD', name:'TO LOAD', group:'sensors', x:896, y:656, w:88, h:76, desc:'Load feed-through terminal after the shunt.', specs:['Load + / −'], pins:[P('LOAD+','l',30), P('LOAD-','l',58)] },
  { id:'usbc', ref:'J-USB', name:'USB-C', group:'debug', x:36, y:648, w:104, h:94, desc:'USB-C debug connector (VBUS, D−, D+).', specs:['Debug console'], pins:[P('VBUS','r',24), P('GND','r',38), P('D-','r',56), P('D+','r',76)] },
  { id:'cp2102', ref:'U8', name:'CP2102N', group:'debug', x:190, y:656, w:150, h:84, desc:'USB-UART bridge for the STM32 debug console.', specs:['TXD/RXD to U1'], pins:[
    P('VBUS','l',20), P('GND','l',34), P('D-','l',46), P('D+','l',68), P('TXD','r',28), P('RXD','r',56)] },
  { id:'jswd', ref:'J-SWD', name:'SWD DEBUG', group:'debug', x:36, y:462, w:120, h:76, desc:'SWD programming/debug header (SWDIO/SWCLK).', specs:['SWDIO','SWCLK'], pins:[P('SWDIO','r',28), P('SWCLK','r',52)] },
  { id:'sw1', ref:'SW1', name:'RESET', group:'debug', x:36, y:316, w:110, h:68, desc:'Manual reset push-button to NRST.', specs:['NRST'], pins:[P('NRST','r',34)] },
  { id:'leds', ref:'D2-D4', name:'LED CLUSTER', group:'debug', x:250, y:296, w:190, h:70, symbol:'led', desc:'Status LEDs (PWR / ACT / FAULT) driven from MCU GPIO through series resistors.', specs:['PWR','ACT','FAULT'], pins:[P('PWR','t',35), P('ACT','t',95), P('FAULT','t',155)] },
  { id:'bz1', ref:'BZ1', name:'BUZZER', group:'debug', x:760, y:756, w:130, h:48, desc:'Audible fault alarm, driven by PA8.', specs:['5 V piezo candidate'], pins:[P('IN','t',65)] },
  { id:'jgpio', ref:'J-GPIO', name:'EXPANSION HEADER', group:'debug', x:1170, y:84, w:200, h:96, desc:'12-way expansion/test header. Bottom-row pins carry labelled nets (rails, I2C, CAN_STBY, ADC, PA9/PA10).', specs:['+3V3 / GND','I2C spare','ADC','PA9 / PA10'], pins:[
    P('+3V3','b',20), P('GND','b',40), P('I2C_SCL','b',60), P('I2C_SDA','b',85), P('CAN_STBY','b',110), P('ADC_IN','b',135), P('PA9','b',160), P('PA10','b',185)] },
];
export const compById = (id: string) => COMPS.find(c => c.id === id)!;
export function pinPos(comp: SComp, pin: Pin): [number, number] {
  if (pin.side === 'l') return [comp.x, comp.y + pin.at];
  if (pin.side === 'r') return [comp.x + comp.w, comp.y + pin.at];
  if (pin.side === 't') return [comp.x + pin.at, comp.y];
  return [comp.x + pin.at, comp.y + comp.h];
}
export function pinByName(id: string, name: string) {
  const c = compById(id); const pin = c.pins.find(p => p.n === name)!;
  const [x, y] = pinPos(c, pin);
  const dir: [number, number] = pin.side === 'l' ? [-1, 0] : pin.side === 'r' ? [1, 0] : pin.side === 't' ? [0, -1] : [0, 1];
  return { comp: c, pin, x, y, dir };
}
export type Pt = [number, number];
export interface Net2 { id: string; label: string; color: string; a: [string, string]; b: [string, string]; via?: number }
export interface Trunk { id: string; label: string; color: string; points: Pt[]; taps: { pin: [string, string]; to: Pt }[]; dots: Pt[] }
export interface PinLabel { pin: [string, string]; text: string; color?: string }

export const NETS2: Net2[] = [
  { id:'can_tx', label:'CAN_TX', color:'#a78bfa', a:['mcu','CAN_TX'], b:['cantrx','TXD'], via:838 },
  { id:'can_rx', label:'CAN_RX', color:'#a78bfa', a:['mcu','CAN_RX'], b:['cantrx','RXD'], via:872 },
  { id:'canh', label:'CANH', color:'#a78bfa', a:['cantrx','CANH'], b:['jcan','CAN_H'] },
  { id:'canl', label:'CANL', color:'#a78bfa', a:['cantrx','CANL'], b:['jcan','CAN_L'] },
  { id:'d485tx', label:'485_TX (USART2)', color:'#a78bfa', a:['mcu','485_TX'], b:['rs485','DI'], via:812 },
  { id:'d485rx', label:'485_RX (USART2)', color:'#a78bfa', a:['mcu','485_RX'], b:['rs485','RO'], via:884 },
  { id:'d485de', label:'485_DE', color:'#a78bfa', a:['mcu','485_DE'], b:['rs485','DE'], via:856 },
  { id:'a485', label:'485_A', color:'#a78bfa', a:['rs485','A'], b:['j485','A'] },
  { id:'b485', label:'485_B', color:'#a78bfa', a:['rs485','B'], b:['j485','B'] },
  { id:'esp_t', label:'ESP_TX → RXD', color:'#a78bfa', a:['mcu','ESP_TX'], b:['esp32','RXD'], via:848 },
  { id:'esp_r', label:'ESP_RX ← TXD', color:'#a78bfa', a:['mcu','ESP_RX'], b:['esp32','TXD'], via:904 },
  { id:'nrst', label:'NRST', color:'#f472b6', a:['sw1','NRST'], b:['mcu','NRST'], via:220 },
  { id:'swdio', label:'SWDIO', color:'#f472b6', a:['jswd','SWDIO'], b:['mcu','SWDIO'], via:290 },
  { id:'swclk', label:'SWCLK', color:'#f472b6', a:['jswd','SWCLK'], b:['mcu','SWCLK'], via:318 },
  { id:'usb_vbus', label:'USB VBUS', color:'#f472b6', a:['usbc','VBUS'], b:['cp2102','VBUS'] },
  { id:'usb_dm', label:'USB D−', color:'#f472b6', a:['usbc','D-'], b:['cp2102','D-'] },
  { id:'usb_dp', label:'USB D+', color:'#f472b6', a:['usbc','D+'], b:['cp2102','D+'] },
  { id:'dbg_rx', label:'DBG_RX (U8 TXD→U1)', color:'#f472b6', a:['cp2102','TXD'], b:['mcu','DBG_RX'], via:300 },
  { id:'dbg_tx', label:'DBG_TX (U8 RXD←U1)', color:'#f472b6', a:['cp2102','RXD'], b:['mcu','DBG_TX'], via:322 },
  { id:'ina_p', label:'VIN+ SENSE', color:'#4ade80', a:['ina226','VIN+'], b:['shunt','IN+'] },
  { id:'ina_m', label:'VIN− SENSE', color:'#4ade80', a:['ina226','VIN-'], b:['shunt','IN-'] },
  { id:'load_p', label:'LOAD+', color:'#4ade80', a:['shunt','OUT+'], b:['jload','LOAD+'] },
  { id:'load_m', label:'LOAD−', color:'#4ade80', a:['shunt','OUT-'], b:['jload','LOAD-'] },
  { id:'osc1', label:'OSC1', color:'#22d3ee', a:['mcu','OSC1'], b:['xt1','OSC1'] },
  { id:'osc2', label:'OSC2', color:'#22d3ee', a:['mcu','OSC2'], b:['xt1','OSC2'] },
];
export const TRUNKS: Trunk[] = [
  { id:'vin24', label:'+24V (fused)', color:'#fb923c', points:[[140,122],[280,122]], dots:[[160,122]],
    taps:[{pin:['j1','24V_IN'],to:[140,122]},{pin:['f1','IN'],to:[178,122]},{pin:['f1','OUT'],to:[244,122]},{pin:['d1','K'],to:[160,122]},{pin:['u9','VIN'],to:[280,122]}] },
  { id:'v5', label:'+5V', color:'#fb923c', points:[[430,110],[545,110]], dots:[[474,110]],
    taps:[{pin:['u9','+5V'],to:[430,110]},{pin:['c1','+'],to:[474,110]},{pin:['u10','IN'],to:[545,110]}] },
  { id:'v33', label:'+3.3V RAIL', color:'#fb7185', points:[[673,114],[730,114],[730,58],[1276,58]], dots:[[730,114],[730,58],[1080,58],[700+30,58]],
    taps:[{pin:['u10','OUT'],to:[673,114]},{pin:['c2','+'],to:[730,114]},{pin:['mcu','VDD_3V3'],to:[730,58]},{pin:['esp32','3V3'],to:[1080,58]}] },
  { id:'scl', label:'I2C1_SCL', color:'#4ade80', points:[[178,606],[632,606],[632,560]], dots:[[178,606],[398,606],[598,606],[232,606]],
    taps:[{pin:['adxl','SCL'],to:[178,606]},{pin:['tmp117','SCL'],to:[398,606]},{pin:['ina226','SCL'],to:[598,606]},{pin:['rpu1','BOT'],to:[232,606]},{pin:['mcu','SCL'],to:[632,560]}] },
  { id:'sda', label:'I2C1_SDA', color:'#4ade80', points:[[214,624],[662,624],[662,560]], dots:[[214,624],[434,624],[634,624],[280,624]],
    taps:[{pin:['adxl','SDA'],to:[214,624]},{pin:['tmp117','SDA'],to:[434,624]},{pin:['ina226','SDA'],to:[634,624]},{pin:['rpu2','BOT'],to:[280,624]},{pin:['mcu','SDA'],to:[662,560]}] },
  { id:'pa9', label:'PA9 → J-GPIO.7', color:'#22d3ee', points:[[760,300],[760,248],[1330,248],[1330,180]], dots:[],
    taps:[{pin:['mcu','PA9'],to:[760,300]},{pin:['jgpio','PA9'],to:[1330,180]}] },
];
export const PIN_LABELS: PinLabel[] = [
  { pin:['j1','GND'], text:'GND' }, { pin:['d1','A'], text:'GND' },
  { pin:['u9','GND'], text:'GND' }, { pin:['u9','GND'], text:'GND' },
  { pin:['u10','GND'], text:'GND' }, { pin:['c1','-'], text:'GND' }, { pin:['c2','-'], text:'GND' },
  { pin:['cantrx','VCC'], text:'+3.3V', color:'#fb7185' }, { pin:['cantrx','GND'], text:'GND' },
  { pin:['rs485','VCC'], text:'+3.3V', color:'#fb7185' }, { pin:['rs485','GND'], text:'GND' },
  { pin:['adxl','VCC'], text:'+3.3V', color:'#fb7185' }, { pin:['adxl','GND'], text:'GND' },
  { pin:['tmp117','VCC'], text:'+3.3V', color:'#fb7185' }, { pin:['tmp117','GND'], text:'GND' },
  { pin:['ina226','GND'], text:'GND' },
  { pin:['rpu1','TOP'], text:'+3.3V', color:'#fb7185' }, { pin:['rpu2','TOP'], text:'+3.3V', color:'#fb7185' },
  { pin:['usbc','GND'], text:'GND' }, { pin:['cp2102','GND'], text:'GND' },
  { pin:['xt1','GND'], text:'GND' },
  { pin:['mcu','LED_DRV'], text:'LED_DRV → D2/D3/D4', color:'#f472b6' },
  { pin:['mcu','PA8_BUZZ'], text:'PA8 → BZ1', color:'#f472b6' },
  { pin:['mcu','ADC_IN'], text:'ADC1 ← 4-20mA TX', color:'#4ade80' },
  { pin:['esp32','EN'], text:'EN · RC RESET', color:'#a78bfa' },
  { pin:['esp32','GPIO16'], text:'GPIO16 → HDR', color:'#a78bfa' },
  { pin:['esp32','GPIO17'], text:'GPIO17 → HDR', color:'#a78bfa' },
  { pin:['leds','PWR'], text:'LED_PWR', color:'#f472b6' }, { pin:['leds','ACT'], text:'LED_ACT', color:'#f472b6' }, { pin:['leds','FAULT'], text:'LED_FAULT', color:'#f472b6' },
  { pin:['bz1','IN'], text:'BZ1 IN (PA8)', color:'#f472b6' },
  { pin:['jgpio','+3V3'], text:'+3V3', color:'#fb7185' }, { pin:['jgpio','GND'], text:'GND' },
  { pin:['jgpio','I2C_SCL'], text:'I2C_SCL', color:'#4ade80' }, { pin:['jgpio','I2C_SDA'], text:'I2C_SDA', color:'#4ade80' },
  { pin:['jgpio','CAN_STBY'], text:'CAN_STBY', color:'#a78bfa' }, { pin:['jgpio','ADC_IN'], text:'ADC_IN', color:'#4ade80' },
  { pin:['jgpio','PA10'], text:'PA10', color:'#22d3ee' },
];
export function routeNet(net: Net2): Pt[] {
  const A = pinByName(net.a[0], net.a[1]), B = pinByName(net.b[0], net.b[1]);
  const a2: Pt = [A.x + A.dir[0] * 26, A.y + A.dir[1] * 26];
  const b2: Pt = [B.x + B.dir[0] * 26, B.y + B.dir[1] * 26];
  const pts: Pt[] = [[A.x, A.y], a2];
  if (A.dir[1] === 0 && B.dir[1] === 0) { const mx = net.via ?? (a2[0] + b2[0]) / 2; pts.push([mx, a2[1]], [mx, b2[1]]); }
  else if (A.dir[0] === 0 && B.dir[0] === 0) { const my = net.via ?? (a2[1] + b2[1]) / 2; pts.push([a2[0], my], [b2[0], my]); }
  else if (A.dir[1] === 0) pts.push([b2[0], a2[1]]);
  else pts.push([a2[0], b2[1]]);
  pts.push(b2, [B.x, B.y]);
  // drop consecutive duplicates / collinear middles that are identical points
  return pts.filter((p, i, arr) => i === 0 || p[0] !== arr[i - 1][0] || p[1] !== arr[i - 1][1]);
}
export interface ConnInfo { netId: string; label: string; color: string; peers: string[] }
export function connectionsOf(compId: string): ConnInfo[] {
  const out: ConnInfo[] = [];
  NETS2.forEach(n => { if (n.a[0] === compId || n.b[0] === compId) out.push({ netId: n.id, label: n.label, color: n.color, peers: [n.a[0] === compId ? n.b[0] : n.a[0]] }); });
  TRUNKS.forEach(t => { const pins = t.taps.map(x => x.pin[0]); if (pins.includes(compId)) out.push({ netId: t.id, label: t.label, color: t.color, peers: [...new Set(pins.filter(p => p !== compId))] }); });
  PIN_LABELS.filter(l => l.pin[0] === compId).forEach(l => out.push({ netId: 'lbl:' + l.text, label: l.text, color: l.color || '#64748b', peers: [] }));
  return out;
}
export function netComps(netId: string): string[] {
  const n2 = NETS2.find(n => n.id === netId); if (n2) return [n2.a[0], n2.b[0]];
  const tr = TRUNKS.find(t => t.id === netId); if (tr) return [...new Set(tr.taps.map(t => t.pin[0]))];
  if (netId.startsWith('lbl:')) { const txt = netId.slice(4); return PIN_LABELS.filter(l => l.text === txt).map(l => l.pin[0]); }
  return [];
}
