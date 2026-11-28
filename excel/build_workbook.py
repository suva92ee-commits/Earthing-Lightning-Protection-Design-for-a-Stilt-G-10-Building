"""Build Earthing_LPS_Calculations.xlsx with live formulas (inputs in blue / yellow).

Usage:  python excel/build_workbook.py
The workbook mirrors src/lps_design (same formulas), so Excel and Python results can be cross-checked.
"""
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lps_design.config import BUILDING as B, EARTHING as E, SITE as S  # noqa: E402

FONT = "Arial"
f_norm = Font(name=FONT, size=10)
f_bold = Font(name=FONT, size=10, bold=True)
f_title = Font(name=FONT, size=14, bold=True)
f_in = Font(name=FONT, size=10, color="0000FF")
f_hdr = Font(name=FONT, size=10, bold=True, color="FFFFFF")
fill_hdr = PatternFill("solid", fgColor="1F3864")
fill_in = PatternFill("solid", fgColor="FFF2CC")
fill_sec = PatternFill("solid", fgColor="D9E1F2")
fill_out = PatternFill("solid", fgColor="E2EFDA")
thin = Side(style="thin", color="BFBFBF")
box = Border(left=thin, right=thin, top=thin, bottom=thin)

wb = Workbook()


def setup(ws, widths):
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.sheet_view.showGridLines = False


def put(ws, addr, value, font=f_norm, fill=None, fmt=None, bold=False, align=None, border=True):
    c = ws[addr]
    c.value = value
    c.font = f_bold if bold and font is f_norm else font
    if fill:
        c.fill = fill
    if fmt:
        c.number_format = fmt
    if align:
        c.alignment = Alignment(horizontal=align, vertical="center", wrap_text=True)
    if border:
        c.border = box
    return c


def header(ws, row, labels, start_col=1):
    for i, lab in enumerate(labels):
        c = ws.cell(row=row, column=start_col + i, value=lab)
        c.font, c.fill, c.border = f_hdr, fill_hdr, box
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def section(ws, row, text, ncols=4):
    for col in range(1, ncols + 1):
        ws.cell(row=row, column=col).fill = fill_sec
        ws.cell(row=row, column=col).border = box
    ws.cell(row=row, column=1, value=text).font = f_bold


# =============================================================================
# Sheet 1: Inputs
# =============================================================================
ws = wb.active
ws.title = "Inputs"
setup(ws, [46, 14, 12, 70])
ws["A1"] = "Earthing & Lightning Protection Design - Stilt + G+10 Building"; ws["A1"].font = f_title
ws["A2"] = "LEGEND:  blue text on yellow = input you can edit  |  black = formula  |  green fill = key result.  ASSUMED values must be replaced with site data."
ws["A2"].font = Font(name=FONT, size=9, italic=True)
header(ws, 3, ["Parameter", "Value", "Unit", "Source / note"])

R = {}      # name -> absolute reference "Inputs!$B$n"


def inp(row, name, label, value, unit, note, formula=False, fmt="General"):
    put(ws, f"A{row}", label)
    if formula:
        put(ws, f"B{row}", value, fmt=fmt)
    else:
        put(ws, f"B{row}", value, font=f_in, fill=fill_in, fmt=fmt)
    put(ws, f"C{row}", unit)
    put(ws, f"D{row}", note, align="left")
    R[name] = f"Inputs!$B${row}"


section(ws, 4, "Building geometry")
inp(5, "L", "Plan length L", B.length_m, "m", "Project spec")
inp(6, "W", "Plan width W", B.width_m, "m", "Project spec")
inp(7, "stilt", "Stilt height", B.stilt_height_m, "m", "Project spec")
inp(8, "fh", "Typical floor height", B.typical_floor_height_m, "m", "Project spec")
inp(9, "nfl", "Habitable floors (G+10)", B.habitable_floors, "nos", "Ground + 10 floors above stilt")
inp(10, "par", "Parapet height", B.parapet_m, "m", "Project spec")
inp(11, "HR", "Roof slab level", f"=B7+B8*B9", "m", "stilt + (floors x floor height)", formula=True)
inp(12, "H", "Structure height H (to parapet top)", "=B11+B10", "m", "Used for collection area", formula=True)
inp(13, "per", "Building perimeter", "=2*(B5+B6)", "m", "", formula=True)

