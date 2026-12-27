# NAUTILUS EDGE — Bill of Materials
**Canonical files (generated — do not hand-edit; edit `scripts/generate_bom.py` and regenerate):**
- `NAUTILUS_EDGE_BOM.csv` — 35 lines, machine-readable, totals row included
- `NAUTILUS_EDGE_BOM.xlsx` — formatted workbook (filters, frozen header, landscape print-fit, totals)
- Interactive page: frontend **Bill of Materials** (`#bom`), data in `frontend/src/lib/bomdata.ts` (auto-generated)

**Regenerate:** `python3 scripts/generate_bom.py`

## Headline numbers (budgetary, 1-off planning estimates — verify before ordering)
- **Per-unit BOM cost: $102.35** (32 lines, 42 parts/node) — excludes assembly, shipping, taxes, calibration
- **Lab one-time: $82.00** (Nucleo-F767ZI, ESP32-DevKitC, bench kit)
- Largest lines: external pressure transmitter $18, STM32H743 $13.50, enclosure $8.50, PCB fab (5-pc rate) $6, temp probe $5.50

## Notes
- Refs align with the circuit schematic + 3D PCB pages (U1 STM32H7, U2 ESP32-WROOM-32E, U3 CAN FD, U4 RS-485, U5 TMP117, U6 INA226, U7 ADXL345, U8 CP2102N, U9 DC-DC, U10 LDO).
- `prototype_bom.csv` is the earlier 11-line draft, superseded by this BOM.
- Every MPN marked "Verify …" must be checked against its datasheet + KiCad footprint in the ERC gate before purchase. Prices are planning estimates only.
