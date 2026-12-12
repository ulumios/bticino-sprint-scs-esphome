"""Generate the Sprint SCS interface PCB (piggyback board under the ESP32 DevKit, 2 x 15 pads).

Run with KiCad's Python:
  <KiCad-Python> pcb/gen_pcb.py
Writes pcb/sprint-scs.kicad_pcb (placed, routed, GND pours filled).

Board 41 x 52 mm. ESP32 DevKit (51 x 27 mm, rows 25.4 mm apart, first pad 10 mm below the USB edge)
sits on two 1x15 headers on the left 28 mm; USB-C points to the top edge. The 12 mm strip on the right
carries the tall parts (bus pads, diode, LM317, Zener, two 10x10 electrolytics, R_TX).
Coordinates: mm, origin top-left, y down.

Platine v2 (2026-12-12): no vias in/at pads (router via mask + GND fan-out + check before saving,
task #11), own KF350 footprint (#13), VBUF sense R22/R23/C11 -> GPIO34, Z1 3 W SMB with copper,
current switch R1 30R + R17 15R / Q2 / Q3 on GPIO25 (HIGH = economy), USB warning on the silkscreen.
"""
import heapq, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from via_check import via_pad_conflicts
import numpy as np
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "sprint-scs.kicad_pcb")
FPLIB = os.path.join(os.path.dirname(os.path.dirname(sys.executable)), "share", "kicad", "footprints")

BW, BH = 41.0, 52.0
XL, XR, Y1 = 2.0, 27.4, 10.0            # ESP header columns and first row
ESP = (1.2, 0.0, 28.2, 51.0)            # ESP board outline on the PCB
ANT = (3.0, 43.0, 26.5, 52.0)           # antenna keep-out under the ESP module antenna

