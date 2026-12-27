"""Single source of truth for the NAUTILUS EDGE BOM.
Generates: hardware/bom/NAUTILUS_EDGE_BOM.csv, .xlsx, and frontend/src/lib/bomdata.ts.

Pricing model (re-priced 2026-12-27 line-by-line from Indian listings):
- Each row carries a direct INR unit price (no blanket USD conversion), a
  price-basis label, and a source note stating exactly where the figure came from.
- Basis values:
    "Live IN listing"                - current Indian seller listing, in stock at check
    "Live IN listing - range/size differs" / "IN listing - verify ..."
                                     - real INR listing, but stock/variant/range caveat applies
    "Estimate (USD x88)"             - no buyable qty-1 INR listing found; US qty-1 price x 88
    "Estimate - budget allowance"    - no live INR listing verified in this pass; retained allowance
- Nothing is presented as a verified live price unless a listing was actually found.
  Re-verify every price/stock with the supplier before ordering. Prices checked 2026-12-27.
Run: python3 scripts/generate_bom.py
"""
import csv, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
CHECKED = "checked 2026-12-27"
# ref, qty, category, part, manufacturer, mpn, package, key_spec,
# unit_inr, status, alternate, notes, price_basis, source
ROWS = [
 ("U1",1,"ICs & Modules","MCU STM32H7","STMicroelectronics","STM32H743VIT6","LQFP-100","480 MHz Cortex-M7, FDCAN, ADC+DMA",1703,"Verify pinout vs schematic","STM32F767VIT6","Confirm exact package/FT variant against PCB footprint before order","Live IN listing","Mouser India: STM32H743VIT6 Rs 1,703.48 @qty1 (On Order at check). RS India lists Rs 2,496.61 incl GST. ("+CHECKED+")"),
 ("U2",1,"ICs & Modules","ESP32-WROOM-32 module","Espressif","ESP32-WROOM-32E-N4","SMD module 18x16","Wi-Fi/BLE, UART console, antenna keep-out; 4 MB flash variant priced",258,"Shortlisted","ESP32-WROOM-32D","No copper under antenna area; module height drives enclosure","Live IN listing","KTRON India: ESP32-WROOM-32E-N4 Rs 257.50 incl GST, in stock. ("+CHECKED+")"),
 ("U3",1,"ICs & Modules","CAN FD transceiver","Texas Instruments","SN65HVD230DR","SOIC-8","CAN FD PHY, 3.3 V",355,"Shortlisted","TCAN1042GVDR","120 ohm termination at J2 (jumper)","Live IN listing","DigiKey India: SN65HVD230DR Rs 354.59 @qty1 (Rs 267.02 @10). ("+CHECKED+")"),
 ("U4",1,"ICs & Modules","RS-485 transceiver","Maxim/ADI","MAX3485ESA+","SOIC-8","Half-duplex Modbus RTU",744,"Shortlisted","SN65HVD485DR","DE direction from U1 GPIO","Live IN listing","element14 India: MAX3485ESA+ Rs 744.34 @qty1. KTRON lists Rs 143.90 but out of stock at check - if it restocks, this line drops ~Rs 600. ("+CHECKED+")"),
 ("U5",1,"Sensors","Temperature sensor","Texas Instruments","TMP117AIDR","SOT-23-5","+-0.1 degC I2C temp",664,"Shortlisted","TMP275","Engine-interface temperature","IN listing - VERIFY VARIANT","LionCircuits: TMP117AIDRVR Rs 663.77 - but that is the WSON-6 variant; BOM package is SOT-23-5 (TMP117AIDR). DigiKey India listed AIDRVR at Rs 598.24 (2019 page). Verify exact variant/package + footprint before ordering. ("+CHECKED+")"),
 ("U6",1,"Sensors","Power monitor","Texas Instruments","INA226AIDGSR","VSSOP-10 (DGS)","I2C bus V/I/power, Kelvin sense",298,"Shortlisted","INA219","Reads R1 shunt + bus via J-LOAD feed. Package corrected: INA226 is VSSOP-10 (DGS), there is no SOIC-8 INA226 - fix PCB footprint accordingly.","IN listing - STALE, re-verify","DigiKey India product-highlight (2017 page): INA226AIDGSR Rs 298.46. Mouser/DigiKey US qty-1 is $2.66 (~Rs 234 at Rs 88/$1). Price is stale - re-verify live before ordering. ("+CHECKED+")"),
 ("U7",1,"Sensors","Accelerometer","Analog Devices","ADXL345BCCZ","LGA-14","3-axis MEMS vibration",179,"Shortlisted","MPU-6050 (alt footprint)","Vibration RMS for health score","Live IN listing","Robu: ADXL345 bare LGA chip Rs 179 incl GST, in stock. ("+CHECKED+")"),
 ("U8",1,"ICs & Modules","USB-UART bridge","Silicon Labs","CP2102N-A01-GQFN28","QFN-28","USB-C debug console",211,"Verify - EOL, RE-SELECT","FT232RL (alt)","TX/RX to U1 DBG pins. WARNING: CP2102N-A01-GQFN28 is End-of-Life at Silicon Labs/Mouser - re-select the bridge at PCB layout (FT232RL alt) rather than designing in an EOL part.","Estimate (USD x88)","No buyable qty-1 INR listing found: Mouser India lists Rs 98.55 @73pcs min, EOL/out of stock. Robu generic CP2102 module (Rs 120, in stock) is a different part. Retained USD-base $2.40 x 88 = Rs 211 as a placeholder allowance only. ("+CHECKED+")"),
 ("U9",1,"Power","Isolated DC-DC 24->5V","Morny Sun / Hi-Link class","B2405S-1W (candidate)","SIP/DIP module","Isolated 5 V, 1 W class, 24 V input",107,"Verify isolation rating","B2405S-2W (2 W class)","Verify isolation voltage + pinout vs datasheet. Do NOT substitute B0505S-1W - that is a 5 V-input part and will not run from the 24 V rail.","Live IN listing","Robu: K-CUT B2405S-1W Rs 107 incl GST (verify stock when ordering). Roboway lists B2405S-1WR3 at Rs 65 excl GST in stock. ("+CHECKED+")"),
 ("U10",1,"Power","LDO 3.3V","Diodes Inc.","AP2112K-3.3TRG1","SOT-23-5 (SOT-25)","5 V->3.3 V, 600 mA class",27,"Shortlisted","TLV1117-33","C2 10uF on output. Package corrected vs datasheet: AP2112K-3.3TRG1 is SOT-23-5/SC-74A, not SOT-223 - verify footprint.","Live IN listing","DigiKey India: AP2112K-3.3TRG1 Rs 27.13 @qty1, in stock. element14 India Rs 19.53 @5+. ("+CHECKED+")"),
 ("D1",1,"Power","TVS diode 24V","Littelfuse","SMBJ24A","SMB","24 V standoff transient clamp",3,"Verify clamp vs fuse","SMBJ26A","Coordinate with F1 rating","Live IN listing","Evelta: SMBJ24A Rs 2.90 incl GST @qty1 (JD brand, Mumbai warehouse). Genuine Littelfuse via element14 India cut-tape is ~Rs 15/pc at low qty. ("+CHECKED+")"),
 ("F1",1,"Power","Fuse + holder, slow-blow","Littelfuse","0312025 (candidate)","5x20 / SMD holder","2 A slow-blow class",79,"Verify rating at bring-up","02152xx SMD","Size final rating from measured load","Estimate - budget allowance","Retained budgetary allowance - no live INR listing verified in this pass. Included holder. ("+CHECKED+")"),
 ("Q1",1,"Power","Reverse-polarity PMOS","onsemi","IRLML6402 (candidate)","SOT-23","P-ch MOSFET -20V class",53,"Verify","AO3401","Gate protection resistor R-GATE in passives kit","Estimate - budget allowance","Retained budgetary allowance - no live INR listing verified in this pass. ("+CHECKED+")"),
 ("Y1",1,"ICs & Modules","HSE crystal 25 MHz","Abracon","ABM3-25.000MHZ (candidate)","3225 SMD","STM32 HSE crystal",31,"Verify","8 MHz alt (check HSE config)","Load caps C3/C4 18 pF in ceramics kit","Estimate - budget allowance","Retained budgetary allowance - no live INR listing verified in this pass. ("+CHECKED+")"),
 ("C1",1,"Passives","Electrolytic 470uF 35V","Nichicon/Cheapatronics","UHE1V471MHD (candidate)","Radial dia.10","5 V rail bulk",48,"Verify","470uF/25V alt","Height check vs enclosure","Estimate - budget allowance","Retained budgetary allowance - no live INR listing verified in this pass. ("+CHECKED+")"),
 ("C2, C3, C4",3,"Passives","Ceramic caps kit (10uF / 100nF / 18pF)","Murata","GRM188R61E106KA73 + 100nF","0805","Decoupling + crystal load",106,"Shortlisted","","Line covers the 3 placed caps; buy reel extras","Estimate - budget allowance","Retained budgetary allowance - no live INR listing verified in this pass. (Unit price is per placed capacitor.) ("+CHECKED+")"),
 ("RPU1-2, R-KIT",6,"Passives","Resistor kit 0805 (4k7 pull-ups, LED/gate Rs)","Yageo","RC0805FR-074K7L etc.","0805","4k7 I2C pull-ups x2 + series Rs",132,"Shortlisted","","Includes LED series resistors + MOSFET gate R","Estimate - budget allowance","Retained budgetary allowance (includes spares/extras) - no live INR listing verified in this pass. (Unit price is per placed resistor.) ("+CHECKED+")"),
 ("R1",1,"Sensors","Current shunt 2mohm 3W","Bourns / Vishay","CSS2H-2512R002F (candidate)","2512","Kelvin 4-terminal sense",75,"Verify value vs load","1mohm / 5mohm variants","Final mohm from measured full-load current","Estimate - budget allowance","Retained budgetary allowance - no live INR listing verified in this pass. ("+CHECKED+")"),
 ("D2-D4",3,"Passives","Status LEDs 0805 (G/A/R)","Kingbright","APT2012 series","0805","PWR/ACT/FAULT indication",13,"Shortlisted","","Each with series R from kit","Estimate - budget allowance","Retained budgetary allowance - no live INR listing verified in this pass. (Unit price is per LED.) ("+CHECKED+")"),
 ("J1",1,"Connectors","Power terminal 2-pos 5.08mm","Phoenix/DEGSON","KF301-2P-5.08 (candidate)","Screw terminal","24 V IN",9,"Shortlisted","","Green, wire-entry direction per mech drawing","Live IN listing","Robu: KF301 2-pin 5.08mm screw terminal Rs 9 incl GST @qty1 (Rs 7 @10+), in stock. ("+CHECKED+")"),
 ("J2, J3",2,"Connectors","Bus terminals 2-pos (CAN/RS-485)","DEGSON","KF301-2P-5.08","Screw terminal","CAN + Modbus segments",9,"Shortlisted","","Blue; J2 carries 120 ohm term jumper","Live IN listing","Robu: KF301 2-pin 5.08mm screw terminal Rs 9 incl GST each, in stock. ("+CHECKED+")"),
 ("J-USB",1,"Connectors","USB-C receptacle","Generic 16-pin SMD","KSTC0844-class","SMD USB-C","Debug console",6,"Verify footprint","","Mid-mount height vs enclosure cutout","Live IN listing","KTRON India: 16-pin USB-C SMD receptacle Rs 5.55 incl GST @qty1 tier (listing min order qty 4), in stock. Priced as generic 16-pin class; verify against final footprint. ("+CHECKED+")"),
 ("J-SWD",1,"Connectors","SWD header 6-pin 1.27mm","Generic","Consolidated 6-pin","1.27 mm","Programming/debug",22,"Shortlisted","","SWDIO/SWCLK/GND/3V3","Estimate - budget allowance","Retained budgetary allowance - no live INR listing verified in this pass. ("+CHECKED+")"),
 ("J-GPIO",1,"Connectors","Expansion header 12-pin","Generic","BLS-12 silkscreen kit","2.54 mm","Breakout/test",35,"Shortlisted","","Labelled nets per schematic","Estimate - budget allowance","Retained budgetary allowance - no live INR listing verified in this pass. ("+CHECKED+")"),
 ("SW1",1,"Connectors","Reset tact switch","Omron","B3U-1000P (candidate)","SMD tact","NRST",18,"Shortlisted","","","Estimate - budget allowance","Retained budgetary allowance - no live INR listing verified in this pass. ("+CHECKED+")"),
 ("BZ1",1,"Connectors","Buzzer 5V piezo","Murata/CUI","PKM13EPY4001 (candidate)","SMD piezo","Audible fault alarm",97,"Verify drive","Magnetic buzzer + driver","Check SPL + drive current","Estimate - budget allowance","Retained budgetary allowance - no live INR listing verified in this pass. ("+CHECKED+")"),
 ("PS1",1,"Sensors (external)","Pressure transmitter 4-20mA","Generic industrial","CYG171-class (candidate)","Process thread","0-10 bar, 4-20 mA loop",3463,"Verify medium/pressure range","0-16 bar variant","Marine-rated candidate - verify datasheet + range vs engine","Live IN listing - RANGE DIFFERS","Robu: Pro-Range PR15C-PAS-100 4-20mA transmitter Rs 3,463 incl GST in stock - but that part is 0-10 MPa whereas the BOM candidate is 0-10 bar. Price is for the transmitter class only; select range/medium for the engine before ordering. IndiaMART Danfoss MBS 3000 listed Rs 3,600 corroborates the class price. ("+CHECKED+")"),
 ("TS1",1,"Sensors (external)","Engine temp probe PT100/NTC","Generic","PT100 probe w/ cable","Probe","Coolant/oil temperature",129,"Verify","NTC 10k probe","Interface divider/conditioning TBD at bring-up","Live IN listing","Robu: PT100-S waterproof probe (1m cable, SS pole) Rs 129 incl GST, in stock. Probe only - signal conditioning is extra/TBD. ("+CHECKED+")"),
 ("PCB1",1,"PCB & Mechanical","PCB fab 110x80mm 2-layer ENIG","Indian fab (LionCircuits-class)","Custom design (KiCad gate)","110x80 FR4","Node carrier (this design package)",160,"pending KiCad layout+ERC","4-layer spin if EMC demands","Budgetary per-piece at 5-pc fab quantity. No Gerbers exist yet (KiCad gate), so no exact fab quote is possible.","Estimate - fab-class budget","Based on LionCircuits-class (Bengaluru) market comparisons: 2-layer 100x100mm approx Rs 600 per 5 pcs (HASL). Budgeted Rs 160/pc for 110x80 ENIG at 5 pcs, excl shipping/GST - confirm by instant quote once Gerbers exist. ("+CHECKED+")"),
 ("ENC1",1,"PCB & Mechanical","Enclosure IP65 + DIN bracket","Generic IP65 box","IP65 ABS box (Robu R260513-class)","IP65 box","Node housing",249,"Verify cutouts","Smaller box if height allows","USB-C + gland positions from mech sketch","Live IN listing - SIZE DIFFERS","Robu: IP65 ABS junction box 115x90x55mm (inner) Rs 249 incl GST, in stock. BOM candidate was 150x110x70 - verify the 110x80 PCB, glands and DIN bracket fit the priced box before purchase. ("+CHECKED+")"),
 ("MECH1",1,"PCB & Mechanical","Standoffs, screws, cable glands M12x2","Generic","Kit","M3 + M12 glands","Mounting + cable entry",317,"Shortlisted","","","Estimate - budget allowance","Retained budgetary allowance - no live INR listing verified in this pass. ("+CHECKED+")"),
 ("CABLE1",1,"PCB & Mechanical","Harness: CAN + RS485 + power (2m)","Generic","Custom harness","-","Bench/field interconnect",264,"Shortlisted","","Twisted pair for CAN/485","Estimate - budget allowance","Retained budgetary allowance - no live INR listing verified in this pass. ("+CHECKED+")"),
 ("LAB1",1,"Lab / one-time","STM32 Nucleo dev board","STMicroelectronics","NUCLEO-F767ZI","Dev board","Bring-up reference + on-target firmware test",3879,"Buy 1 for bring-up","NUCLEO-H743ZI2","One-time lab item - excluded from per-unit cost","IN listing - OUT OF STOCK","Chiptronicx (India): NUCLEO-F767ZI Rs 3,878.66 incl GST, out of stock at check. RS India lists Rs 7,010.21 incl GST; ST eStore US lists $34.39. Budget uses the Chiptronicx figure - if ordering via RS India add approx Rs 3,131. ("+CHECKED+")"),
 ("LAB2",1,"Lab / one-time","ESP32 DevKit","Espressif","ESP32-DevKitC-32E","Dev board","Radio node bring-up",1129,"Buy 1 for bring-up","","One-time lab item","Live IN listing","Robu: official Espressif ESP32-DevKitC-32E Rs 1,129 incl GST, in stock. Robu generic ESP32-WROOM-32 dev board at Rs 462 is a lower-cost alternative. ("+CHECKED+")"),
 ("LAB3",1,"Lab / one-time","Bench kit: PSU, USB cables, logic analyser","Generic","Kit","Lab","24V bench testing + protocol debug",4136,"Buy once","Saleae-clone logic analyser","One-time lab item","Estimate - budget allowance","Retained budgetary allowance for bench PSU + cables + logic analyser - no itemised INR listing verified in this pass. ("+CHECKED+")"),
]
LAB = "Lab / one-time"
USD_TO_INR = 88  # only used where a row's source note states a USDx88 derivation (U8)
def main():
    bomdir = ROOT/"hardware"/"bom"; bomdir.mkdir(parents=True, exist_ok=True)
    hdrs = ["Ref","Qty","Category","Part","Manufacturer","MPN","Package","Key Specification","Unit Est INR","Line Est INR","Price Basis","Source","Status","Alternate","Notes"]
    unit_total = sum(r[1]*r[8] for r in ROWS if r[2]!=LAB)
    lab_total = sum(r[1]*r[8] for r in ROWS if r[2]==LAB)
    # CSV
    csvpath = bomdir/"NAUTILUS_EDGE_BOM.csv"
    with open(csvpath,"w",newline="") as f:
        w=csv.writer(f)
        w.writerow(hdrs)
        for r in ROWS:
            w.writerow([r[0],r[1],r[2],r[3],r[4],r[5],r[6],r[7],r[8],r[1]*r[8],r[12],r[13],r[9],r[10],r[11]])
        w.writerow(["TOTAL (per unit, excl. lab)","","","","","","","","",unit_total,"","","Budgetary - verify each line's Price Basis/Source before ordering","","Note: excludes assembly, shipping, taxes, calibration"])
        w.writerow(["TOTAL (lab one-time)","","","","","","","","",lab_total,"","","","",""])
    # XLSX
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    wb=Workbook(); ws=wb.active; ws.title="NAUTILUS EDGE BOM"
    head=PatternFill("solid", fgColor="0A3450"); thin=Side(style="thin", color="B0BEC5"); border=Border(left=thin,right=thin,top=thin,bottom=thin)
    ws.append(["NAUTILUS EDGE - Bill of Materials (prototype node) - Indian-market pricing checked 2026-12-27; see Price Basis/Source per line - VERIFY BEFORE ORDERING"])
    ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=len(hdrs))
    ws["A1"].font=Font(bold=True,size=13,color="06283D")
    ws.append(hdrs)
    for c in range(1,len(hdrs)+1):
        cell=ws.cell(row=2,column=c); cell.font=Font(bold=True,color="FFFFFF"); cell.fill=head; cell.alignment=Alignment(horizontal="center",wrap_text=True); cell.border=border
    for r in ROWS:
        ws.append([r[0],r[1],r[2],r[3],r[4],r[5],r[6],r[7],r[8],r[1]*r[8],r[12],r[13],r[9],r[10],r[11]])
        row=ws.max_row
        for c in range(1,len(hdrs)+1):
            cell=ws.cell(row=row,column=c); cell.border=border; cell.alignment=Alignment(vertical="center",wrap_text=(c in (8,11,12,15)))
            if c in (9,10): cell.number_format='"Rs"#,##0'
    ws.append(["TOTAL per unit (excl. lab items)","","","","","","","",unit_total,"","","","Excludes assembly/shipping/tax/calibration",""])
    ws.append(["TOTAL lab one-time","","","","","","","",lab_total,"","","","",""])
    # totals rows: price sits in column I (Unit) for these two rows - move display to J for consistency with lines
    for rr in (ws.max_row-1, ws.max_row):
        ws.cell(row=rr,column=9).value=None
        ws.cell(row=rr,column=10).value=unit_total if rr==ws.max_row-1 else lab_total
        for c in range(1,len(hdrs)+1):
            cell=ws.cell(row=rr,column=c); cell.font=Font(bold=True); cell.fill=PatternFill("solid",fgColor="DDEBF7"); cell.border=border
            if c==10: cell.number_format='"Rs"#,##0'
    widths=[13,6,17,34,20,28,17,36,13,13,24,52,19,24,42]
    for i,wd in enumerate(widths,1): ws.column_dimensions[get_column_letter(i)].width=wd
    ws.freeze_panes="A3"; ws.auto_filter.ref=f"A2:O{2+len(ROWS)}"
    ws.sheet_properties.pageSetUpPr.fitToPage=True; ws.page_setup.orientation="landscape"; ws.page_setup.fitToWidth=1; ws.page_setup.fitToHeight=0
    ws.print_title_rows="1:2"
    wb.save(bomdir/"NAUTILUS_EDGE_BOM.xlsx")
    # TS data for frontend
    ts = "/* AUTO-GENERATED from scripts/generate_bom.py - edit there, then regenerate. Prices: INR per row; see basis/source fields. Checked 2026-12-27. */\n"
    ts += "export interface BOMRow { ref:string; qty:number; cat:string; part:string; mfr:string; mpn:string; pkg:string; spec:string; unit:number; status:string; alt:string; notes:string; basis:string; source:string }\n"
    ts += "export const BOM_ROWS: BOMRow[] = " + json.dumps([
        {"ref":r[0],"qty":r[1],"cat":r[2],"part":r[3],"mfr":r[4],"mpn":r[5],"pkg":r[6],"spec":r[7],"unit":r[8],"status":r[9],"alt":r[10],"notes":r[11],"basis":r[12],"source":r[13]} for r in ROWS], indent=1, ensure_ascii=False) + ";\n"
    out = ROOT/"frontend"/"src"/"lib"/"bomdata.ts"; out.write_text(ts)
    total_parts=sum(r[1] for r in ROWS if r[2]!=LAB)
    live=sum(1 for r in ROWS if r[12].startswith("Live IN"))
    flagged=sum(1 for r in ROWS if r[12].startswith("IN listing"))
    est=len(ROWS)-live-flagged
    print(f"rows={len(ROWS)} per-unit=INR {unit_total} lab=INR {lab_total} parts_per_unit={total_parts} basis: live={live} in-listing-flagged={flagged} estimate={est}")
    print("wrote", csvpath, bomdir/"NAUTILUS_EDGE_BOM.xlsx", out)
if __name__=="__main__": main()
