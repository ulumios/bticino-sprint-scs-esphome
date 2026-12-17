"""Erzeugt Projektbibliothek, Schaltplan und Projektdateien von Sprint SCS Rev 4.0.

Aufruf mit KiCad-Python:  python.exe tools/gen_sch.py
Danach wird die Netzliste mit kicad-cli exportiert und gegen design.NETS geprueft (Abbruch bei Abweichung).
Zeichenraster: 1 Einheit = 2,54 mm.
"""
import json, os, re, subprocess, sys, uuid, xml.etree.ElementTree as ET
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); PRJ = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from design import *
KI = os.path.dirname(os.path.dirname(sys.executable))
CLI = os.path.join(KI, "bin", "kicad-cli.exe")
SYMS = os.path.join(KI, "share", "kicad", "symbols"); FPS = os.path.join(KI, "share", "kicad", "footprints")
U = 2.54
NS = uuid.UUID("5b0f3c1e-6d0a-4c0e-9a51-3c5c53d40400")
def uid(s): return str(uuid.uuid5(NS, s))

# ------------------------------------------------------------------ Symbolbibliothek (abgeleitete Symbole aufgeloest)
SRC = {"R": "Device", "C": "Device", "C_Polarized": "Device", "L": "Device", "D": "Device", "D_Zener": "Device",
       "D_TVS": "Device", "Polyfuse": "Device", "LM317_SOT-223": "Regulator_Linear", "TPS54202DDC": "Regulator_Switching",
       "LM393": "Comparator", "BC817": "Transistor_BJT", "AO3400A": "Transistor_FET", "2N7002": "Transistor_FET",
       "Conn_01x15": "Connector_Generic", "Screw_Terminal_01x02": "Connector", "SolderJumper_2_Bridged": "Jumper",
       "SolderJumper_2_Open": "Jumper", "BAT54S": "Diode", "MCP6004": "Amplifier_Operational",
       "TestPoint": "Connector", "Fiducial": "Mechanical", "GND": "power", "+3V3": "power", "PWR_FLAG": "power"}
def block(t, start):
    d = 0; q = False; i = start
    while i < len(t):
        c = t[i]
        if q:
            if c == "\\": i += 1
            elif c == '"': q = False
        elif c == '"': q = True
        elif c == "(": d += 1
        elif c == ")":
            d -= 1
            if d == 0: return t[start:i + 1]
        i += 1
_cache = {}
def raw(lib, name):
    if lib not in _cache: _cache[lib] = open(os.path.join(SYMS, lib + ".kicad_sym"), encoding="utf8").read()
    t = _cache[lib]; return block(t, t.index(f'(symbol "{name}"'))
def props(s):
    out = {}
    for m in re.finditer(r'\(property "([^"]+)"', s):
        out.setdefault(m.group(1), block(s, m.start()))
    return out
def flat(lib, name):
    s = raw(lib, name); m = re.search(r'\(extends "([^"]+)"\)', s)
    if not m: return s
    p = flat(lib, m.group(1)).replace(f'(symbol "{m.group(1)}', f'(symbol "{name}')
    own, par = props(s), props(p)
    for k, v in own.items():
        if k in par: p = p.replace(par[k], v)
    return p
SYM = {n: flat(l, n) for n, l in SRC.items()}
def es8311():
    """Eigenes Symbol, Pinbelegung nach ES8311-Datenblatt Rev 7.0 (Espressif-Spiegel), S. 3/4."""
    L = [("1", "CCLK", "input", -5), ("19", "CDATA", "bidirectional", -4), ("20", "CE", "input", -3), ("2", "MCLK", "input", -2),
         ("6", "SCLK", "input", 0), ("8", "LRCK", "input", 1), ("9", "DSDIN", "input", 2), ("7", "ASDOUT", "output", 3)]
    RR = [("18", "MIC1P", "input", -5), ("17", "MIC1N", "input", -4), ("16", "VMID", "passive", -2), ("15", "ADCVREF", "passive", -1),
          ("14", "DACVREF", "passive", 0), ("12", "OUTP", "output", 2), ("13", "OUTN", "output", 3)]
    T = [("3", "PVDD", -2), ("4", "DVDD", 0), ("11", "AVDD", 2)]; B = [("5", "DGND", -2), ("10", "AGND", 0), ("21", "EP", 2)]
    e = "(effects (font (size 1.27 1.27)))"
    pin = lambda n, nm, t, x, y, r: f'(pin {t} line (at {x*U:.2f} {y*U:.2f} {r}) (length 5.08) (name "{nm}" {e}) (number "{n}" {e}))'
    ps = [pin(n, m, t, -7, -y, 0) for n, m, t, y in L] + [pin(n, m, t, 7, -y, 180) for n, m, t, y in RR]
    ps += [pin(n, m, "power_in", x, 8, 270) for n, m, x in T] + [pin(n, m, "power_in", x, -8, 90) for n, m, x in B]
    pr = "".join(f'(property "{k}" "{v}" (at 0 0 0) {h} {e})' for k, v, h in (("Reference", "U", ""), ("Value", "ES8311", ""), ("Footprint", "", "(hide yes)"),
                 ("Datasheet", "https://dl.espressif.com/dl/schematics/Audio_ES8311.pdf", "(hide yes)"), ("Description", "Audio-Codec, I2S/I2C, QFN-20", "(hide yes)"), ("ki_fp_filters", "QFN?20*3x3mm*P0.4mm*", "(hide yes)")))
    return (f'(symbol "ES8311" (pin_names (offset 0.5)) (exclude_from_sim no) (in_bom yes) (on_board yes) {pr}'
            f'(symbol "ES8311_0_1" (rectangle (start {-5*U:.2f} {6*U:.2f}) (end {5*U:.2f} {-6*U:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))'
            f'(symbol "ES8311_1_1" {"".join(ps)}) (embedded_fonts no))')