# ref, library, footprint, x, y, rot, value, {pad: net}, dnp
PARTS = [
    # screw terminal, wire entry towards the top board edge (rot 180); pad 2 = BUS+ (left), pad 1 = BUS- (right)
    ("J1", "./lib/Sprint", "KF350-3.5-2P", 35.0, 3.7, 180, "KF350-3.5-2P", {"1": "GND", "2": "BUS+"}, False),
    ("D1", "Diode_SMD", "D_SMA", 35.0, 9.5, 0, "M7", {"1": "VIN", "2": "BUS+"}, False),
    ("U1", "Package_TO_SOT_SMD", "SOT-223-3_TabPin2", 35.0, 15.0, 0, "LM317", {"1": "VBUF", "2": "LMOUT", "3": "VIN"}, False),
    # v2: R1 split into R1 30R + R17 15R; Q2 bridges R17 -> 41.7 mA full / 27.8 mA economy (1.25 V / R)
    ("R1", "Resistor_SMD", "R_1206_3216Metric", 30.6, 21.9, 90, "30R", {"1": "LMOUT", "2": "MID"}, False),
    # v2: Zener 3 W SMB with VBUF/GND copper areas (zones below)
    ("Z1", "Diode_SMD", "D_SMB", 35.5, 21.9, 0, "18V 3W", {"1": "VBUF", "2": "GND"}, False),
    ("C1", "Capacitor_SMD", "CP_Elec_10x10", 35.0, 30.8, 90, "470uF 35V", {"1": "VBUF", "2": "GND"}, False),
    ("C2", "Capacitor_SMD", "CP_Elec_10x10", 35.0, 43.4, 90, "470uF 35V", {"1": "VBUF", "2": "GND"}, False),
    ("R10", "Resistor_SMD", "R_2512_6332Metric", 11.5, 38.6, 0, "270R 1W", {"1": "BUS+", "2": "COL"}, False),
    # buck converter, top zone under the ESP (no header pads there)
    ("C3", "Capacitor_SMD", "C_1206_3216Metric", 5.6, 4.6, 90, "10uF 50V", {"1": "VBUF", "2": "GND"}, False),
    ("C4", "Capacitor_SMD", "C_0603_1608Metric", 8.2, 4.6, 90, "100nF", {"1": "VBUF", "2": "GND"}, False),
    ("U2", "Package_TO_SOT_SMD", "TSOT-23-6", 11.6, 4.6, 0, "TPS54202", {"1": "GND", "2": "SW", "3": "VBUF", "4": "FB", "5": "EN", "6": "BST"}, False),
    # TPS54202, SLVSD26C: EN 1.21/1.19 V, Ip=0.7 uA always, Ih=1.55 uA when on.
    # EN: ~15.0 V start (3V3=0), ~9.8 V stop; max rising threshold 1.28 V -> ~15.9 V.
    # At VBUF=18.4 V, EN ~1.9 V (7 V absolute maximum); see simulate.py.
    ("R12", "Resistor_SMD", "R_0603_1608Metric", 9.2, 8.0, 0, "100k", {"1": "VBUF", "2": "EN"}, False),
    ("R13", "Resistor_SMD", "R_0603_1608Metric", 6.2, 8.0, 0, "10k", {"1": "EN", "2": "GND"}, False),
    # v2: R14 moved below R12/R15 (was 18.2/8.0) so EN no longer has to cross FB (no vias in pads)
    ("R14", "Resistor_SMD", "R_0603_1608Metric", 10.7, 10.3, 90, "68k", {"1": "3V3", "2": "EN"}, False),
    # FB divider directly below U2 pin 4; R15 pad 2 faces R16 pad 1.
    # 0.596 V * (100k/22k + 1) = 3.305 V; keep FB below/left of L1.
    ("R15", "Resistor_SMD", "R_0603_1608Metric", 12.2, 8.0, 0, "100k", {"1": "3V3", "2": "FB"}, False),
    ("R16", "Resistor_SMD", "R_0603_1608Metric", 15.2, 8.0, 0, "22k", {"1": "FB", "2": "GND"}, False),
    ("C6", "Capacitor_SMD", "C_0603_1608Metric", 11.6, 1.4, 0, "100nF", {"1": "BST", "2": "SW"}, False),
    ("L1", "Inductor_SMD", "L_Changjiang_FNR4020S", 17.2, 4.6, 0, "15uH", {"1": "SW", "2": "3V3"}, False),
    ("C7", "Capacitor_SMD", "C_0805_2012Metric", 22.4, 2.8, 0, "22uF", {"1": "3V3", "2": "GND"}, False),
    ("C8", "Capacitor_SMD", "C_0805_2012Metric", 22.4, 6.4, 0, "22uF", {"1": "3V3", "2": "GND"}, False),
    ("JP1", "Jumper", "SolderJumper-2_P1.3mm_Bridged_Pad1.0x1.5mm", 6.0, 12.0, 90, "3V3", {"1": "3V3", "2": "3V3E"}, True),
    # receive: divider, threshold, comparator
    ("U3", "Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm", 14.5, 17.0, 0, "LM393", {"1": "RX", "2": "B", "3": "A", "4": "GND", "5": "GND", "6": "3V3", "8": "3V3"}, False),
    ("C5", "Capacitor_SMD", "C_0603_1608Metric", 14.5, 12.4, 0, "100nF", {"1": "3V3", "2": "GND"}, False),
    ("R2", "Resistor_SMD", "R_0603_1608Metric", 21.0, 15.0, 90, "10k", {"1": "3V3", "2": "RX"}, False),
    ("R3", "Resistor_SMD", "R_0603_1608Metric", 9.0, 24.0, 90, "100k", {"1": "BUS+", "2": "A"}, False),
    ("R4", "Resistor_SMD", "R_0603_1608Metric", 11.2, 24.0, 90, "4.7k", {"1": "A", "2": "GND"}, False),
    ("R5", "Resistor_SMD", "R_0603_1608Metric", 13.4, 24.0, 90, "68k", {"1": "A", "2": "B"}, False),
    ("R6", "Resistor_SMD", "R_0603_1608Metric", 15.6, 24.0, 90, "1M", {"1": "B", "2": "GND"}, False),
    ("C9", "Capacitor_SMD", "C_0805_2012Metric", 18.2, 24.0, 90, "22uF", {"1": "B", "2": "GND"}, False),
    # transmit
    ("R7", "Resistor_SMD", "R_0603_1608Metric", 16.0, 32.0, 0, "330R", {"1": "TX", "2": "TX_AC"}, False),
    # clamp diode: lets C10 recover between dominant bits (anode GND, cathode BASE)
    ("D2", "Diode_SMD", "D_SOD-123", 24.0, 33.2, 90, "1N4148W", {"1": "BASE", "2": "GND"}, False),
    ("C10", "Capacitor_SMD", "C_0603_1608Metric", 19.0, 30.0, 0, "100nF", {"1": "TX_AC", "2": "BASE"}, False),
    ("R8", "Resistor_SMD", "R_0603_1608Metric", 16.0, 34.4, 0, "10k", {"1": "BASE", "2": "GND"}, False),
    ("Q1", "Package_TO_SOT_SMD", "SOT-23", 20.5, 33.2, 0, "BC817-40", {"1": "BASE", "2": "GND", "3": "COL"}, False),
    ("R11", "Resistor_SMD", "R_1206_3216Metric", 22.5, 38.6, 0, "DNP", {"1": "BUS+", "2": "COL"}, True),
    # ESP32 headers
    ("JL", "Connector_PinHeader_2.54mm", "PinHeader_1x15_P2.54mm_Vertical", XL, Y1, 0, "ESP left", {"1": "3V3E", "2": "GND"}, False),
    ("JR", "Connector_PinHeader_2.54mm", "PinHeader_1x15_P2.54mm_Vertical", XR, Y1, 0, "ESP right", {"2": "GND", "6": "TX", "7": "RX", "8": "ISET", "12": "ADC"}, False),
    # v2 current switch (under the ESP, column left of JR). Q2 AO3400A across R17, gate from BUS+ via
    # R18 1M / R19 470k (gate-source): on by default (ESP off, GPIO25 high-Z) -> full current.
    # GPIO25 HIGH -> Q3 2N7002 pulls the gate through R20 330k -> Q2 off -> economy current.
    ("R18", "Resistor_SMD", "R_0603_1608Metric", 23.7, 8.6, 0, "1M", {"1": "BUS+", "2": "SWG"}, False),
    ("R19", "Resistor_SMD", "R_0603_1608Metric", 23.7, 10.4, 180, "470k", {"1": "SWG", "2": "VBUF"}, False),
    ("Q2", "Package_TO_SOT_SMD", "SOT-23", 23.7, 13.2, 270, "AO3400A", {"1": "SWG", "2": "VBUF", "3": "MID"}, False),
    ("R17", "Resistor_SMD", "R_0603_1608Metric", 23.7, 16.2, 180, "15R", {"1": "MID", "2": "VBUF"}, False),
    ("R20", "Resistor_SMD", "R_0603_1608Metric", 23.7, 18.6, 180, "330k", {"1": "SWG", "2": "SWD"}, False),
    ("Q3", "Package_TO_SOT_SMD", "SOT-23", 23.7, 21.6, 90, "2N7002", {"1": "ISET", "2": "GND", "3": "SWD"}, False),
    ("R21", "Resistor_SMD", "R_0603_1608Metric", 23.7, 24.6, 180, "100k", {"1": "ISET", "2": "GND"}, False),
    # v2 buffer voltage -> GPIO34 (ADC1): R22 470k / R23 33k, C11 100 nF; factor 503/33 = 15.242
    ("R22", "Resistor_SMD", "R_0603_1608Metric", 23.7, 27.0, 0, "470k", {"1": "VBUF", "2": "ADC"}, False),
    ("R23", "Resistor_SMD", "R_0603_1608Metric", 23.7, 29.0, 180, "33k", {"1": "ADC", "2": "GND"}, False),
    ("C11", "Capacitor_SMD", "C_0603_1608Metric", 23.2, 36.55, 180, "100nF", {"1": "ADC", "2": "GND"}, False),
]
POWER = {"BUS+", "GND", "VIN", "LMOUT", "MID", "VBUF", "3V3", "3V3E", "SW", "COL"}

