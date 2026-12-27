"""Single source of truth for the NAUTILUS EDGE BOM.
Generates: hardware/bom/NAUTILUS_EDGE_BOM.csv, .xlsx, and frontend/src/lib/bomdata.ts.
Prices are BUDGETARY 1-off planning estimates. Row prices below are USD-base figures
converted to INR at USD_TO_INR (planning rate) for all outputs — verify with suppliers
(Robu / Electronica / Amazon.in / DigiKey IN / local Bengaluru market) before ordering.
Run: python3 scripts/generate_bom.py"""
import csv, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
# ref, qty, category, part, manufacturer, mpn, package, key_spec, unit_usd, status, alternate, notes
ROWS = [
 ("U1",1,"ICs & Modules","MCU STM32H7","STMicroelectronics","STM32H743VIT6","LQFP-100","480 MHz Cortex-M7, FDCAN, ADC+DMA",13.50,"Verify pinout vs schematic","STM32F767VIT6","Confirm exact package/FT variant against PCB footprint before order"),
 ("U2",1,"ICs & Modules","ESP32-WROOM-32 module","Espressif","ESP32-WROOM-32E","SMD module 18×16","Wi-Fi/BLE, UART console, antenna keep-out",4.20,"Shortlisted","ESP32-WROOM-32D","No copper under antenna area; module height drives enclosure"),
 ("U3",1,"ICs & Modules","CAN FD transceiver","Texas Instruments","SN65HVD230DR","SOIC-8","CAN FD PHY, 3.3 V",2.10,"Shortlisted","TCAN1042GVDR","120 Ω termination at J2 (jumper)"),
 ("U4",1,"ICs & Modules","RS-485 transceiver","Maxim/ADI","MAX3485ESA+","SOIC-8","Half-duplex Modbus RTU",1.60,"Shortlisted","SN65HVD485DR","DE direction from U1 GPIO"),
 ("U5",1,"Sensors","Temperature sensor","Texas Instruments","TMP117AIDR","SOT-23-5","±0.1 °C I2C temp",3.40,"Shortlisted","TMP275","Engine-interface temperature"),
 ("U6",1,"Sensors","Power monitor","Texas Instruments","INA226AID","SOIC-8","I2C bus V/I/power, Kelvin sense",2.80,"Shortlisted","INA219","Reads R1 shunt + bus via J-LOAD feed"),
 ("U7",1,"Sensors","Accelerometer","Analog Devices","ADXL345BCCZ","LGA-14","3-axis MEMS vibration",3.10,"Shortlisted","MPU-6050 (alt footprint)","Vibration RMS for health score"),
 ("U8",1,"ICs & Modules","USB-UART bridge","Silicon Labs","CP2102N-A01-GQFN28","QFN-28","USB-C debug console",2.40,"Verify","FT232RL (alt)","TX/RX to U1 DBG pins"),
 ("U9",1,"Power","Isolated DC-DC 24→5V","RECOM / Morny Sun","R-50505S (candidate)","SIP/DIP module","Isolated 5 V, 1 W class",3.20,"Verify isolation rating","B0505S-1W","Verify isolation voltage + pinout vs datasheet"),
 ("U10",1,"Power","LDO 3.3V","Diodes Inc.","AP2112K-3.3TRG1","SOT-223","5 V→3.3 V, 600 mA class",0.55,"Shortlisted","TLV1117-33","C2 10µF on output"),
 ("D1",1,"Power","TVS diode 24V","Littelfuse","SMBJ24A","SMB","24 V standoff transient clamp",0.45,"Verify clamp vs fuse","SMBJ26A","Coordinate with F1 rating"),
 ("F1",1,"Power","Fuse + holder, slow-blow","Littelfuse","0312025 (candidate)","5×20 / SMD holder","2 A slow-blow class",0.90,"Verify rating at bring-up","02152xx SMD","Size final rating from measured load"),
 ("Q1",1,"Power","Reverse-polarity PMOS","onsemi","IRLML6402 (candidate)","SOT-23","P-ch MOSFET −20V class",0.60,"Verify","AO3401","Gate protection resistor R-GATE in passives kit"),
 ("Y1",1,"ICs & Modules","HSE crystal 25 MHz","Abracon","ABM3-25.000MHZ (candidate)","3225 SMD","STM32 HSE crystal",0.35,"Verify","8 MHz alt (check HSE config)","Load caps C3/C4 18 pF in ceramics kit"),
 ("C1",1,"Passives","Electrolytic 470µF 35V","Nichicon/Cheapatronics","UHE1V471MHD (candidate)","Radial Ø10","5 V rail bulk",0.55,"Verify","470µF/25V alt","Height check vs enclosure"),
 ("C2, C3, C4",3,"Passives","Ceramic caps kit (10µF / 100nF / 18pF)","Murata","GRM188R61E106KA73 + 100nF","0805","Decoupling + crystal load",1.20,"Shortlisted","","Line covers the 3 placed caps; buy reel extras"),
 ("RPU1-2, R-KIT",6,"Passives","Resistor kit 0805 (4k7 pull-ups, LED/gate Rs)","Yageo","RC0805FR-074K7L etc.","0805","4k7 I2C pull-ups ×2 + series Rs",1.50,"Shortlisted","","Includes LED series resistors + MOSFET gate R"),
 ("R1",1,"Sensors","Current shunt 2mΩ 3W","Bourns / Vishay","CSS2H-2512R002F (candidate)","2512","Kelvin 4-terminal sense",0.85,"Verify value vs load","1mΩ / 5mΩ variants","Final mΩ from measured full-load current"),
 ("D2-D4",3,"Passives","Status LEDs 0805 (G/A/R)","Kingbright","APT2012 series","0805","PWR/ACT/FAULT indication",0.15,"Shortlisted","","Each with series R from kit"),
 ("J1",1,"Connectors","Power terminal 2-pos 5.08mm","Phoenix/DEGSON","KF301-2P-5.08 (candidate)","Screw terminal","24 V IN",0.45,"Shortlisted","","Green, wire-entry direction per mech drawing"),
 ("J2, J3",2,"Connectors","Bus terminals 2-pos (CAN/RS-485)","DEGSON","KF301-2P-5.08","Screw terminal","CAN + Modbus segments",0.45,"Shortlisted","","Blue; J2 carries 120 Ω term jumper"),
 ("J-USB",1,"Connectors","USB-C receptacle","Amphenol","USB4105-GF-A (candidate)","SMD USB-C","Debug console",0.85,"Verify footprint","Generic USB-C 16-pin","Mid-mount height vs enclosure cutout"),
 ("J-SWD",1,"Connectors","SWD header 6-pin 1.27mm","Generic","Consolidated 6-pin","1.27 mm","Programming/debug",0.25,"Shortlisted","","SWDIO/SWCLK/GND/3V3"),
 ("J-GPIO",1,"Connectors","Expansion header 12-pin","Generic","BLS-12 silkscreen kit","2.54 mm","Breakout/test",0.40,"Shortlisted","","Labelled nets per schematic"),
 ("SW1",1,"Connectors","Reset tact switch","Omron","B3U-1000P (candidate)","SMD tact","NRST",0.20,"Shortlisted","",""),
 ("BZ1",1,"Connectors","Buzzer 5V piezo","Murata/CUI","PKM13EPY4001 (candidate)","SMD piezo","Audible fault alarm",1.10,"Verify drive","Magnetic buzzer + driver","Check SPL + drive current"),
 ("PS1",1,"Sensors (external)","Pressure transmitter 4-20mA","Generic industrial","CYG171-class (candidate)","Process thread","0-10 bar, 4-20 mA loop",18.00,"Verify medium/pressure range","0-16 bar variant","Marine-rated candidate — verify datasheet + range vs engine"),
 ("TS1",1,"Sensors (external)","Engine temp probe PT100/NTC","Generic","PT100 probe w/ cable","Probe","Coolant/oil temperature",5.50,"Verify","NTC 10k probe","Interface divider/conditioning TBD at bring-up"),
 ("PCB1",1,"PCB & Mechanical","PCB fab 110×80mm 2-layer ENIG","JLCPCB-class fab","Custom design (KiCad gate)","110×80 FR4","Node carrier (this design package)",6.00,"⛔ pending KiCad layout+ERC","4-layer spin if EMC demands","Budgetary per-piece at 5-pc fab quantity"),
 ("ENC1",1,"PCB & Mechanical","Enclosure IP65 + DIN bracket","Generic IP65 box","150×110×70 candidate","IP65 box","Node housing",8.50,"Verify cutouts","Smaller box if height allows","USB-C + gland positions from mech sketch"),
 ("MECH1",1,"PCB & Mechanical","Standoffs, screws, cable glands M12×2","Generic","Kit","M3 + M12 glands","Mounting + cable entry",3.60,"Shortlisted","",""),
 ("CABLE1",1,"PCB & Mechanical","Harness: CAN + RS485 + power (2m)","Generic","Custom harness","—","Bench/field interconnect",3.00,"Shortlisted","","Twisted pair for CAN/485"),
 ("LAB1",1,"Lab / one-time","STM32 Nucleo dev board","STMicroelectronics","NUCLEO-F767ZI","Dev board","Bring-up reference + on-target firmware test",26.00,"Buy 1 for bring-up","NUCLEO-H743ZI2","One-time lab item — excluded from per-unit cost"),
 ("LAB2",1,"Lab / one-time","ESP32 DevKit","Espressif","ESP32-DevKitC","Dev board","Radio node bring-up",9.00,"Buy 1 for bring-up","","One-time lab item"),
 ("LAB3",1,"Lab / one-time","Bench kit: PSU, USB cables, logic analyser","Generic","Kit","Lab","24V bench testing + protocol debug",47.00,"Buy once","Saleae-clone logic analyser","One-time lab item"),
]
LAB = "Lab / one-time"
USD_TO_INR = 88  # planning conversion rate 1 USD = 88 INR (state-your-rate, not a live quote)
def money(x): return int(round(float(x) * USD_TO_INR))  # USD-base -> INR (whole rupees)
def inr(usd): return int(round(float(usd) * USD_TO_INR))
def main():
    bomdir = ROOT/"hardware"/"bom"; bomdir.mkdir(parents=True, exist_ok=True)
    # CSV
    csvpath = bomdir/"NAUTILUS_EDGE_BOM.csv"
    with open(csvpath,"w",newline="") as f:
        w=csv.writer(f)
        w.writerow(["Ref","Qty","Category","Part","Manufacturer","MPN","Package","Key Specification","Unit Est INR","Line Est INR","Status","Alternate","Notes"])
        for r in ROWS:
            w.writerow([r[0],r[1],r[2],r[3],r[4],r[5],r[6],r[7],inr(r[8]),r[1]*inr(r[8]),r[9],r[10],r[11]])
        unit_total=sum(r[1]*inr(r[8]) for r in ROWS if r[2]!=LAB); lab_total=sum(r[1]*inr(r[8]) for r in ROWS if r[2]==LAB)
        w.writerow(["TOTAL (per unit, excl. lab)","","","","","","","","",unit_total,"Budgetary — verify before ordering","","Note: excludes assembly, shipping, taxes, calibration"])
        w.writerow(["TOTAL (lab one-time)","","","","","","","","",lab_total,"","",""])
    # XLSX
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    wb=Workbook(); ws=wb.active; ws.title="NAUTILUS EDGE BOM"
    head=PatternFill("solid", fgColor="0A3450"); thin=Side(style="thin", color="B0BEC5"); border=Border(left=thin,right=thin,top=thin,bottom=thin)
    headers=["Ref","Qty","Category","Part","Manufacturer","MPN","Package","Key Specification","Unit Est INR","Line Est INR","Status","Alternate","Notes"]
    ws.append(["NAUTILUS EDGE — Bill of Materials (prototype node) — BUDGETARY ESTIMATES, VERIFY BEFORE ORDERING"])
    ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=len(headers))
    ws["A1"].font=Font(bold=True,size=13,color="06283D")
    ws.append(headers)
    for c in range(1,len(headers)+1):
        cell=ws.cell(row=2,column=c); cell.font=Font(bold=True,color="FFFFFF"); cell.fill=head; cell.alignment=Alignment(horizontal="center",wrap_text=True); cell.border=border
    for r in ROWS:
        ws.append([r[0],r[1],r[2],r[3],r[4],r[5],r[6],r[7],inr(r[8]),r[1]*inr(r[8]),r[9],r[10],r[11]])
        row=ws.max_row
        for c in range(1,len(headers)+1):
            cell=ws.cell(row=row,column=c); cell.border=border; cell.alignment=Alignment(vertical="center",wrap_text=(c in (8,13)))
            if c in (9,10): cell.number_format='"₹"#,##0'
    ws.append(["TOTAL per unit (excl. lab items)","","","","","","","","",unit_total,"","","Excludes assembly/shipping/tax/calibration"])
    ws.append(["TOTAL lab one-time","","","","","","","","",lab_total,"","",""])
    for rr in (ws.max_row-1, ws.max_row):
        for c in range(1,len(headers)+1):
            cell=ws.cell(row=rr,column=c); cell.font=Font(bold=True); cell.fill=PatternFill("solid",fgColor="DDEBF7"); cell.border=border
            if c==10: cell.number_format='"₹"#,##0'
    widths=[13,6,17,34,20,28,17,36,13,13,19,24,42]
    for i,wd in enumerate(widths,1): ws.column_dimensions[get_column_letter(i)].width=wd
    ws.freeze_panes="A3"; ws.auto_filter.ref=f"A2:M{2+len(ROWS)}"
    ws.sheet_properties.pageSetUpPr.fitToPage=True; ws.page_setup.orientation="landscape"; ws.page_setup.fitToWidth=1; ws.page_setup.fitToHeight=0
    ws.print_title_rows="1:2"
    wb.save(bomdir/"NAUTILUS_EDGE_BOM.xlsx")
    # TS data for frontend
    ts = "/* AUTO-GENERATED from scripts/generate_bom.py — edit there, then regenerate. Prices: budgetary INR estimates (USD-base x 88). */\n"
    ts += "export interface BOMRow { ref:string; qty:number; cat:string; part:string; mfr:string; mpn:string; pkg:string; spec:string; unit:number; status:string; alt:string; notes:string }\n"
    ts += "export const BOM_ROWS: BOMRow[] = " + json.dumps([
        {"ref":r[0],"qty":r[1],"cat":r[2],"part":r[3],"mfr":r[4],"mpn":r[5],"pkg":r[6],"spec":r[7],"unit":money(r[8]),"status":r[9],"alt":r[10],"notes":r[11]} for r in ROWS], indent=1) + ";\n"
    out = ROOT/"frontend"/"src"/"lib"/"bomdata.ts"; out.write_text(ts)
    total_parts=sum(r[1] for r in ROWS if r[2]!=LAB)
    print(f"rows={len(ROWS)} per-unit=INR {unit_total} lab=INR {lab_total} parts_per_unit={total_parts}")
    print("wrote", csvpath, bomdir/"NAUTILUS_EDGE_BOM.xlsx", out)
if __name__=="__main__": main()