SYM["ES8311"] = es8311()
def flt(n, v): SYM[n] = re.sub(r'(\(property "ki_fp_filters" ")[^"]*', lambda m: m.group(1) + v, SYM[n])
flt("Conn_01x15", "PinSocket_1x??_*"); flt("Screw_Terminal_01x02", "KF350*"); flt("Polyfuse", "*polyfuse* *PTC* Fuse_*"); flt("TPS54202DDC", "TSOT?23*")
def pins(name):
    res = []
    for m in re.finditer(r'\(symbol "%s_(\d+)_(\d+)"' % re.escape(name), SYM[name]):
        b = block(SYM[name], m.start()); unit = int(m.group(1))
        for q in re.finditer(r'\(pin ', b):
            pb = block(b, q.start())
            at = re.search(r'\(at ([-\d.]+) ([-\d.]+) (\d+)\)', pb)
            res.append((unit, re.search(r'\(number "([^"]+)"', pb).group(1), float(at[1]), float(at[2])))
    return res
PIN = {n: pins(n) for n in SYM}

# ------------------------------------------------------------------ Footprintbibliothek (eigenstaendiges Projekt)
FPSRC = {"Fuse_1206_3216Metric": "Fuse", "D_SMF": "Diode_SMD", "D_SMA": "Diode_SMD", "D_SMB": "Diode_SMD", "D_SOD-123": "Diode_SMD",
         "SOT-223-3_TabPin2": "Package_TO_SOT_SMD", "SOT-23": "Package_TO_SOT_SMD", "TSOT-23-6": "Package_TO_SOT_SMD",
         "R_0603_1608Metric": "Resistor_SMD", "R_1206_3216Metric": "Resistor_SMD", "R_2512_6332Metric": "Resistor_SMD",
         "C_0603_1608Metric": "Capacitor_SMD", "C_0805_2012Metric": "Capacitor_SMD", "C_1206_3216Metric": "Capacitor_SMD",
         "CP_Elec_10x10": "Capacitor_SMD", "L_Changjiang_FNR4020S": "Inductor_SMD",
         "SolderJumper-2_P1.3mm_Bridged_Pad1.0x1.5mm": "Jumper", "SOIC-8_3.9x4.9mm_P1.27mm": "Package_SO",
         "PinSocket_1x15_P2.54mm_Vertical": "Connector_PinSocket_2.54mm", "TestPoint_Pad_D1.5mm": "TestPoint",
         "Fiducial_1mm_Mask2mm": "Fiducial", "TestPoint_Pad_D1.0mm": "TestPoint",
         "R_0402_1005Metric": "Resistor_SMD", "C_0402_1005Metric": "Capacitor_SMD", "TSSOP-14_4.4x5mm_P0.65mm": "Package_SO",
         "QFN-20-1EP_3x3mm_P0.4mm_EP1.65x1.65mm": "Package_DFN_QFN", "SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm": "Jumper"}
def write_libs():
    d = os.path.join(PRJ, "Sprint.pretty"); os.makedirs(d, exist_ok=True)
    for f, l in FPSRC.items():
        t = open(os.path.join(FPS, l + ".pretty", f + ".kicad_mod"), encoding="utf8").read()
        if f.startswith("QFN-20"): t = t.replace("QFN-20-1EP_3x3mm_P0.4mm_EP1.65x1.65mm.step", "UQFN-20-1EP_3x3mm_P0.4mm_EP1.85x1.85mm.step")      # KiCad liefert kein eigenes 3D-Modell; nur Ansicht
        if f.startswith("PinSocket"):      # KiCad-Modell ist 8,5 mm hoch, eingesetzt werden 5,0-mm-Buchsen (SOCKETS); nur Ansicht
            t, n = re.subn(r"(\(scale\s*\(xyz 1 1) 1\)", r"\1 0.588)", t); assert n == 1
        open(os.path.join(d, f + ".kicad_mod"), "w", encoding="utf8", newline="\n").write(t)
    assert os.path.exists(os.path.join(d, "KF350-3.5-2P.kicad_mod")), "eigener Footprint fehlt"      # wird nicht erzeugt, nur gepflegt
    with open(os.path.join(PRJ, "Sprint.kicad_sym"), "w", encoding="utf8", newline="\n") as f:
        f.write('(kicad_symbol_lib\n\t(version 20251024)\n\t(generator "kicad_symbol_editor")\n\t(generator_version "10.0")\n\t'
                + "\n\t".join(SYM.values()) + "\n)\n")
    for n, t, u in (("sym-lib-table", "sym_lib_table", "Sprint.kicad_sym"), ("fp-lib-table", "fp_lib_table", "Sprint.pretty")):
        open(os.path.join(PRJ, n), "w", newline="\n").write(
            f'({t}\n  (version 7)\n  (lib (name "Sprint")(type "KiCad")(uri "${{KIPRJMOD}}/{u}")(options "")(descr "Projektbibliothek Sprint SCS"))\n)\n')