board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)
nets = {}
def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name); board.Add(n); nets[name] = n
    return nets[name]
mm = pcbnew.FromMM
def V(x, y): return pcbnew.VECTOR2I(mm(float(x)), mm(float(y)))

# outline
pts = [(0, 0), (BW, 0), (BW, BH), (0, BH)]
for a, b in zip(pts, pts[1:] + pts[:1]):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(V(*a)); s.SetEnd(V(*b)); s.SetWidth(mm(0.1)); board.Add(s)

fps = {}
for ref, lib, name, x, y, rot, val, pn, dnp in PARTS:
    libdir = os.path.join(HERE, lib[2:] + ".pretty") if lib.startswith("./") else os.path.join(FPLIB, lib + ".pretty")
    fp = pcbnew.FootprintLoad(libdir, name)
    if fp is None: sys.exit(f"footprint {lib}:{name} missing")
    fp.SetReference(ref); fp.SetValue(val)
    fp.SetPosition(V(x, y)); fp.SetOrientationDegrees(rot)
    board.Add(fp)
    for pad in fp.Pads():
        n = pn.get(pad.GetNumber())
        if n: pad.SetNet(net(n))
    if dnp and ref in ("R11",):
        fp.SetDNP(True); fp.SetExcludedFromBOM(True); fp.SetExcludedFromPosFiles(True)
    if ref in ("JP1",):
        fp.SetExcludedFromBOM(True); fp.SetExcludedFromPosFiles(True)
    fp.Reference().SetTextSize(V(0.8, 0.8)); fp.Reference().SetTextThickness(mm(0.15))
    fp.Value().SetVisible(False)
    if ref in ("J1", "C6", "U1", "R1"): fp.Reference().SetVisible(False)
    if ref in ("R17", "R18", "R19", "R20", "R21", "R22", "R23", "Q2", "Q3", "C11"):
        # v2 column left of JR: reference to the left of the part, smaller, keeps the column readable
        fp.Reference().SetTextAngleDegrees(0)
        fp.Reference().SetPosition(V(x - (3.1 if ref.startswith("Q") else 2.8), y))
        if ref == "R17": fp.Reference().SetPosition(V(x - 2.8, y + 0.9))     # clear of R2's pad
        if ref == "R23": fp.Reference().SetPosition(V(x, y + 1.15))         # clear of the C10 label
    if ref == "R11": fp.Reference().SetPosition(V(x, y + 1.6))             # below, clear of C11
    fps[ref] = fp