section(ws, 14, "Site / risk inputs")
inp(15, "Ng", "Ground flash density Ng", S.ground_flash_density, "fl/km2/yr", "ASSUMED - replace with local lightning data")
inp(16, "Cd", "Location factor Cd", S.location_factor_cd, "-", "0.5 = surrounded by objects of same height (urban)")
inp(17, "season", "Seasonal factor on soil resistivity", S.seasonal_factor, "-", "ASSUMED - dry-season correction")
inp(18, "C2", "C2 structure (RC, common roof)", 1.0, "-", "Simplified-method value; verify against the standard edition you cite")
inp(19, "C3", "C3 contents", 1.0, "-", "Standard-value contents")
inp(20, "C4", "C4 occupancy", 1.0, "-", "Normally occupied")
inp(21, "C5", "C5 consequences", 1.0, "-", "Continuity of service not critical")

section(ws, 22, "Earthing design")
inp(23, "roff", "Ring electrode offset from building", E.ring_offset_m, "m", "Design choice")
inp(24, "rdepth", "Ring burial depth", E.ring_depth_m, "m", "Design choice")
inp(25, "sw", "Ring strip width", E.ring_strip_width_m, "m", "50x8 GI strip")
inp(26, "st", "Ring strip thickness", E.ring_strip_thk_m, "m", "50x8 GI strip")
inp(27, "rext", "Raft projection beyond building", E.raft_extension_m, "m", "ASSUMED")
inp(28, "pl", "Pit pipe length", E.pit_pipe_length_m, "m", "GI pipe")
inp(29, "pd", "Pit pipe diameter", E.pit_pipe_dia_m, "m", "GI pipe 50 mm")
inp(30, "ne", "Electrical earth pits", E.n_electrical_pits, "nos", "E1-E8")
inp(31, "nl", "Lightning earth pits", E.n_lightning_pits, "nos", "L1-L8")
inp(32, "eta", "Pit group utilisation factor", E.pit_utilisation, "-", "ASSUMED for spacing >= 2 x pipe length")
inp(33, "tl", "Target resistance - lightning", E.target_lightning_ohm, "ohm", "IEC 62305-3 recommends <= 10 ohm")
inp(34, "te", "Target resistance - electrical (combined)", E.target_electrical_ohm, "ohm", "Typical spec for transformer/DG neutrals - confirm with client")

section(ws, 35, "Fault level (earth-conductor sizing)")
inp(36, "kva", "Transformer rating", E.transformer_kva, "kVA", "Project spec")
inp(37, "z", "Transformer impedance", E.transformer_z_percent, "%", "ASSUMED")
inp(38, "v", "LV line voltage", E.lv_voltage_v, "V", "")
inp(39, "t", "Fault clearing time", E.fault_duration_s, "s", "Conservative")
inp(40, "kgi", "k factor - GI", E.k_gi, "-", "ASSUMED - verify vs IS 3043 / IEC 60364-5-54")
inp(41, "kcu", "k factor - Cu", E.k_cu, "-", "ASSUMED - verify vs IS 3043 / IEC 60364-5-54")

section(ws, 42, "Counts used in BOQ")
inp(43, "ndc", "Down conductors provided", 8, "nos", "4 corners + 4 mid-points")
inp(44, "nrods", "Air terminal rods", 20, "nos", "8 parapet + 4 LMR + 4 SH + 4 OHT (see DWG-02)")
inp(45, "ndb", "Floor distribution boards", "=2*B9", "nos", "2 flats per floor", formula=True)
ws.freeze_panes = "A4"

# =============================================================================
# Sheet 2: Risk_LPL
# =============================================================================
rk = wb.create_sheet("Risk_LPL")
setup(rk, [46, 16, 12, 60])
rk["A1"] = "Lightning risk assessment & LPS parameters"; rk["A1"].font = f_title
header(rk, 3, ["Quantity", "Value", "Unit", "Formula"])


