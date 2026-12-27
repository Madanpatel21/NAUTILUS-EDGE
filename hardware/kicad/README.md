# KiCad project (nautilus-edge.kicad_pro to be created in KiCad 8+)
Status: schematic architecture + BOM + pin mapping drafted (`../docs/`, `../bom/`). Layout intentionally NOT claimed complete: create the project, place U1-U10 per BOM, run ERC, then layout with 24V power pour separated from analog, CAN diff-pair routing, and DRC. Export Gerbers + 3D STEP only after DRC clean. This is an engineering-review gate, not a formality.

## 3D web visualization (added)
An interactive browser model of this board lives in the frontend as **PCB 3D Design**
(`frontend/src/lib/pcbModel.ts` + `frontend/src/pages/pcb3d.tsx`, Three.js, lazy-loaded):
orbit/zoom, exploded view, X-ray board, per-component focus from the BOM, and screenshots in
`docs/pcb-3d-view.png` / `docs/pcb-3d-exploded.png` / `docs/pcb-3d-orbit.png`.
It is a representative visualization of the BOM/pin-map above — geometry only, **not** a KiCad
layout and not fabrication data. The ERC→layout→DRC→Gerber gate above still applies unchanged.

## Circuit schematic web version (added)
An interactive schematic of the same board is in the frontend as **Circuit Schematic**
(`frontend/src/lib/schematic.ts` + `frontend/src/pages/circuit.tsx`): pin-accurate auto-routed nets,
+24V→5V→3.3V power chain, I2C sensor bus with pull-ups, CAN FD / RS-485, ESP32, USB-UART/SWD debug.
Click any block or wire to highlight its nets; section zoom presets (Power/Core/Comms/Sensors) included.
Screenshots: `docs/circuit-view.png`, `docs/circuit-core.png`, `docs/circuit-selected.png`.
Like the 3D viewer, this is a design-review concept generated from the BOM/pin-map — not a KiCad
schematic export or fabrication netlist. The ERC gate above still applies.