# silkscreen: ESP outline, labels
def silk_line(a, b, w=0.15):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.F_SilkS)
    s.SetStart(V(*a)); s.SetEnd(V(*b)); s.SetWidth(mm(w)); board.Add(s)
def silk_text(t, x, y, size=1.0, layer=pcbnew.F_SilkS):
    tx = pcbnew.PCB_TEXT(board); tx.SetText(t); tx.SetPosition(V(x, y)); tx.SetLayer(layer)
    tx.SetTextSize(V(size, size)); tx.SetTextThickness(mm(size * 0.15))
    if layer == pcbnew.B_SilkS: tx.SetMirrored(True)
    board.Add(tx)
ex1, ey1, ex2, ey2 = ESP
for a, b in (((ex1, 9.0), (ex1, ey2)), ((ex2, 9.0), (ex2, ey2)), ((ex1, ey2), (ex2, ey2))):
    silk_line(a, b)
silk_text("+", 29.9, 3.6, 1.2)
silk_text("-", 40.1, 3.6, 1.2)
silk_text("ESP32 USB ^", 17.0, 9.6, 0.8)
silk_text("Sprint SCS v2", 20.0, 47.5, 0.8, pcbnew.B_SilkS)
# v2: USB warning in the visible strip next to the ESP (below C2)
# C2's own "+" (below its pad 1) would collide with the warning: move it up/left, same corner
for it in list(fps["C2"].GraphicalItems()):
    if it.GetLayer() == pcbnew.F_SilkS:
        c = it.GetBoundingBox().GetCenter()
        if pcbnew.ToMM(c.y) > 49.0 and pcbnew.ToMM(c.x) < 33.5:
            fps["C2"].Remove(it)
silk_text("+", 30.45, 49.25, 0.8)
for t, ty in (("USB nur ohne Bus", 50.3), ("oder potentialfrei", 51.3)):
    tx = pcbnew.PCB_TEXT(board); tx.SetText(t); tx.SetPosition(V(35.2, ty)); tx.SetLayer(pcbnew.F_SilkS)
    tx.SetTextSize(V(0.7, 0.8)); tx.SetTextThickness(mm(0.13)); board.Add(tx)