def row(ws, r, label, formula, unit, note, fmt="General", key=False):
    put(ws, f"A{r}", label)
    put(ws, f"B{r}", formula, fmt=fmt, fill=fill_out if key else None, bold=key)
    put(ws, f"C{r}", unit)
    put(ws, f"D{r}", note, align="left")


row(rk, 4, "Collection area Ad", f"={R['L']}*{R['W']}+2*(3*{R['H']})*({R['L']}+{R['W']})+PI()*(3*{R['H']})^2", "m2",
    "L*W + 2(3H)(L+W) + pi(3H)^2", "#,##0")
row(rk, 5, "Expected strikes Nd", f"={R['Ng']}*B4*{R['Cd']}*10^-6", "per year", "Ng * Ad * Cd * 1e-6", "0.0000")
row(rk, 6, "Overall factor C", f"={R['C2']}*{R['C3']}*{R['C4']}*{R['C5']}", "-", "C2*C3*C4*C5", "0.00")
row(rk, 7, "Tolerable frequency Nc", "=5.5*10^-3/B6", "per year", "5.5e-3 / C", "0.0000")
row(rk, 8, "Required efficiency E", "=1-B7/B5", "-", "1 - Nc/Nd", "0.000", key=True)
row(rk, 9, "Protection level (LPL)",
    '=IF(B8>0.98,"I+",IF(B8>0.95,"I",IF(B8>0.9,"II",IF(B8>0.8,"III",IF(B8>0,"IV","Optional")))))', "-",
    "E>0.98: I+ | >0.95: I | >0.90: II | >0.80: III | >0: IV", key=True)
row(rk, 10, "LPL used for design", '=IF(B9="I+","I",IF(B9="Optional","IV",B9))', "-", "I+ is designed as LPL I plus extra measures")

section(rk, 12, "LPL parameter table (IEC 62305-1/-3)")
header(rk, 13, ["LPL", "Efficiency", "Sphere R (m)", "Mesh (m)", "DC spacing (m)"])
rk.column_dimensions["E"].width = 16
for i, (lpl, eff, sph, mesh, dcs) in enumerate([("I", 0.98, 20, 5, 10), ("II", 0.95, 30, 10, 10), ("III", 0.90, 45, 15, 15), ("IV", 0.80, 60, 20, 20)]):
    r = 14 + i
    put(rk, f"A{r}", lpl, align="center")
    for col, v in zip("BCDE", (eff, sph, mesh, dcs)):
        put(rk, f"{col}{r}", v, font=f_in, fill=fill_in)

section(rk, 19, "Derived LPS design parameters")
row(rk, 20, "Rolling sphere radius", "=INDEX(C14:C17,MATCH(B10,A14:A17,0))", "m", "from table", "0")
row(rk, 21, "Roof mesh size (max)", "=INDEX(D14:D17,MATCH(B10,A14:A17,0))", "m", "from table", "0")
row(rk, 22, "Max down-conductor spacing", "=INDEX(E14:E17,MATCH(B10,A14:A17,0))", "m", "from table", "0")
row(rk, 23, "Min. down conductors", f"=MAX(2,ROUNDUP({R['per']}/B22,0))", "nos", "perimeter / spacing, min 2", "0")
row(rk, 24, "Down conductors provided", f"={R['ndc']}", "nos", "symmetric layout", "0")
row(rk, 25, "Check: provided >= minimum", '=IF(B24>=B23,"PASS","FAIL")', "-", "", key=True)
row(rk, 26, "Roof mesh cells along L / W (nos)", f"=ROUNDUP({R['L']}/B21,0)&\" x \"&ROUNDUP({R['W']}/B21,0)", "-", "")
row(rk, 27, "Actual mesh size L-dir", f"={R['L']}/ROUNDUP({R['L']}/B21,0)", "m", "must be <= max mesh", "0.00")
row(rk, 28, "Actual mesh size W-dir", f"={R['W']}/ROUNDUP({R['W']}/B21,0)", "m", "must be <= max mesh", "0.00")
row(rk, 29, "Walls exposed to side flash above", f'=IF({R["H"]}>B20,B20,"none")', "m", "sphere touches wall at height = R")

