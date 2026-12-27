# KiCad project (nautilus-edge.kicad_pro to be created in KiCad 8+)
Status: schematic architecture + BOM + pin mapping drafted (`../docs/`, `../bom/`). Layout intentionally NOT claimed complete: create the project, place U1-U10 per BOM, run ERC, then layout with 24V power pour separated from analog, CAN diff-pair routing, and DRC. Export Gerbers + 3D STEP only after DRC clean. This is an engineering-review gate, not a formality.

## 3D web visualization (added)
An interactive browser model of this board lives in the frontend as **PCB 3D Design**
(`frontend/src/lib/pcbModel.ts` + `frontend/src/pages/pcb3d.tsx`, Three.js, lazy-loaded):
orbit/zoom, exploded view, X-ray board, per-component focus from the BOM, and screenshots in
`docs/pcb-3d-view.png` / `docs/pcb-3d-exploded.png` / `docs/pcb-3d-orbit.png`.
It is a representative visualization of the BOM/pin-map above — geometry only, **not** a KiCad
layout and not fabrication data. The ERC→layout→DRC→Gerber gate above still applies unchanged.