# ---------------------------------------------------------------- router
G = 0.1                                   # grid mm
NX, NY = int(BW / G) + 1, int(BH / G) + 1
CLR = 0.27                                # routing clearance (rule: 0.2)
WID = {n: (0.5 if n in POWER else 0.25) for n in nets}
VIA_D, VIA_DR = 0.6, 0.3
EDGE = 0.4
PAINT_MARGIN = 0.05                       # grid discretisation reserve (diagonals), v2
LAYERS = [pcbnew.F_Cu, pcbnew.B_Cu]
netid = {n: i + 1 for i, n in enumerate(sorted(nets))}

# copper occupancy per layer: 0 = free, id = net copper, -1 = blocked for all
cop = np.zeros((2, NX, NY), dtype=np.int32)
def to_cells(x, y): return int(round(x / G)), int(round(y / G))

def paint_disk(L, x, y, r, nid):
    i0, j0 = to_cells(x, y); k = int(math.ceil(r / G))
    for i in range(max(0, i0 - k), min(NX, i0 + k + 1)):
        for j in range(max(0, j0 - k), min(NY, j0 + k + 1)):
            if (i * G - x) ** 2 + (j * G - y) ** 2 <= r * r:
                v = cop[L, i, j]
                cop[L, i, j] = nid if v in (0, nid) else -1
def paint_rect(L, x1, y1, x2, y2, nid):
    i1, j1 = to_cells(x1, y1); i2, j2 = to_cells(x2, y2)
    sub = cop[L, max(0, i1):min(NX, i2 + 1), max(0, j1):min(NY, j2 + 1)]
    mask = (sub != 0) & (sub != nid)
    sub[sub == 0] = nid
    sub[mask] = -1

pad_cells = {}                            # net -> list of (L, i, j) target cells
for fp in fps.values():
    for pad in fp.Pads():
        bb = pad.GetBoundingBox()
        x1, y1 = pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY())
        x2, y2 = x1 + pcbnew.ToMM(bb.GetWidth()), y1 + pcbnew.ToMM(bb.GetHeight())
        n = pad.GetNetname()
        nid = netid.get(n, -1) if n else -1
        layers = [0, 1] if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else [0]
        for L in layers:
            paint_rect(L, x1, y1, x2, y2, nid)
        if n:
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            hw, hh = (x2 - x1) / 2 * 0.5, (y2 - y1) / 2 * 0.5
            cells = []
            for L in layers:
                for i in range(to_cells(cx - hw, 0)[0], to_cells(cx + hw, 0)[0] + 1):
                    for j in range(to_cells(0, cy - hh)[1], to_cells(0, cy + hh)[1] + 1):
                        cells.append((L, i, j))
            pad_cells.setdefault(n, []).append(cells)

# task #11: no via may touch any pad (SMD of every net incl. its own, THT too). Pad bounding boxes,
# dilated by via radius + 0.1 mm, are forbidden as via positions. Pad cells stay valid start/target
# cells for tracks (F.Cu for SMD), so a track leaves the pad on the top layer before changing layers.
PAD_VIA_GAP = 0.1
pad_vblk = np.zeros((NX, NY), dtype=bool)
_r = VIA_D / 2 + PAD_VIA_GAP + G / 2          # + half a cell: grid rounding stays on the safe side
for fp in fps.values():
    for pad in fp.Pads():
        bb = pad.GetBoundingBox()
        x1, y1 = pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY())
        x2, y2 = x1 + pcbnew.ToMM(bb.GetWidth()), y1 + pcbnew.ToMM(bb.GetHeight())
        i1, j1 = max(0, int(math.floor((x1 - _r) / G))), max(0, int(math.floor((y1 - _r) / G)))
        i2, j2 = min(NX - 1, int(math.ceil((x2 + _r) / G))), min(NY - 1, int(math.ceil((y2 + _r) / G)))
        for i in range(i1, i2 + 1):
            dx = max(x1 - i * G, 0.0, i * G - x2)
            for j in range(j1, j2 + 1):
                dy = max(y1 - j * G, 0.0, j * G - y2)
                if dx * dx + dy * dy < _r * _r:
                    pad_vblk[i, j] = True