# ------------------------------------------------------------------ Schaltplan
ROOT = uid("root"); body = []; ends = []; pinpos = []; n_pwr = [0]
def f(v): return f"{v:.4f}".rstrip("0").rstrip(".")
def xf(px, py, rot, mir):
    if mir: px = -px
    for _ in range(rot // 90): px, py = -py, px
    return px, -py
def prop(k, v, x, y, hide=False, just="", size=1.27, ang=0):
    h = " (hide yes)" if hide else ""; j = f" (justify {just})" if just else ""
    v = v.replace('"', '\\"')
    return f'(property "{k}" "{v}" (at {f(x*U)} {f(y*U)} {ang}){h} (effects (font (size {size} {size})){j}))'
def sym(ref, x, y, rot=0, mir=False, unit=1, rp=None, vp=None, just="left"):
    s, val, fp, lc, mpn, mf, desc, fit = PARTS[ref]
    rp = rp or (1.1, -0.45); vp = vp or (1.1, 0.45)
    fa = 90 if rot in (90, 270) else 0
    fj = {"left": "right", "right": "left"}.get(just, just) if (rot == 180 or rot == 90 or mir) else just   # KiCad dreht die Ausrichtung mit
    key = f"{ref}:{unit}"; here = []
    for un, num, px, py in PIN[s]:
        if un in (0, unit):
            dx, dy = xf(px, py, rot, mir); here.append(num)
            pinpos.append((round(x + dx / U, 3), round(y + dy / U, 3), ref, num))
    fpn = f"Sprint:{fp}"; dnp = "yes" if ref == "R11" else "no"
    inb = "yes" if fit or ref == "R11" else "no"; pos = "yes" if fit else "no"
    body.append(f'(symbol (lib_id "Sprint:{s}") (at {f(x*U)} {f(y*U)} {rot})' + (" (mirror y)" if mir else "")
        + f' (unit {unit}) (body_style 1) (exclude_from_sim no) (in_bom {inb}) (on_board yes) (in_pos_files {pos}) (dnp {dnp}) (uuid "{uid(key)}") '
        + prop("Reference", ref, x + rp[0], y + rp[1], just=fj, ang=fa) + prop("Value", val, x + vp[0], y + vp[1], just=fj, ang=fa)
        + prop("Footprint", fpn, x, y, True) + prop("Datasheet", "", x, y, True) + prop("Description", desc, x, y, True)
        + prop("MPN", mpn, x, y, True) + prop("Manufacturer", mf, x, y, True) + prop("LCSC", lc, x, y, True)
        + "".join(f'(pin "{n}" (uuid "{uid(key+n)}"))' for n in here)
        + f'(instances (project "{NAME}" (path "/{ROOT}" (reference "{ref}") (unit {unit})))))')
def power(s, x, y, rot=0):
    n_pwr[0] += 1; r = ("#FLG" if s == "PWR_FLAG" else "#PWR") + f"{n_pwr[0]:02d}"
    up = s != "GND"
    body.append(f'(symbol (lib_id "Sprint:{s}") (at {f(x*U)} {f(y*U)} {rot}) (unit 1) (body_style 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (in_pos_files yes) (dnp no) (uuid "{uid(r)}") '
        + prop("Reference", r, x, y, True) + prop("Value", s, x, y + (-1.45 if up else 1.5), size=1.0 if s == "PWR_FLAG" else 1.27)
        + prop("Footprint", "", x, y, True) + prop("Datasheet", "", x, y, True) + prop("Description", "", x, y, True)
        + f'(pin "1" (uuid "{uid(r+"p")}")) (instances (project "{NAME}" (path "/{ROOT}" (reference "{r}") (unit 1)))))')
    ends.append((round(x, 3), round(y, 3))); pwr.append(ends[-1])
pwr = []
segs = []
def wire(*p):
    for a, b in zip(p, p[1:]):
        segs.append((a, b)); i = len(segs)
        body.append(f'(wire (pts (xy {f(a[0]*U)} {f(a[1]*U)}) (xy {f(b[0]*U)} {f(b[1]*U)})) (stroke (width 0) (type default)) (uuid "{uid("w%d"%i)}"))')
        ends.extend([(round(a[0], 3), round(a[1], 3)), (round(b[0], 3), round(b[1], 3))])
def label(t, x, y, rot=0):
    just = {0: "left bottom", 180: "right bottom", 90: "left bottom", 270: "right bottom"}[rot]
    body.append(f'(label "{t}" (at {f(x*U)} {f(y*U)} {rot}) (effects (font (size 1.27 1.27)) (justify {just})) (uuid "{uid(f"l{t}{x}{y}")}"))')
def nc(x, y): body.append(f'(no_connect (at {f(x*U)} {f(y*U)}) (uuid "{uid(f"nc{x}{y}")}"))')
def text(t, x, y, size=1.5, bold=False):
    b = " (bold yes)" if bold else ""; t = t.replace("\n", "\\n")
    body.append(f'(text "{t}" (exclude_from_sim no) (at {f(x*U)} {f(y*U)} 0) (effects (font (size {size} {size}){b}) (justify left top)) (uuid "{uid("t"+t[:40]+str(x)+str(y))}"))')
def frame(title, x1, y1, x2, y2):
    body.append(f'(rectangle (start {f(x1*U)} {f(y1*U)}) (end {f(x2*U)} {f(y2*U)}) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid "{uid("r"+title)}"))')
    text(title, x1 + 0.6, y1 + 0.6, 2.2, True)
TOP = dict(rp=(0, -1.6), vp=(0, 1.6), just="")          # waagerechte Zweipole

def draw():
    # 1 Buseingang, Konstantstrom, Puffer
    frame("1  Buseingang, Schutz, Konstantstromquelle, Puffer", 5.5, 8, 91, 42)
    sym("J1", 10, 21, 180, rp=(0, -2.6), vp=(0, 3.6), just=""); wire((12, 20), (14.5, 20)); label("BUS_IN", 12.1, 20)
    wire((12, 21), (12, 22)); power("GND", 12, 22)
    sym("F1", 16, 20, 90, **TOP); wire((17.5, 20), (26.5, 20)); label("BUS+", 18, 20)
    sym("D3", 21, 22.5, 270); wire((21, 20), (21, 21)); power("GND", 21, 24)
    sym("TP1", 24, 20, rp=(0.6, -1.9), vp=(0.6, -1.1))
    sym("D1", 28, 20, 180, **TOP); wire((29.5, 20), (33, 20)); label("VIN", 30, 20); power("PWR_FLAG", 32.5, 20)
    sym("U1", 36, 20, rp=(-2.4, -2.4), vp=(0.2, -2.4)); wire((36, 23), (36, 24.5)); label("VBUF", 36, 24.5, 270)
    wire((39, 20), (41, 20)); label("LMOUT", 39, 20)
    sym("R1", 42.5, 20, 90, **TOP); wire((44, 20), (46, 20)); label("ISRC", 44, 20)
    sym("R9", 47.5, 20, 90, **TOP); wire((49, 20), (52.5, 20)); label("MID", 49.5, 20)
    sym("Q2", 54.5, 21, 90, rp=(-3.2, 1.2), vp=(-3.2, 2.1), just=""); wire((52.5, 20), (52.5, 16), (53, 16)); sym("R17", 54.5, 16, 90, **TOP)
    wire((56, 16), (56.5, 16), (56.5, 20)); wire((56.5, 20), (82, 20)); label("VBUF", 59, 20)
    wire((54.5, 23), (54.5, 24), (54.5, 26.5), (54.5, 27), (54.5, 28)); label("SWG", 54.5, 25); sym("R18", 51.5, 27, 90, **TOP); wire((53, 27), (54.5, 27)); wire((54.5, 26.5), (55.5, 26.5))
    wire((50, 27), (47, 27)); label("BUS+", 47, 27)
    sym("R19", 57, 26.5, 90, **TOP); wire((58.5, 26.5), (58.5, 24), (58.5, 20))
    sym("D5", 57, 24, 0, rp=(-0.45, -1.9), vp=(-0.45, -1.1), just=""); wire((54.5, 24), (55.5, 24))
    sym("R20", 54.5, 29.5, rp=(0.9, 0.2), vp=(0.9, 1.1)); wire((54.5, 31), (54.5, 32)); label("SWD", 54.5, 32); sym("Q3", 53.5, 34, rp=(2, -0.5), vp=(2, 0.5)); power("GND", 54.5, 36)
    wire((51.5, 34), (47, 34)); label("ISET", 47, 34); sym("R21", 49.5, 36, rp=(-3.2, -0.45), vp=(-3.2, 0.45)); wire((49.5, 34), (49.5, 34.5)); power("GND", 49.5, 37.5)
    for r, x in (("Z1", 60.5), ("C1", 68.5), ("C2", 75.5)):
        sym(r, x, 22.5, 270 if r == "Z1" else 0); wire((x, 20), (x, 21)); power("GND", x, 24)
    power("PWR_FLAG", 65, 20); sym("TP2", 79, 20, rp=(0.6, -1.9), vp=(0.6, -1.1))
    sym("R22", 82, 22.5); wire((82, 20), (82, 21)); wire((82, 24), (82, 25), (82, 26)); sym("R23", 82, 27.5, rp=(-3, -0.45), vp=(-3, 0.45)); power("GND", 82, 29)
    wire((82, 25), (88, 25)); label("ADC", 88, 25); sym("C11", 85, 27.5); wire((85, 25), (85, 26)); power("GND", 85, 29)
    text("Konstantstrom: I = 1,25 V / (R1+R9[+R17])\nQ2 leitet (ISET LOW/offen): 25 Ohm -> 50,0 mA (voll, auch ohne Firmware)\nISET HIGH: 40 Ohm -> 31,3 mA (sparsam)", 7, 27, 1.5)
    text("F1 begrenzt harte Kurzschluesse auf dem Modul (Bus versorgt das ganze Haus).\nD3 bidirektional: sperrt auch bei vertauschten Busadern.\nD1 + D4: Verpolschutz Versorgung und Sendestufe; D5 schuetzt das Gate von Q2.", 7, 33, 1.5)
    text("VBUF = U(ADC) x 15,242\n18,4 V -> 1,207 V", 78, 32.5, 1.5)
    # 2 Buck
    frame("2  Schaltregler 3,3 V", 92, 8, 160.4, 42)
    wire((93.5, 20), (112, 20)); label("VBUF", 93.5, 20)
    for r, x in (("C3", 95), ("C4", 101)):
        sym(r, x, 22.5); wire((x, 20), (x, 21)); power("GND", x, 24)
    sym("R12", 107, 22.5); wire((107, 20), (107, 21)); wire((107, 24), (107, 26)); sym("R13", 107, 27.5); power("GND", 107, 29)
    wire((107, 25), (111, 25), (111, 22), (112, 22)); label("EN", 108, 25)
    wire((111, 25), (111, 29), (111.5, 29)); sym("R14", 113, 29, 270, **TOP); wire((114.5, 29), (115.5, 29)); power("+3V3", 115.5, 29)
    sym("U2", 116, 21, rp=(-3, -2.6), vp=(-1.2, -2.6)); power("GND", 116, 24)
    wire((120, 21), (128.5, 21)); label("SW", 121, 21); wire((120, 20), (121.5, 20), (121.5, 17), (122.5, 17)); label("BST", 121.5, 19, 90)
    sym("C6", 124, 17, 90, **TOP); wire((125.5, 17), (126.5, 17), (126.5, 21))
    sym("L1", 130, 21, 90, **TOP); wire((131.5, 21), (152.5, 21)); power("+3V3", 133, 21)
    wire((120, 22), (121.5, 22), (121.5, 26), (138, 26)); label("FB", 124, 26)
    sym("R15", 133.5, 23.5); wire((133.5, 21), (133.5, 22)); wire((133.5, 25), (133.5, 26), (133.5, 27)); sym("R16", 133.5, 28.5); power("GND", 133.5, 30)
    sym("C12", 138, 23.5); wire((138, 21), (138, 22)); wire((138, 25), (138, 26))
    for r, x in (("C7", 143.5), ("C8", 149)):
        sym(r, x, 23.5); wire((x, 21), (x, 22)); power("GND", x, 25)
    power("PWR_FLAG", 136, 21); sym("JP1", 154.5, 21, rp=(0, -1.6), vp=(0, 1.4), just=""); wire((156.5, 21), (157.5, 21)); label("3V3E", 157.5, 21)
    text("VOUT = 0,596 V x (1 + 100k/22k) = 3,305 V\nEN: Start 15,0 V / Stopp 9,8 V an VBUF (R14 = Hysterese)\nC12 56 pF: Feed-Forward nach TI SLVSD26C, Tab. 7-2", 94, 33, 1.5)
    # 3 Empfang
    frame("3  Empfaenger (Komparator mit mitlaufender Schwelle)", 5.5, 44, 66, 84)
    wire((10, 52), (10, 53)); label("BUS+", 10, 52); sym("R3", 10, 54.5); wire((10, 56), (10, 58)); sym("R4", 10, 59.5); power("GND", 10, 61)
    wire((10, 57), (37, 57)); label("A", 12, 57); sym("R5", 17, 59.5); wire((17, 57), (17, 58))
    wire((17, 61), (17, 62), (33, 62), (33, 59), (37, 59)); label("B", 18, 62)
    sym("R6", 22, 64.5); wire((22, 62), (22, 63)); power("GND", 22, 66); sym("C9", 27.5, 64.5); wire((27.5, 62), (27.5, 63)); power("GND", 27.5, 66)
    sym("U3", 40, 58, unit=1, rp=(0.6, -2.6), vp=(0.6, 2.2)); wire((43, 58), (50, 58)); label("RX", 50, 58)
    power("+3V3", 46, 53.5); sym("R2", 46, 55); wire((46, 56.5), (46, 58))
    sym("U3", 40, 72, unit=2, rp=(0.6, -2.6), vp=(0.6, 2.2)); wire((37, 71), (34, 71)); power("GND", 34, 71); wire((37, 73), (31, 73)); power("+3V3", 31, 73); nc(43, 72)
    sym("U3", 54, 71, unit=3, rp=(-0.3, -0.5), vp=(-0.3, 0.5)); wire((53, 68), (59, 68), (59, 69.5)); power("+3V3", 53, 68); sym("C5", 59, 71); wire((53, 74), (59, 74), (59, 72.5)); power("GND", 53, 74)
    text("Ruhe: A = 1,27 V, Schwelle B = 0,94 x Mittelwert (tau 1,6 s)\nPuls -4 V -> A faellt unter B -> RX = LOW", 7, 78, 1.5)
    # 4 Senden
    frame("4  Sender (Pulsstufe)", 68, 44, 112, 84)
    wire((72, 62), (74.5, 62)); label("TX", 72, 62); sym("R7", 76, 62, 90, **TOP); wire((77.5, 62), (81, 62)); label("TX_AC", 77.8, 62)
    sym("C10", 82.5, 62, 90, **TOP); wire((84, 62), (98, 62)); label("BASE", 84.5, 62)
    sym("D2", 87, 64.5, 270); wire((87, 62), (87, 63)); power("GND", 87, 66); sym("R8", 93, 64.5); wire((93, 62), (93, 63)); power("GND", 93, 66)
    sym("Q1", 100, 62, rp=(2, -0.5), vp=(2, 0.5)); power("GND", 101, 64); sym("D4", 101, 57.5, 90); wire((101, 59), (101, 60)); label("COL", 101, 59.7)
    wire((101, 56), (101, 54)); label("TXR", 101, 55.5); sym("R10", 101, 52.5); sym("R11", 107, 52.5); wire((101, 54.5), (107, 54.5), (107, 54))
    wire((101, 51), (101, 50), (107, 50), (107, 51)); wire((101, 50), (98, 50)); label("BUS+", 98, 50)
    text("C10 koppelt AC: Dauer-HIGH an TX sperrt Q1 nach ca. 0,13 ms,\nR10 wird nie dauerhaft belastet.\nR11 (DNP): Abgleich des Sendestroms, z. B. 4,7k = +6 %", 70, 70, 1.5)
    # 5 ESP32
    frame("5  ESP32-Modul (Huckepack, USB-C oben)", 114, 44, 160.4, 84)
    sym("JL", 130, 62, rp=(0, -8.4), vp=(0, 8.6), just=""); sym("JR", 142, 62, mir=True, rp=(0, -8.4), vp=(0, 8.6), just="")
    net = {p: n for n, l in NETS.items() for p in l.split()}
    for j, x, s in (("JL", 128, -1), ("JR", 144, 1)):
        for i in range(15):
            y = 55 + i; n = net.get(f"{j}.{i+1}")
            text(MODULE_PINS[j][i], x + (2.9 if s < 0 else -4.6), y - 0.35, 1.1)
            if n is None: nc(x, y); continue
            wire((x, y), (x + 3 * s, y))
            if n == "GND": power("GND", x + 3 * s, y)
            else: label(n, x + 3 * s, y, 180 if s < 0 else 0)
    text("ACHTUNG: USB nur ohne Bus oder potentialfrei (GND = BUS-).", 116, 78, 1.5)
    text("GPIO26 = RX, 27 = TX, 25 = ISET, 34 = VBUF, 32 = 3,3-V-Messung\nI2C: 18 = SCL, 19 = SDA   I2S: 17 = BCLK, 16 = LRCK, 35 = ADOUT, 21 = DAIN", 116, 80, 1.5)
    # 6 Selbstdiagnose
    frame("6  Selbstdiagnose 3,3 V, Pruefpunkte", 162.5, 8, 228, 42)
    wire((165, 18), (172, 18), (172, 19)); label("3V3E", 165, 18); sym("TP5", 169, 18, rp=(0.6, -1.9), vp=(0.6, -1.1)); sym("R38", 172, 20.5)
    wire((172, 22), (172, 23.5), (172, 25)); sym("R39", 172, 26.5); power("GND", 172, 28); wire((172, 23.5), (182, 23.5)); label("ADC_3V3", 182, 23.5)
    sym("C29", 178, 26.5); wire((178, 23.5), (178, 25)); power("GND", 178, 28)
    sym("TP6", 196, 20, rp=(0.6, -1.9), vp=(0.6, -1.1)); power("GND", 196, 20)
    text("3,3 V = U(ADC) x 2,424 (GPIO32)\nTP1 BUS+, TP2 VBUF, TP3 MIC_P, TP4 DAC_P, TP5 3V3E, TP6 GND: Unterseite\nAlle Punkte liegen auf Busmasse, keine galvanische Trennung.", 164, 33, 1.5)
    # 7 Tonabgriff
    frame("7  Ton hoeren: Abgriff, Abschwaecher, Puffer, Tiefpass", 5.5, 86, 112, 126)
    wire((8, 100), (9.5, 100)); label("BUS+", 8, 100, 180); sym("R24", 11, 100, 90, **TOP); wire((12.5, 100), (17.5, 100)); label("TON_HV", 12.6, 100)
    sym("C30", 19, 100, 90, **TOP); wire((20.5, 100), (39, 100)); label("ATT", 34, 100)
    for r, x in (("R25", 24), ("R26", 28)): sym(r, x, 103.5); wire((x, 100), (x, 102))
    wire((24, 105), (28, 105), (30, 105)); label("BIAS", 30, 105)
    sym("D6", 32, 96, rp=(1.2, 1.2), vp=(1.2, 2)); wire((32, 98), (32, 100)); power("GND", 29, 96); wire((35, 96), (36.5, 96)); label("A3V3", 36.5, 96)
    sym("U5", 42, 101, unit=1, rp=(0.6, -2.6), vp=(0.6, 2.2)); wire((39, 102), (38, 102), (38, 105), (46, 105), (46, 101)); wire((45, 101), (46, 101), (48.5, 101)); label("TON_BUF", 46, 105, 180)
    sym("R27", 50, 101, 90, **TOP); wire((51.5, 101), (58.5, 101)); label("TON_LP", 52, 101); sym("C15", 55.5, 103.5); wire((55.5, 101), (55.5, 102)); wire((55.5, 105), (55.5, 106)); label("BIAS", 55.5, 106)
    sym("C16", 60, 101, 90, **TOP); wire((61.5, 101), (67, 101)); label("MIC_P", 67, 101); sym("TP3", 64, 101, rp=(0.6, -1.9), vp=(0.6, -1.1))
    sym("C17", 60, 110, 90, **TOP); wire((58.5, 110), (57, 110)); power("GND", 57, 110); wire((61.5, 110), (67, 110)); label("MIC_N", 67, 110)
    sym("R28", 75, 94); wire((75, 92.5), (75, 91.5)); label("A3V3", 75, 91.5); wire((75, 95.5), (75, 96.5), (75, 98)); sym("R29", 75, 99.5); power("GND", 75, 101)
    wire((75, 96.5), (85, 96.5)); label("BIAS_RAW", 77, 96.5); sym("C13", 81, 99.5); wire((81, 96.5), (81, 98)); power("GND", 81, 101)
    sym("U5", 88, 97.5, unit=2, rp=(0.6, -2.6), vp=(0.6, 2.2)); wire((85, 98.5), (84, 98.5), (84, 101.5), (92, 101.5), (92, 97.5)); wire((91, 97.5), (92, 97.5), (95, 97.5)); label("BIAS", 95, 97.5)
    sym("U5", 88, 110, unit=4, rp=(0.6, -2.6), vp=(0.6, 2.2)); wire((85, 109), (82, 109)); label("BIAS", 82, 109); wire((85, 111), (84, 111), (84, 114), (92, 114), (92, 110)); wire((91, 110), (92, 110)); label("UNUSED_FB", 85, 114)
    sym("U5", 103, 100, unit=5, rp=(-7.5, -0.5), vp=(-7.5, 0.5)); wire((102, 97), (102, 96), (109, 96), (109, 98.5)); label("A3V3", 104, 96); sym("C14", 109, 100, rp=(-2.6, 1.6), vp=(-2.6, 2.5)); wire((109, 101.5), (109, 104), (102, 104), (102, 103)); power("GND", 102, 104)
    text("R24 + C30: hochohmiger Abgriff, kein Gleichstrom vom Bus. R26 = 470R -> -40 dB (5,1k = -20 dB, ohne = -0,4 dB).\nD6 klemmt auf A3V3/GND. Arbeitspunkt BIAS = A3V3/2. Tiefpass R27/C15 7,2 kHz.\nTonpegel am Bus ist noch nicht gemessen; Feinabgleich ueber die Verstaerkung im Codec (0-30 dB).", 7, 118, 1.5)
    # 8 Codec
    frame("8  Audio-Codec ES8311", 114, 86, 172, 126)
    power("+3V3", 115, 92); wire((115, 92), (117, 92)); sym("R37", 118.5, 92, 90, **TOP); wire((120, 92), (160, 92)); label("A3V3", 120.2, 92); power("PWR_FLAG", 137.5, 92)
    for r, x in (("C26", 122), ("C18", 127.5), ("C19", 133), ("C20", 150)): sym(r, x, 94.5); wire((x, 92), (x, 93)); power("GND", x, 96)
    for r, n, x in (("R30", "SCL", 155.5), ("R31", "SDA", 160)): sym(r, x, 94.5); wire((x, 92), (x, 93)); wire((x, 96), (x, 97)); label(n, x, 97, 270)
    sym("U4", 142, 105, rp=(-5, 6.9), vp=(-5, 7.8))
    for x in (140, 142, 144): wire((x, 97), (x, 92)); wire((x, 113), (x, 114))
    wire((140, 114), (142, 114), (144, 114)); wire((144, 114), (144, 115)); power("GND", 144, 115)
    for n, y in (("SCL", 100), ("SDA", 101), ("BCLK", 105), ("LRCK", 106), ("DAIN", 107), ("ADOUT", 108)): wire((135, y), (132, y)); label(n, 132, y, 180)
    wire((135, 102), (133, 102), (133, 103)); wire((135, 103), (133, 103)); power("GND", 133, 103)
    for n, y in (("MIC_P", 100), ("MIC_N", 101), ("VMID", 103), ("ADCREF", 104), ("DACREF", 105), ("DAC_P", 107)): wire((149, y), (151, y)); label(n, 151, y)
    nc(149, 108)
    for r, n, x in (("C25", "VMID", 154.5), ("C23", "ADCREF", 160.5), ("C24", "DACREF", 166.5)): sym(r, x, 112.5); wire((x, 111), (x, 110)); label(n, x, 110, 90); power("GND", x, 114)
    text("Takt aus BCLK (Register 0x01 Bit 7), MCLK liegt an GND. CE an GND: I2C-Adresse 0x18.", 116, 121, 1.5)
    # 9 Einspeisung
    frame("9  Ton sprechen: Treiber, Trennung, Freigabe", 5.5, 128, 112, 160)
    wire((8, 138), (12, 138)); label("DAC_P", 8, 138, 180); sym("TP4", 9.5, 138, rp=(-1.2, -3.2), vp=(-1.2, -2.4)); sym("C27", 13.5, 138, 90, **TOP); wire((15, 138), (27, 138)); label("DAC_AC", 15.5, 138)
    sym("R34", 20, 140.5); wire((20, 138), (20, 139)); wire((20, 142), (20, 143)); label("BIAS", 20, 143)
    sym("U5", 30, 139, unit=3, rp=(0.6, -2.6), vp=(0.6, 2.2)); wire((27, 140), (25, 140), (25, 144), (25, 145.5)); wire((25, 144), (27.5, 144)); label("DRIVE_FB", 25, 142, 90)
    sym("R35", 29, 144, 270, **TOP); wire((30.5, 144), (35, 144), (35, 139)); sym("R36", 25, 147); wire((25, 148.5), (25, 149.5)); label("BIAS", 25, 149.5)
    wire((33, 139), (35, 139), (46.5, 139)); label("DRIVE", 36, 139); sym("D7", 42, 135, rp=(1.2, 1.2), vp=(1.2, 2)); wire((42, 137), (42, 139)); power("GND", 39, 135); wire((45, 135), (46.5, 135)); label("A3V3", 46.5, 135)
    sym("C21", 48, 139, 90, **TOP); wire((49.5, 139), (55.5, 139)); label("INJ_MID", 50, 139); sym("C22", 57, 139, 90, **TOP); wire((58.5, 139), (64.5, 139)); label("INJ_AC", 59, 139)
    sym("R32", 66, 139, 90, **TOP); wire((67.5, 139), (73.5, 139)); label("INJ_LIMIT", 67.8, 139); sym("R33", 75, 139, 90, **TOP); wire((76.5, 139), (84, 139)); label("INJ_OPEN", 77, 139)
    sym("JP_TX", 86, 139, rp=(0, -1.6), vp=(0, 1.4), just=""); wire((88, 139), (93, 139)); label("BUS+", 93, 139)
    text("Verstaerkung 2. C21 + C22 in Reihe: ein durchgeschlagener Kondensator belastet den Bus nicht mit Gleichstrom.\nR32 + R33 begrenzen den Strom. JP_TX (Unterseite) ist ab Werk OFFEN: Sprechen ist elektrisch getrennt.\nErst nach Messung am Bus mit einem Loetpunkt schliessen.", 7, 152, 1.5)
    # 10 Mechanik
    for i in (1, 2, 3): sym(f"FID{i}", 158 + 10 * i, 49)
    power("PWR_FLAG", 200, 49); power("GND", 200, 49)
    text("Passermarken", 164, 45.5, 1.5)

def junctions():
    pts = Counter();
    for a, b in segs: pts[(round(a[0],3),round(a[1],3))] += 1; pts[(round(b[0],3),round(b[1],3))] += 1
    pp = Counter((x, y) for x, y, _, _ in pinpos) + Counter(pwr)
    for p in set(pts) | set(pp) | set(ends):
        n = pts[p] + pp[p]
        for a, b in segs:
            if p in ((a[0], a[1]), (b[0], b[1])): continue
            if (a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1])) or (a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0])): n += 2
        if n >= 3:
            body.append(f'(junction (at {f(p[0]*U)} {f(p[1]*U)}) (diameter 0) (color 0 0 0 0) (uuid "{uid("j%s"%(p,))}"))')