section(rk, 31, "Sensitivity: LPL vs ground flash density Ng")
header(rk, 32, ["Ng (fl/km2/yr)", "Nd (per yr)", "E", "LPL"])
for i, ng in enumerate([2, 3, 5, 7, 10]):
    r = 33 + i
    put(rk, f"A{r}", ng, font=f_in, fill=fill_in, align="center")
    put(rk, f"B{r}", f"=A{r}*$B$4*{R['Cd']}*10^-6", fmt="0.0000")
    put(rk, f"C{r}", f"=1-$B$7/B{r}", fmt="0.000")
    put(rk, f"D{r}", f'=IF(C{r}>0.98,"I+",IF(C{r}>0.95,"I",IF(C{r}>0.9,"II",IF(C{r}>0.8,"III",IF(C{r}>0,"IV","Optional")))))', align="center")

# =============================================================================
# Sheet 3: Earth_Resistance
# =============================================================================
er = wb.create_sheet("Earth_Resistance")
setup(er, [46, 16, 14, 62])
er["A1"] = "Soil resistivity & earth-electrode resistance"; er["A1"].font = f_title
section(er, 3, "Wenner 4-pin test (ASSUMED sample data - replace with field readings)")
header(er, 4, ["Probe spacing a (m)", "Measured R (ohm)", "rho = 2*pi*a*R (ohm-m)"])
for i, (a, r_) in enumerate(S.wenner_readings):
    r = 5 + i
    put(er, f"A{r}", a, font=f_in, fill=fill_in, align="center")
    put(er, f"B{r}", r_, font=f_in, fill=fill_in, fmt="0.00")
    put(er, f"C{r}", f"=2*PI()*A{r}*B{r}", fmt="0.0")
row(er, 10, "Mean apparent resistivity", "=AVERAGE(C5:C9)", "ohm-m", "average of readings", "0.0")
row(er, 11, "Design resistivity", f"=B10*{R['season']}", "ohm-m", "mean x seasonal factor", "0.0", key=True)

section(er, 13, "Geometry")
row(er, 14, "Ring length", f"={R['L']}+2*{R['roff']}", "m", "", "0.0")
row(er, 15, "Ring width", f"={R['W']}+2*{R['roff']}", "m", "", "0.0")
row(er, 16, "Equivalent ring diameter D", "=2*SQRT(B14*B15/PI())", "m", "circle of equal area", "0.00")
row(er, 17, "Equivalent strip diameter d", f"=2*({R['sw']}+{R['st']})/PI()", "m", "2(w+t)/pi", "0.0000")
row(er, 18, "Raft area", f"=({R['L']}+2*{R['rext']})*({R['W']}+2*{R['rext']})", "m2", "", "0.0")
row(er, 19, "Total number of pits", f"={R['ne']}+{R['nl']}", "nos", "", "0")

section(er, 21, "Resistance (homogeneous soil)")
row(er, 22, "Single pit (Dwight)", f"=B11/(2*PI()*{R['pl']})*(LN(8*{R['pl']}/{R['pd']})-1)", "ohm", "rho/(2 pi L) (ln(8L/d) - 1)", "0.00")
row(er, 23, "Pit group (all pits)", f"=B22/(B19*{R['eta']})", "ohm", "R / (n eta)", "0.00")
row(er, 24, "Ring electrode (Sunde)", f"=B11/(2*PI()^2*B16)*(LN(8*B16/B17)+LN(4*B16/{R['rdepth']}))", "ohm", "rho/(2 pi^2 D) [ln(8D/d)+ln(4D/h)]", "0.00")
row(er, 25, "Raft foundation (disc equivalent)", "=B11/(4*SQRT(B18/PI()))", "ohm", "rho/(4r), r = sqrt(A/pi)", "0.00")
row(er, 26, "Combined earth resistance", "=1/(1/B23+1/B24+1/B25)", "ohm", "parallel combination (mutual coupling ignored)", "0.00", key=True)
row(er, 27, "Target (electrical)", f"={R['te']}", "ohm", "", "0.00")
row(er, 28, "Check - electrical", '=IF(B26<=B27,"PASS","FAIL")', "-", "", key=True)
row(er, 29, "Lightning earth only (ring + L pits)", f"=1/(1/(B22/({R['nl']}*{R['eta']}))+1/B24)", "ohm", "raft not counted", "0.00")
row(er, 30, "Check - lightning (<= target)", f'=IF(B29<={R["tl"]},"PASS","FAIL")', "-", "", key=True)
row(er, 31, "Pits needed for electrical target", f'=IFERROR(ROUNDUP(B22/({R["eta"]}*(1/(1/B27-1/B24-1/B25))),0),"not reachable")', "nos", "closed-form from parallel formula", "0")