# no two vias closer than VIA_SEP centre to centre (drill 0.3 + hole clearance 0.25 + reserve)
VIA_SEP = 0.65
via_blk = np.zeros((NX, NY), dtype=bool)
def mark_via(x, y):
    i0, j0 = to_cells(x, y); k = int(math.ceil(VIA_SEP / G))
    for i in range(max(0, i0 - k), min(NX, i0 + k + 1)):
        for j in range(max(0, j0 - k), min(NY, j0 + k + 1)):
            if (i * G - x) ** 2 + (j * G - y) ** 2 < VIA_SEP * VIA_SEP:
                via_blk[i, j] = True

def pad_ok_for_via(x, y):
    return not pad_vblk[to_cells(x, y)]

# v2: thermal vias next to Z1 (3 W SMB) into VBUF/GND copper on both layers; never on a pad
THERMAL_VIAS = [("VBUF", 32.6, 24.0), ("VBUF", 33.6, 24.0), ("VBUF", 32.6, 19.9), ("VBUF", 33.6, 19.9),
                ("GND", 37.4, 24.0), ("GND", 38.4, 24.0), ("GND", 37.4, 19.9), ("GND", 38.4, 19.9)]
for vn, x, y in THERMAL_VIAS:
    if not pad_ok_for_via(x, y):
        sys.exit(f"Thermal via {vn} at {x}/{y} touches a pad; board not saved")
    v = pcbnew.PCB_VIA(board); v.SetPosition(V(x, y)); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DR))
    v.SetNet(nets[vn]); board.Add(v)
    for L in (0, 1): paint_disk(L, x, y, VIA_D / 2 + PAINT_MARGIN, netid[vn])
    mark_via(x, y)

def blocked_map(nid, w):
    """cells where the centre line of a track of width w for net nid may not go"""
    r = w / 2 + CLR
    k = int(math.ceil(r / G))
    out = np.zeros((2, NX, NY), dtype=bool)
    for L in range(2):
        other = (cop[L] != 0) & (cop[L] != nid)
        # dilate 'other' by a disk of radius r
        acc = np.zeros_like(other)
        for di in range(-k, k + 1):
            for dj in range(-k, k + 1):
                if di * di + dj * dj <= (r / G) ** 2:
                    acc |= np.roll(np.roll(other, di, 0), dj, 1)
        out[L] = acc
    e = int(math.ceil((EDGE + w / 2) / G))
    out[:, :e, :] = True; out[:, -e:, :] = True; out[:, :, :e] = True; out[:, :, -e:] = True
    # antenna keep-out: no tracks at all
    a1, b1 = to_cells(ANT[0], ANT[1]); a2, b2 = to_cells(ANT[2], ANT[3])
    out[:, a1:a2 + 1, b1:b2 + 1] = True
    # Confine sensitive FB to the short corridor below pin 4 and the divider.
    # Above y=7.3 stay left of L1; SW must go around this corridor on both layers.
    if nid == netid["FB"]:
        allowed = np.zeros_like(out)
        for x1, y1, x2, y2 in ((12.0, 5.2, 13.8, 8.5), (12.0, 7.3, 14.8, 8.5)):
            i1, j1 = to_cells(x1, y1); i2, j2 = to_cells(x2, y2)
            allowed[:, i1:i2 + 1, j1:j2 + 1] = True
        out |= ~allowed
    elif nid == netid["SW"]:
        i1, j1 = to_cells(11.5, 5.0); i2, j2 = to_cells(14.8, 9.0)
        out[:, i1:i2 + 1, j1:j2 + 1] = True
    return out