def main():
    write_libs(); draw(); junctions()
    libs = "\n".join(s.replace(f'(symbol "{n}"', f'(symbol "Sprint:{n}"', 1) for n, s in SYM.items())
    out = os.path.join(PRJ, NAME + ".kicad_sch")
    with open(out, "w", encoding="utf8", newline="\n") as h:
        h.write(f'(kicad_sch (version 20260101) (generator "eeschema") (generator_version "10.0") (uuid "{ROOT}") (paper "A2")\n'
                f'(title_block (title "Sprint SCS - ESP32-Interface") (date "{DATE}") (rev "{REV}") (comment 1 "Tueroeffner, Klingelerkennung, Ton und Selbstdiagnose am SCS-2-Draht-Bus") (comment 2 "Fertigung: JLCPCB, 4 Lagen, 41 x 52 mm"))\n'
                f'(lib_symbols\n{libs})\n' + "\n".join(body) + '\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no)\n)\n')
    xml = os.path.join(PRJ, NAME + ".net.xml")
    r = subprocess.run([CLI, "sch", "export", "netlist", "--format", "kicadxml", "-o", xml, out], capture_output=True, text=True, encoding="utf8", errors="replace")
    if r.returncode: sys.exit(r.stdout + r.stderr)
    got = {}
    for n in ET.parse(xml).getroot().iter("net"):
        nodes = {f"{x.get('ref')}.{x.get('pin')}" for x in n.iter("node")}
        nm = n.get("name").lstrip("/")
        if not nm.startswith("unconnected-"): got[nm] = nodes
    want = {k: set(v.split()) for k, v in NETS.items()}; bad = 0
    for k in sorted(set(got) | set(want)):
        if got.get(k) != want.get(k): bad += 1; print("ABWEICHUNG", k, "nur Plan:", (got.get(k, set()) - want.get(k, set())), "fehlt:", (want.get(k, set()) - got.get(k, set())))
    if bad: sys.exit(1)
    print("Netzliste = Soll,", len(want), "Netze,", sum(map(len, want.values())), "Anschluesse")
if __name__ == "__main__": main()