section(er, 33, "Sensitivity: combined resistance vs soil resistivity")
header(er, 34, ["rho (ohm-m)", "Single pit (ohm)", "Combined (ohm)", "Meets electrical target?"])
for i, rho in enumerate([50, 75, 100, 150, 200, 300]):
    r = 35 + i
    put(er, f"A{r}", rho, font=f_in, fill=fill_in, align="center")
    put(er, f"B{r}", f"=A{r}/(2*PI()*{R['pl']})*(LN(8*{R['pl']}/{R['pd']})-1)", fmt="0.00")
    put(er, f"C{r}", f"=1/(1/(B{r}/($B$19*{R['eta']}))+1/(A{r}/(2*PI()^2*$B$16)*(LN(8*$B$16/$B$17)+LN(4*$B$16/{R['rdepth']})))+1/(A{r}/(4*SQRT($B$18/PI()))))", fmt="0.00")
    put(er, f"D{r}", f'=IF(C{r}<=$B$27,"yes","no")', align="center")

# =============================================================================
# Sheet 4: Conductors
# =============================================================================
cd = wb.create_sheet("Conductors")
setup(cd, [46, 16, 14, 62])
cd["A1"] = "Conductor sizing"; cd["A1"].font = f_title
header(cd, 3, ["Quantity", "Value", "Unit", "Formula"])
row(cd, 4, "LV fault current", f"={R['kva']}/(SQRT(3)*{R['v']}*{R['z']}/100)", "kA", "kVA / (sqrt3 * V * Z%)", "0.0")
row(cd, 5, "Min. area - GI", f"=B4*1000*SQRT({R['t']})/{R['kgi']}", "mm2", "S = I sqrt(t) / k", "0")
row(cd, 6, "Min. area - Cu", f"=B4*1000*SQRT({R['t']})/{R['kcu']}", "mm2", "S = I sqrt(t) / k", "0")

section(cd, 8, "GI strip selection (first standard size with area >= required)")
header(cd, 9, ["Strip (w x t, mm)", "Area (mm2)", "OK for earth conductor?"])
gi = [(25, 3), (25, 6), (32, 6), (40, 6), (50, 6), (50, 8), (65, 8), (75, 8), (75, 10), (100, 10)]
for i, (w, t) in enumerate(gi):
    r = 10 + i
    put(cd, f"A{r}", f"{w}x{t}", align="center")
    put(cd, f"B{r}", w * t, fmt="0")
    put(cd, f"C{r}", f"=IF(B{r}>=$B$5,1,0)", fmt="0", align="center")
row(cd, 21, "Selected GI strip", '=INDEX(A10:A19,MATCH(1,C10:C19,0))', "mm", "", key=True)

section(cd, 23, "Cu strip selection")
header(cd, 24, ["Strip (w x t, mm)", "Area (mm2)", "OK?"])
for i, (w, t) in enumerate([(25, 3), (25, 5), (40, 5), (50, 5), (50, 6), (75, 6)]):
    r = 25 + i
    put(cd, f"A{r}", f"{w}x{t}", align="center")
    put(cd, f"B{r}", w * t, fmt="0")
    put(cd, f"C{r}", f"=IF(B{r}>=$B$6,1,0)", fmt="0", align="center")
row(cd, 31, "Selected Cu strip", '=INDEX(A25:A30,MATCH(1,C25:C30,0))', "mm", "", key=True)