DIRS = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
        (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
VIA_COST, BOTTOM_COST, BEND = 25.0, 1.6, 0.6

def astar(nid, w, sources, targets, blk, vblk):
    tset = set(targets)
    tx = sum(c[1] for c in targets) / len(targets); ty = sum(c[2] for c in targets) / len(targets)
    def hcost(i, j): return math.hypot(i - tx, j - ty) * 0.9
    pq = []; dist = {}; prev = {}
    for s in sources:
        dist[(s, -1)] = 0.0
        heapq.heappush(pq, (hcost(s[1], s[2]), 0.0, s, -1))
    while pq:
        f, d, n, dirn = heapq.heappop(pq)
        if d > dist.get((n, dirn), 1e18): continue
        if n in tset:
            path = [n]; key = (n, dirn)
            while key in prev: key = prev[key]; path.append(key[0])
            return path[::-1]
        L, i, j = n
        for k, (di, dj, c) in enumerate(DIRS):
            ni, nj = i + di, j + dj
            if not (0 <= ni < NX and 0 <= nj < NY): continue
            if blk[L, ni, nj] and (L, ni, nj) not in tset: continue
            if di and dj and (blk[L, i + di, j] or blk[L, i, j + dj]): continue
            nd = d + c * (BOTTOM_COST if L == 1 else 1.0) + (BEND if dirn not in (-1, k) else 0)
            m = (L, ni, nj)
            if nd < dist.get((m, k), 1e18):
                dist[(m, k)] = nd; prev[(m, k)] = (n, dirn)
                heapq.heappush(pq, (nd + hcost(ni, nj), nd, m, k))
        if not vblk[i, j]:
            m = (1 - L, i, j); nd = d + VIA_COST
            if nd < dist.get((m, -1), 1e18):
                dist[(m, -1)] = nd; prev[(m, -1)] = (n, dirn)
                heapq.heappush(pq, (nd + hcost(i, j), nd, m, -1))
    return None

def add_path(nname, path, w):
    nid = netid[nname]
    # simplify into straight runs; emit tracks and vias
    segs = []; start = path[0]
    for a, b, c in zip(path, path[1:], path[2:]):
        if a[0] != b[0] or b[0] != c[0] or (b[1] - a[1], b[2] - a[2]) != (c[1] - b[1], c[2] - b[2]):
            segs.append((start, b)); start = b
    segs.append((start, path[-1]))
    for a, b in segs:
        if a[0] != b[0]:
            v = pcbnew.PCB_VIA(board); v.SetPosition(V(a[1] * G, a[2] * G)); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DR))
            v.SetNet(nets[nname]); board.Add(v)
            for L in (0, 1): paint_disk(L, a[1] * G, a[2] * G, VIA_D / 2 + PAINT_MARGIN, nid)
            mark_via(a[1] * G, a[2] * G)
            continue
        if a == b: continue
        t = pcbnew.PCB_TRACK(board); t.SetStart(V(a[1] * G, a[2] * G)); t.SetEnd(V(b[1] * G, b[2] * G))
        t.SetWidth(mm(w)); t.SetLayer(LAYERS[a[0]]); t.SetNet(nets[nname]); board.Add(t)
    for n in path:
        paint_disk(n[0], n[1] * G, n[2] * G, w / 2 + PAINT_MARGIN, nid)

ORDER = ["FB", "EN", "SW", "BST", "MID", "SWG", "SWD", "ISET", "ADC", "LMOUT", "VIN", "VBUF", "BUS+", "3V3", "3V3E", "A", "B", "RX", "BASE", "TX_AC", "TX", "COL", "GND"]
missing = set(pad_cells) - set(ORDER)
if missing:
    sys.exit(f"Nets missing from routing order: {sorted(missing)}; board not saved")
failed = []
pour_links = []

def via_spots(g, blk, vblk, radius=2.5):
    ci = sum(c[1] for c in g) / len(g); cj = sum(c[2] for c in g) / len(g); R = int(radius / G)
    return [(0, i, j) for i in range(max(0, int(ci) - R), min(NX, int(ci) + R))
            for j in range(max(0, int(cj) - R), min(NY, int(cj) + R))
            if not vblk[i, j] and not blk[0, i, j]]

# v2: GND fan-out first. Every SMD GND pad gets a short F.Cu stub to its own via (never on a pad);
# GND is then carried by the pours on both layers (THT GND pads sit in both pours). No A* GND tree:
# connectivity is verified with pcbnew after the zone fill, the generator aborts otherwise.
gid, gw = netid["GND"], WID["GND"]
for g in pad_cells["GND"]:
    if any(c[0] == 1 for c in g):
        continue                                  # THT pad: in both pours
    blk = blocked_map(gid, gw)
    vb = blocked_map(gid, VIA_D)
    vblk = vb[0] | vb[1] | pad_vblk | via_blk
    path = astar(gid, gw, g, via_spots(g, blk, vblk), blk, np.ones_like(vblk))
    if path is None:
        sys.exit(f"GND fan-out failed near {g[0][1] * G:.1f}/{g[0][2] * G:.1f}; board not saved")
    path = path + [(1, path[-1][1], path[-1][2])]
    pour_links.append((round(path[-1][1] * G, 1), round(path[-1][2] * G, 1)))
    add_path("GND", path, gw)
