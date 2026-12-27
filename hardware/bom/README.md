# NAUTILUS EDGE — Bill of Materials
**Canonical files (generated — do not hand-edit; edit `scripts/generate_bom.py` and regenerate):**
- `NAUTILUS_EDGE_BOM.csv` — 35 lines, machine-readable, totals row included
- `NAUTILUS_EDGE_BOM.xlsx` — formatted workbook (filters, frozen header, landscape print-fit, totals)
- Interactive page: frontend **Bill of Materials** (`#bom`), data in `frontend/src/lib/bomdata.ts` (auto-generated)

**Regenerate:** `python3 scripts/generate_bom.py`

## Pricing basis (re-priced 27 Dec 2026 from actual Indian listings)
Every row now carries its own INR unit price plus a **Price Basis** and **Source** — there is no
longer a blanket USD×88 conversion. Of the 35 lines:

- **Live IN listing** (15 lines) — a current Indian seller page was found and priced on 2026-12-27
  (Robu, KTRON, Mouser/DigiKey/element14 India, Evelta). Most are incl. GST; distributor prices are
  qty-1 tier. PS1 and ENC1 are live listings whose range/size differs from the BOM candidate — flagged.
- **IN listing — verify** (3 lines) — a real INR listing exists but with a caveat: U5 TMP117 (WSON-6
  variant priced; BOM package is SOT-23-5), U6 INA226 (DigiKey India figure is from a 2017 page —
  re-verify live), LAB1 NUCLEO-F767ZI (Chiptronicx ₹3,879 incl. GST but out of stock; RS India ₹7,010).
- **Estimate** (17 lines) — no verified live INR listing was found in this pass, so a flagged budget
  allowance is retained (U8 CP2102N is EOL — allowance is a placeholder pending re-selection; PCB1 is
  a fab-class budget from LionCircuits-comparable rates because no Gerbers exist yet). Estimates are
  never presented as live prices.

Prices and stock change — re-verify every line with the named supplier before ordering.

## Headline numbers (INR, 1-off quantities, checked 2026-12-27)
- **Per-unit BOM cost: ₹10,771** (32 lines, 42 parts/node) — excludes assembly, shipping, taxes, calibration
- **Lab one-time: ₹9,144** (Nucleo-F767ZI, ESP32-DevKitC-32E, bench kit)
- Largest lines: pressure transmitter ₹3,463 (Robu 4–20 mA class — range differs, see PS1 source),
  STM32H743 ₹1,703 (Mouser India), ESP32 DevKit is lab-side, MAX3485 ₹744 (element14 India; KTRON
  lists ₹144 but was out of stock), TMP117 ₹664 (variant caveat), resistor kit allowance ₹792

## Engineering corrections made during re-pricing
- **U6 INA226**: package corrected to VSSOP-10 (DGS) / MPN INA226AIDGSR — there is no SOIC-8 INA226.
- **U10 AP2112K-3.3TRG1**: package corrected to SOT-23-5 (SC-74A), not SOT-223.
- **U9 DC-DC**: specified as B2405S-1W (24 V → 5 V). B0505S-1W is a 5 V-input part — do not substitute.
- **U8 CP2102N-A01-GQFN28**: End-of-Life — re-select the USB-UART bridge at PCB layout (FT232RL alt).
- **U2**: priced variant named explicitly — ESP32-WROOM-32E-N4 (4 MB flash).

## Notes
- Refs align with the circuit schematic + 3D PCB pages (U1 STM32H7, U2 ESP32-WROOM-32E, U3 CAN FD, U4 RS-485, U5 TMP117, U6 INA226, U7 ADXL345, U8 CP2102N, U9 DC-DC, U10 LDO).
- `prototype_bom.csv` is the earlier 11-line draft, superseded by this BOM.
- Every MPN marked "Verify …" must be checked against its datasheet + KiCad footprint in the ERC gate before purchase.
