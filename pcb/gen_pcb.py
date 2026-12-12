"""Generate the Sprint SCS interface PCB (piggyback board under the ESP32 DevKit, 2 x 15 pads).

Run with KiCad's Python:
  <KiCad-Python> pcb/gen_pcb.py
Writes pcb/sprint-scs.kicad_pcb (placed, routed, GND pours filled).

Board 41 x 52 mm. ESP32 DevKit (51 x 27 mm, rows 25.4 mm apart, first pad 10 mm below the USB edge)
sits on two 1x15 headers on the left 28 mm; USB-C points to the top edge. The 12 mm strip on the right
carries the tall parts (bus pads, diode, LM317, Zener, two 10x10 electrolytics, R_TX).
Coordinates: mm, origin top-left, y down.
"""
import heapq, math, os, sys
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
    ("R1", "Resistor_SMD", "R_1206_3216Metric", 30.6, 21.9, 90, "30R", {"1": "LMOUT", "2": "VBUF"}, False),
    ("Z1", "Diode_SMD", "D_SMA", 36.0, 21.9, 0, "18V 1W", {"1": "VBUF", "2": "GND"}, False),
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
    ("R14", "Resistor_SMD", "R_0603_1608Metric", 18.2, 8.0, 0, "68k", {"1": "3V3", "2": "EN"}, False),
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
    ("JR", "Connector_PinHeader_2.54mm", "PinHeader_1x15_P2.54mm_Vertical", XR, Y1, 0, "ESP right", {"2": "GND", "6": "TX", "7": "RX"}, False),
]
POWER = {"BUS+", "GND", "VIN", "LMOUT", "VBUF", "3V3", "3V3E", "SW", "COL"}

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
silk_text("ESP32 USB ^", 21.0, 9.3, 0.8)
silk_text("Sprint SCS v1", 20.0, 47.5, 0.8, pcbnew.B_SilkS)

# ---------------------------------------------------------------- router
G = 0.1                                   # grid mm
NX, NY = int(BW / G) + 1, int(BH / G) + 1
CLR = 0.27                                # routing clearance (rule: 0.2)
WID = {n: (0.5 if n in POWER else 0.25) for n in nets}
VIA_D, VIA_DR = 0.6, 0.3
EDGE = 0.4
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
            for L in (0, 1): paint_disk(L, a[1] * G, a[2] * G, VIA_D / 2, nid)
            continue
        if a == b: continue
        t = pcbnew.PCB_TRACK(board); t.SetStart(V(a[1] * G, a[2] * G)); t.SetEnd(V(b[1] * G, b[2] * G))
        t.SetWidth(mm(w)); t.SetLayer(LAYERS[a[0]]); t.SetNet(nets[nname]); board.Add(t)
    for n in path:
        paint_disk(n[0], n[1] * G, n[2] * G, w / 2, nid)

ORDER = ["EN", "FB", "SW", "BST", "LMOUT", "VIN", "3V3", "3V3E", "A", "B", "RX", "BASE", "TX_AC", "TX", "COL", "VBUF", "BUS+", "GND"]
missing = set(pad_cells) - set(ORDER)
if missing:
    sys.exit(f"Nets missing from routing order: {sorted(missing)}; board not saved")
failed = []
for nname in ORDER:
    if nname not in pad_cells: continue
    nid = netid[nname]; w = WID[nname]
    groups = pad_cells[nname]
    groups = sorted(groups, key=lambda g: (g[0][2], g[0][1]))
    tree = list(groups[0])
    for g in groups[1:]:
        blk = blocked_map(nid, w)
        vb = blocked_map(nid, VIA_D)
        vblk = vb[0] | vb[1]
        path = astar(nid, w, g, tree, blk, vblk)
        if path is None:
            failed.append(nname); print("FAILED", nname); continue
        add_path(nname, path, w)
        tree += path + list(g)
    print("routed", nname)

if failed:
    sys.exit(f"Unrouted nets: {sorted(set(failed))}; board not saved")

# GND pours on both layers, antenna keep-out as rule area
def zone(layer, netname, rect, keepout=False):
    z = pcbnew.ZONE(board)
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

# stitching vias GND
for x in np.arange(2.5, 27, 4.0):
    for y in np.arange(9.0, 42, 4.0):
        i, j = to_cells(x, y)
        if cop[0, i, j] == 0 and cop[1, i, j] == 0:
            ok = True
            k = int(0.9 / G)
            if (cop[:, max(0, i - k):i + k + 1, max(0, j - k):j + k + 1] != 0).any(): ok = False
            if ok:
                v = pcbnew.PCB_VIA(board); v.SetPosition(V(x, y)); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DR))
                v.SetNet(nets["GND"]); board.Add(v)

ds.SetBoardThickness(mm(1.6))
filler = pcbnew.ZONE_FILLER(board); filler.Fill(board.Zones())
board.Save(OUT)
print("saved", OUT, "failed:", failed)