print("GND fan-out vias:", len(pour_links))

for nname in ORDER:
    if nname == "GND":
        continue
    if nname not in pad_cells: continue
    nid = netid[nname]; w = WID[nname]
    groups = pad_cells[nname]
    groups = sorted(groups, key=lambda g: (g[0][2], g[0][1]))
    tree = list(groups[0])
    for g in groups[1:]:
        blk = blocked_map(nid, w)
        vb = blocked_map(nid, VIA_D)
        vblk = vb[0] | vb[1] | pad_vblk | via_blk
        path = astar(nid, w, g, tree, blk, vblk)
        if path is None:
            failed.append(nname); print("FAILED", nname, "group near", g[0][1] * G, g[0][2] * G); continue
        add_path(nname, path, w)
        tree += path + list(g)
    print("routed", nname)

if failed and os.environ.get("SPRINT_DEBUG_OUT"):
    board.Save(os.environ["SPRINT_DEBUG_OUT"]); print("debug board saved (unrouted)")
if failed:
    sys.exit(f"Unrouted nets: {sorted(set(failed))}; board not saved")

# GND pours on both layers, antenna keep-out as rule area
def zone(layer, netname, rect, keepout=False, priority=0):
    z = pcbnew.ZONE(board)
    z.SetAssignedPriority(priority)
    z.SetLayer(layer)
    if keepout:
        z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    else:
        z.SetNet(nets[netname]); z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    ol = z.Outline(); ol.NewOutline()
    x1, y1, x2, y2 = rect
    for p in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)): ol.Append(mm(p[0]), mm(p[1]))
    board.Add(z); return z
for L in (pcbnew.F_Cu, pcbnew.B_Cu):
    zone(L, "GND", (0.3, 0.3, BW - 0.3, BH - 0.3))
ka = zone(pcbnew.F_Cu, None, ANT, keepout=True); ka.SetLayerSet(pcbnew.LSET.AllCuMask())
# v2: VBUF copper around the Z1 cathode on both layers (heat spreading; GND side is the GND pour)
for L in (pcbnew.F_Cu, pcbnew.B_Cu):
    zone(L, "VBUF", (31.8, 19.3, 35.1, 24.6), priority=1)

# stitching vias GND
for x in np.arange(2.5, 27, 4.0):
    for y in np.arange(9.0, 42, 4.0):
        i, j = to_cells(x, y)
        if cop[0, i, j] == 0 and cop[1, i, j] == 0:
            ok = True
            k = int(0.9 / G)
            if (cop[:, max(0, i - k):i + k + 1, max(0, j - k):j + k + 1] != 0).any(): ok = False
            if not pad_ok_for_via(x, y): ok = False          # never on a pad (task #11)
            if ok:
                v = pcbnew.PCB_VIA(board); v.SetPosition(V(x, y)); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DR))
                v.SetNet(nets["GND"]); board.Add(v)

ds.SetBoardThickness(mm(1.6))
filler = pcbnew.ZONE_FILLER(board); filler.Fill(board.Zones())
board.BuildConnectivity()
unconn = board.GetConnectivity().GetUnconnectedCount(False)
if unconn:
    if os.environ.get("SPRINT_DEBUG_OUT"): board.Save(os.environ["SPRINT_DEBUG_OUT"])
    sys.exit(f"{unconn} unverbundene Verbindungen nach dem Fuellen (GND-Fluten {pour_links}); board not saved")
conf = via_pad_conflicts(board)
if conf:
    print("\n".join(conf))
    sys.exit(f"Via ueberlappt Pad: {len(conf)} Treffer; board not saved")
print("Pruefung Via/Pad: 0 Treffer")
board.Save(OUT)
print("saved", OUT, "failed:", failed)