section(cd, 33, "Lightning conductors - minimum cross-sections (check against IEC 62305-3 Table 6/7)")
row(cd, 34, "Roof mesh / down-conductor tape 25x3 GI", "=25*3", "mm2", "min. 50 mm2 steel -> OK", "0")
row(cd, 35, "Natural down conductor: 2 x 16 mm rebar", "=2*PI()/4*16^2", "mm2", "per column", "0")

# =============================================================================
# Sheet 5: BOQ
# =============================================================================
bq = wb.create_sheet("BOQ")
setup(bq, [8, 66, 8, 12, 14, 16])
bq["A1"] = "Bill of quantities (RATES ARE ASSUMED PLACEHOLDERS - INR, supply + install)"; bq["A1"].font = f_title
header(bq, 3, ["Code", "Description", "Unit", "Qty", "Rate (INR)", "Amount (INR)"])
mesh = "Risk_LPL!$B$21"
items = [
    ("A1", "Air terminal rod, 16 mm dia GI, 1.0 m high, with base plate", "Nos", f"={R['nrods']}", 1500),
    ("A2", "GI tape 25x3 mm - roof mesh (perimeter + mesh cross conductors)", "m",
     f"={R['per']}+(ROUNDUP({R['L']}/{mesh},0)-1)*{R['W']}+(ROUNDUP({R['W']}/{mesh},0)-1)*{R['L']}", 120),
    ("A3", "GI tape 25x3 mm - bonding of LMR, OHT, railings (allowance)", "m", 60, 120),
    ("D1", "GI tape 25x3 mm - roof ring to column-rebar connection (3 m each)", "m", f"=3*{R['ndc']}", 120),
    ("D2", "GI tape 25x3 mm - rebar bonding at 3 intermediate ring levels (1 m each)", "m", f"=3*{R['ndc']}", 120),
    ("D3", "Test link / inspection joint at +1.5 m with SS bolts", "Nos", f"={R['ndc']}", 800),
    ("E1", "GI strip 50x8 mm - ring earth electrode, buried 0.8 m", "m", "=2*(Earth_Resistance!$B$14+Earth_Resistance!$B$15)", 520),
    ("E2", "GI strip 25x6 mm - pit-to-ring connections (3 m avg each)", "m", "=3*Earth_Resistance!$B$19", 220),
    ("E3", "Earth pit: GI pipe 50 mm x 3 m, backfill, chamber & cover", "Nos", "=Earth_Resistance!$B$19", 14000),
    ("E4", "Main earth bus bar (MEBB) GI 50x8 with isolators", "Nos", 1, 6000),
    ("E5", "GI strip 50x8 mm - MEBB to equipment (assumed route length)", "m", 40, 520),
    ("S1", "SPD Type 1+2 at main LT panel", "Nos", 1, 35000),
    ("S2", "SPD Type 2 at floor distribution boards", "Nos", f"={R['ndb']}", 4500),
    ("T1", "Earth-resistance testing & commissioning report", "LS", 1, 10000),
]
for i, (code, desc, unit, qty, rate) in enumerate(items):
    r = 4 + i
    put(bq, f"A{r}", code, align="center")
    put(bq, f"B{r}", desc, align="left")
    put(bq, f"C{r}", unit, align="center")
    is_formula = isinstance(qty, str)
    put(bq, f"D{r}", qty, font=f_norm if is_formula else f_in, fill=None if is_formula else fill_in, fmt="#,##0.0")
    put(bq, f"E{r}", rate, font=f_in, fill=fill_in, fmt="#,##0")
    put(bq, f"F{r}", f"=D{r}*E{r}", fmt="#,##0")
last = 3 + len(items)
put(bq, f"B{last + 1}", "TOTAL (indicative)", bold=True)
put(bq, f"F{last + 1}", f"=SUM(F4:F{last})", bold=True, fill=fill_out, fmt="#,##0")
bq[f"A{last + 3}"] = "Rates are ASSUMED placeholders - replace with current Schedule of Rates / vendor quotes. Yellow quantity cells are allowances."
bq[f"A{last + 3}"].font = Font(name=FONT, size=9, italic=True)

out = Path(__file__).resolve().parent / "Earthing_LPS_Calculations.xlsx"
wb.save(out)
print("saved", out)
