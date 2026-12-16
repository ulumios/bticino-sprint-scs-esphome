"""Erzeugt sprint-scs.kicad_pcb (Rev 4.0) aus der Netzliste des Schaltplans.

Aufruf mit KiCad-Python, nach gen_sch.py:  python.exe tools/gen_pcb.py
Platzierung von Hand (PLACE), Leistungsflaechen von Hand (ZONES), Signale per A*-Router mit Neuordnung,
4 Lagen: F/B Signale + GND-Flaeche, In1 durchgehend GND, In2 +3V3 mit Insel A3V3. Vor dem Speichern: 0 offene Verbindungen, keine Via in/an einem Pad.
Koordinaten in mm, Ursprung links oben, y nach unten.
"""
import heapq, itertools, math, os, sys, xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); PRJ = os.path.dirname(HERE); sys.path.insert(0, HERE)
import numpy as np, pcbnew
from design import *
OUT = os.path.join(PRJ, NAME + ".kicad_pcb")
BW, BH, RC = 41.0, 52.0, 1.0
ANT = (0.0, 42.75, 29.0, 52.0)           # Antennen-Sperrflaeche: kein Kupfer ausser den Stiftleisten-Pads
mm = pcbnew.FromMM; toM = pcbnew.ToMM
def V(x, y): return pcbnew.VECTOR2I(mm(float(x)), mm(float(y)))
F, B = pcbnew.F_Cu, pcbnew.B_Cu

PLACE = {   # ref: x, y, Drehung
    # mechanisch fest (wie v1/v2)
    "J1": (35.0, 3.7, 180), "JL": (2.0, 10.0, 0), "JR": (27.4, 10.0, 0),
    # Buseingang + Konstantstrom (Streifen rechts, Stromfluss von oben nach unten)
    "F1": (28.8, 3.9, 270), "D3": (25.9, 3.9, 90), "D1": (35.0, 9.5, 180), "U1": (35.0, 15.0, 180),
    "R1": (30.1, 20.2, 270), "R9": (30.1, 23.2, 270), "Z1": (36.0, 21.6, 0),
    "C1": (35.0, 30.8, 270), "C2": (35.0, 43.4, 270),
    # Schaltregler (oben links, Anordnung nach TI-Layoutbeispiel)
    "U2": (15.0, 4.5, 0), "L1": (10.2, 4.5, 180), "C7": (6.0, 4.5, 90), "C8": (3.6, 4.5, 90),
    "C4": (14.9, 7.3, 0), "C3": (14.4, 9.8, 0), "C6": (16.4, 1.5, 180), "JP1": (5.5, 10.0, 180),
    "R12": (20.0, 1.6, 180), "R13": (20.0, 3.1, 0), "R14": (20.0, 4.6, 180),
    "R16": (20.0, 6.1, 0), "R15": (20.0, 7.6, 180), "C12": (20.0, 9.2, 180),
    # Busnahe hochohmige Abgriffe
    "R3": (18.9, 12.0, 180), "R24": (18.9, 13.8, 180), "R18": (18.9, 15.6, 180),
    # Empfaenger
    "U3": (7.8, 15.2, 180), "R4": (13.6, 12.3, 0), "R5": (13.6, 13.6, 0), "R6": (13.6, 14.9, 0), "C9": (13.6, 16.8, 0),
    "C5": (5.2, 18.9, 0), "R2": (9.2, 18.9, 0),
    # Sender (nah an der Klemme)
    "R10": (23.6, 14.8, 270), "R11": (23.6, 14.0, 270), "D4": (23.1, 20.3, 0), "Q1": (18.7, 19.3, 0),
    "R7": (12.6, 19.3, 0), "C10": (15.0, 19.3, 0), "D2": (14.3, 21.2, 180), "R8": (14.0, 23.0, 180),
    # Stromumschaltung
    "Q2": (23.4, 24.0, 0), "R17": (23.4, 26.7, 180), "R19": (19.6, 22.2, 0), "R20": (19.6, 23.5, 0), "D5": (18.9, 25.6, 0),
    "Q3": (23.4, 29.4, 180), "R21": (20.1, 28.0, 0),
    # Selbstdiagnose
    "R38": (24.4, 32.1, 180), "C29": (24.4, 33.4, 180), "R39": (24.4, 34.6, 180),
    "R22": (24.4, 36.4, 0), "R23": (24.4, 37.7, 180), "C11": (24.4, 39.0, 180),
    # Ton hoeren
    "C30": (14.2, 24.8, 0), "R25": (14.2, 26.2, 0), "R26": (17.9, 28.0, 0), "D6": (14.9, 28.8, 0), "U5": (17.2, 33.7, 0),
    "R27": (11.8, 28.6, 180), "C15": (11.8, 27.3, 180), "C14": (14.6, 37.2, 0), "C13": (14.6, 38.4, 0), "R28": (16.9, 37.2, 180), "R29": (16.9, 38.4, 0),
    # Codec
    "U4": (8.2, 32.0, 0), "C16": (7.6, 28.2, 270), "C17": (8.7, 28.2, 270), "C25": (9.8, 28.2, 90),
    "C23": (12.0, 30.0, 0), "C24": (12.0, 31.1, 0), "C20": (12.0, 33.4, 0), "C18": (4.8, 31.6, 180), "C19": (4.8, 32.8, 180),
    "R30": (4.8, 28.8, 180), "R31": (4.8, 30.0, 180), "R37": (10.0, 25.1, 270), "C26": (6.6, 25.9, 0),
    # Ton sprechen
    "C27": (22.3, 31.9, 180), "R34": (22.3, 33.1, 180), "R36": (22.3, 34.3, 0), "R35": (22.3, 35.5, 0), "D7": (20.6, 38.5, 180),
    "C21": (6.6, 23.4, 180), "C22": (6.6, 20.9, 0), "R32": (10.4, 20.9, 0), "R33": (10.4, 22.6, 180),
    "FID1": (1.6, 1.6, 0), "FID2": (30.4, 50.3, 0), "FID3": (8.2, 40.4, 0),
    # Unterseite: nur Kupfer, keine Bestueckung
    "TP1": (25.9, 7.6, 0), "TP2": (38.6, 27.0, 0), "TP3": (10.5, 38.0, 0), "TP4": (14.0, 35.0, 0), "TP5": (6.0, 12.6, 0), "TP6": (6.0, 16.0, 0), "JP_TX": (18.0, 11.0, 0),
}
BOTTOM = {"TP1", "TP2", "TP3", "TP4", "TP5", "TP6", "JP_TX", "R11"}
PLANES = {"GND": "In1 + F/B", "+3V3": "In2", "A3V3": "In2-Insel"}          # Netze mit eigener Innenlage: jedes Pad bekommt eine Via
A3 = (3.4, 26.4, 22.9, 42.2)                                              # Insel A3V3 auf In2 (x1, y1, x2, y2)
ZONES = [   # Netz, Lage, Vieleck
    ("VIN", F, [(35.6, 8.4), (40.5, 8.4), (40.5, 13.75), (36.9, 13.75), (36.9, 11.2), (35.6, 11.2)]),
    ("LMOUT", F, [(28.9, 11.6), (33.4, 11.6), (33.4, 14.1), (39.3, 14.1), (39.3, 15.9), (33.4, 15.9), (33.4, 18.9), (31.4, 18.9), (31.4, 19.9), (28.9, 19.9)]),
    ("VBUF", F, [(32.2, 20.1), (36.4, 20.1), (36.4, 23.9), (40.3, 23.9), (40.3, 40.6), (33.3, 40.6), (33.3, 38.1), (37.3, 38.1), (37.3, 28.6), (32.2, 28.6)]),
    ("VBUF", B, [(32.0, 19.9), (36.6, 19.9), (36.6, 25.0), (32.0, 25.0)]),
    ("+3V3", F, [(2.6, 4.8), (7.9, 4.8), (7.9, 2.6), (9.5, 2.6), (9.5, 8.3), (6.95, 8.3), (6.95, 10.9), (5.65, 10.9), (5.65, 8.3), (2.6, 8.3)]),
    ("SW", F, [(10.9, 2.6), (12.2, 2.6), (12.9, 4.15), (13.8, 4.15), (13.8, 4.85), (12.9, 4.85), (12.2, 6.4), (10.9, 6.4)]),
    ("VBUF", F, [(13.2, 5.15), (14.45, 5.15), (14.6, 8.1), (13.9, 8.6), (13.9, 11.0), (11.8, 11.0), (11.8, 8.4), (13.2, 6.9)]),
]
# Fuer GND freigehaltene Bereiche (nur Sperre fuer den Router, gefuellt durch die GND-Flaeche): Eingangsschleife des Schaltreglers,
# auf F direkter Weg C4.2/C3.2 -> unter U2 hindurch -> U2.1, auf B ungeschnittene Masse unter U2/C4/C3
RESERVE = [(F, [(14.8, 2.9), (15.2, 2.9), (15.2, 5.9), (16.0, 6.5), (16.0, 9.0), (15.0, 9.0), (14.95, 6.0), (14.8, 5.9)]),
           (B, [(11.2, 2.0), (17.4, 2.0), (17.4, 11.0), (11.2, 11.0)])]
SOLID = {"U1", "Z1", "D1", "C1", "C2", "U2", "L1", "C3", "C7", "C8", "JP1"}      # vollflaechiger Anschluss (Waerme/Strom)
FIXED_VIAS = [("VBUF", x, y) for x in (32.6, 33.6, 34.6) for y in (23.75,)] + [("VBUF", 32.6, 19.95 + 0.0)] * 0 + \
             [("GND", x, y) for x in (39.0, 38.1, 37.2) for y in (19.6,)] + \
             [("GND", 15.0, 2.75), ("GND", 15.05, 6.15), ("GND", 15.6, 8.35), ("GND", 8.2, 32.0)] + \
             [("+3V3", x, 7.4) for x in (3.2, 4.2, 5.2)] + [("+3V3", 8.3, 7.4), ("+3V3", 9.1, 7.4)]
POWER = {"BUS_IN", "BUS+", "GND", "VIN", "LMOUT", "ISRC", "MID", "VBUF", "+3V3", "3V3E", "SW", "COL", "TXR"}
FINE = {n for n, l in NETS.items() if any(x.startswith("U4.") for x in l.split())}      # Codec, Pinraster 0,4 mm
def widths(n): return [0.2, 0.15] if n in FINE else [0.6, 0.4, 0.3, 0.2] if n in POWER else [0.25, 0.2, 0.15]
VIA_D, VIA_DR = 0.5, 0.3

# ------------------------------------------------------------------ Netzliste
root = ET.parse(os.path.join(PRJ, NAME + ".net.xml")).getroot()
pin_net = {(x.get("ref"), x.get("pin")): n.get("name") for n in root.iter("net") for x in n.iter("node")}
comps = {c.get("ref"): c for c in root.iter("comp")}
assert set(comps) == set(PLACE), (set(comps) ^ set(PLACE))
def short(n): return n[1:] if n.startswith("/") else n

def build(order, verbose=True):
    board = pcbnew.BOARD(); ds = board.GetDesignSettings(); ds.SetCopperLayerCount(4); ds.SetBoardThickness(mm(1.6))
    ds.m_TrackMinWidth = mm(0.15); ds.m_ViasMinSize = mm(0.5); ds.m_MinThroughDrill = mm(0.3); ds.m_CopperEdgeClearance = mm(0.3)
    ds.SetAuxOrigin(V(0, BH))
    tb = board.GetTitleBlock(); tb.SetTitle("Sprint SCS - ESP32-Interface"); tb.SetRevision(REV); tb.SetDate(DATE)
    nets = {}
    for full in sorted(set(pin_net.values())):
        n = pcbnew.NETINFO_ITEM(board, full); board.Add(n); nets[short(full)] = n
    # Kontur mit gerundeten Ecken
    def edge(shape, *p):
        s = pcbnew.PCB_SHAPE(board); s.SetShape(shape); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
        if shape == pcbnew.SHAPE_T_ARC: s.SetArcGeometry(V(*p[0]), V(*p[1]), V(*p[2]))
        else: s.SetStart(V(*p[0])); s.SetEnd(V(*p[1]))
        board.Add(s)
    S, A = pcbnew.SHAPE_T_SEGMENT, pcbnew.SHAPE_T_ARC; k = RC * (1 - math.sqrt(.5))
    edge(S, (RC, 0), (BW - RC, 0)); edge(S, (BW, RC), (BW, BH - RC)); edge(S, (BW - RC, BH), (RC, BH)); edge(S, (0, BH - RC), (0, RC))
    edge(A, (0, RC), (k, k), (RC, 0)); edge(A, (BW - RC, 0), (BW - k, k), (BW, RC))
    edge(A, (BW, BH - RC), (BW - k, BH - k), (BW - RC, BH)); edge(A, (RC, BH), (k, BH - k), (0, BH - RC))
    # Bauteile
    fps = {}; lib = os.path.join(PRJ, "Sprint.pretty")
    sheet = root.find(".//sheetpath")
    for ref, (x, y, rot) in PLACE.items():
        c = comps[ref]; fpn = c.findtext("footprint").split(":")[1]
        fp = pcbnew.FootprintLoad(lib, fpn); fp.SetFPID(pcbnew.LIB_ID("Sprint", fpn))
        fp.SetReference(ref); fp.SetValue(c.findtext("value"))
        ts = c.findtext("tstamps").split()[0]; fp.SetPath(pcbnew.KIID_PATH("/" + ts))
        fp.SetPosition(V(x, y)); board.Add(fp)
        if ref in BOTTOM: fp.Flip(V(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(rot)
        for pad in fp.Pads():
            n = pin_net.get((ref, pad.GetNumber()))
            if n: pad.SetNet(nets[short(n)])
            if ref in SOLID and n: pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        fit = PARTS[ref][7]
        fp.SetExcludedFromPosFiles(not fit); fp.SetExcludedFromBOM(not fit and ref != "R11"); fp.SetDNP(ref == "R11")
        for q in c.iter("field"):
            if q.get("name") in ("MPN", "Manufacturer", "LCSC"): fp.SetField(q.get("name"), q.text or "")
        fp.SetField("Description", PARTS[ref][6])
        for fl in fp.GetFields():
            if not fl.IsReference(): fl.SetVisible(False) if fl.GetName() != "Value" or fl.GetLayer() != pcbnew.F_Fab else None
        fps[ref] = fp

    # ---------------------------------------------------------------- Router
    G = 0.1; NX, NY = int(round(BW / G)) + 1, int(round(BH / G)) + 1; CLR = 0.19; PM = 0.03
    nid = {n: i + 1 for i, n in enumerate(sorted(nets))}
    cop = np.zeros((2, NX, NY), np.int32)
    gx, gy = np.meshgrid(np.arange(NX) * G, np.arange(NY) * G, indexing="ij")
    def cell(x, y): return int(round(x / G)), int(round(y / G))
    def paint(L, mask, n):
        sub = cop[L]; oth = mask & (sub != 0) & (sub != n); sub[mask & (sub == 0)] = n; sub[oth] = -1
    def disk(L, x, y, r, n):
        i0, j0 = cell(x, y); q = int(math.ceil(r / G)) + 1
        sl = (slice(max(0, i0 - q), i0 + q + 1), slice(max(0, j0 - q), j0 + q + 1))
        m = (gx[sl] - x) ** 2 + (gy[sl] - y) ** 2 <= r * r + 1e-9
        sub = cop[L][sl]; oth = m & (sub != 0) & (sub != n); sub[m & (sub == 0)] = n; sub[oth] = -1
    padinfo = []; groups = {}
    for fp in fps.values():
        for pad in fp.Pads():
            bb = pad.GetBoundingBox(); x1, y1 = toM(bb.GetX()), toM(bb.GetY()); x2, y2 = x1 + toM(bb.GetWidth()), y1 + toM(bb.GetHeight())
            n = short(pad.GetNetname()) if pad.GetNetname() else None
            Ls = [0, 1] if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else ([1] if pad.IsOnLayer(B) else [0])
            padinfo.append((x1, y1, x2, y2, n, Ls, fp.GetReference(), pad.GetNumber()))
    inside = lambda x1, y1, x2, y2, e=0: (gx >= x1 - e - 1e-6) & (gx <= x2 + e + 1e-6) & (gy >= y1 - e - 1e-6) & (gy <= y2 + e + 1e-6)
    padv = np.zeros((NX, NY), bool); r = VIA_D / 2 + 0.1 + G / 2
    for x1, y1, x2, y2, n, Ls, ref, num in padinfo:
        ex = 0.5 if ref.startswith("FID") else 0.0
        for L in Ls: paint(L, inside(x1, y1, x2, y2, ex + 0.05), nid[n] if n else -1)
        dx = np.maximum(np.maximum(x1 - ex - gx, gx - x2 - ex), 0); dy = np.maximum(np.maximum(y1 - ex - gy, gy - y2 - ex), 0)
        padv |= dx * dx + dy * dy < r * r
    def dil(mask, rad):
        out = mask.copy(); q = int(math.ceil(rad / G))
        for di in range(-q, q + 1):
            for dj in range(-q, q + 1):
                if 0 < di * di + dj * dj <= (rad / G) ** 2:
                    s = mask[max(0, -di):NX - max(0, di), max(0, -dj):NY - max(0, dj)]
                    out[max(0, di):NX + min(0, di), max(0, dj):NY + min(0, dj)] |= s
        return out
    # Leistungsflaechen: gelten im Raster als Kupfer des Netzes; Pads darin sind ohne Leiterbahn verbunden
    zcells = {}
    for n, lay, poly in ZONES:
        L = 0 if lay == F else 1; m = np.zeros((NX, NY), bool)
        for (xa, ya), (xb, yb) in zip(poly, poly[1:] + poly[:1]):
            if ya != yb:
                m ^= ((gy < ya) != (gy < yb)) & (gx < xa + (gy - ya) * (xb - xa) / (yb - ya))
        m &= ~dil((cop[L] != 0) & (cop[L] != nid[n]), 0.45)
        paint(L, m, nid[n]); core = ~dil(~m, 0.15)
        zcells.setdefault(n, []).append((L, core, m))
    for lay, poly in RESERVE:
        m = np.zeros((NX, NY), bool)
        for (xa, ya), (xb, yb) in zip(poly, poly[1:] + poly[:1]):
            if ya != yb: m ^= ((gy < ya) != (gy < yb)) & (gx < xa + (gy - ya) * (xb - xa) / (yb - ya))
        L = 0 if lay == F else 1; cop[L][m & (cop[L] == 0)] = nid["GND"]
    vsep = np.zeros((NX, NY), bool)
    def via(x, y, n):
        nonlocal vsep
        v = pcbnew.PCB_VIA(board); v.SetPosition(V(x, y)); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DR)); v.SetNet(nets[n]); board.Add(v)
        for L in (0, 1): disk(L, x, y, VIA_D / 2 + PM, nid[n])
        vsep |= (gx - x) ** 2 + (gy - y) ** 2 < 0.75 ** 2
    for n, x, y in FIXED_VIAS:
        if padv[cell(x, y)] and (x, y) != (8.2, 32.0): sys.exit(f"feste Via {n} {x}/{y} beruehrt Pad")
        via(x, y, n)
    edgeb = lambda w: ~inside(0.35 + w / 2, 0.35 + w / 2, BW - 0.35 - w / 2, BH - 0.35 - w / 2)
    antb = inside(*ANT, 0.2)
    def blocked(n, w):
        out = np.zeros((2, NX, NY), bool)
        for L in (0, 1): out[L] = dil((cop[L] != 0) & (cop[L] != nid[n]), w / 2 + CLR)
        out |= edgeb(w) | antb
        return out
    isl = inside(*A3, 0.45); core3 = inside(*A3, -0.35)
    def viablk(n):
        b = blocked(n, VIA_D); o = b[0] | b[1] | padv | vsep
        return o | ~core3 if n == "A3V3" else (o | isl if n == "+3V3" else o)
    DIRS = [(1, 0, 1.), (-1, 0, 1.), (0, 1, 1.), (0, -1, 1.), (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]
    def astar(src, tgt, blk, vb, viac=30., botc=1.5):
        ts = set(tgt); tx1 = min(c[1] for c in tgt); tx2 = max(c[1] for c in tgt); ty1 = min(c[2] for c in tgt); ty2 = max(c[2] for c in tgt)
        h = lambda i, j: math.hypot(max(tx1 - i, 0, i - tx2), max(ty1 - j, 0, j - ty2))
        pq = []; dist = {}; prev = {}; sset = set(src)
        for s in src: dist[(s, -1)] = 0.; heapq.heappush(pq, (h(s[1], s[2]), 0., s, -1))
        while pq:
            _, d, n, dr = heapq.heappop(pq)
            if d > dist.get((n, dr), 1e18): continue
            if n in ts:
                path = [n]; key = (n, dr)
                while key in prev: key = prev[key]; path.append(key[0])
                return path[::-1]
            L, i, j = n
            for kk, (di, dj, c) in enumerate(DIRS):
                if dr >= 0 and DIRS[dr][0] * di + DIRS[dr][1] * dj < 0: continue      # keine Spitzkehren
                ni, nj = i + di, j + dj
                if not (0 <= ni < NX and 0 <= nj < NY): continue
                m = (L, ni, nj)
                if blk[L, ni, nj] and m not in ts and m not in sset: continue
                nd = d + c * (botc if L else 1.) + (1.5 if dr not in (-1, kk) else 0)
                if dr >= 0 and dr != kk and DIRS[dr][0] * di + DIRS[dr][1] * dj == 0: nd += 6   # 90-Grad-Ecken meiden
                if nd < dist.get((m, kk), 1e18) - 1e-9: dist[(m, kk)] = nd; prev[(m, kk)] = (n, dr); heapq.heappush(pq, (nd + h(ni, nj), nd, m, kk))
            if not vb[i, j]:
                m = (1 - L, i, j); nd = d + viac
                if nd < dist.get((m, -1), 1e18) - 1e-9: dist[(m, -1)] = nd; prev[(m, -1)] = (n, dr); heapq.heappush(pq, (nd + h(i, j), nd, m, -1))
        return None
    def emit(n, path, w):
        st = path[0]; seg = []
        for a, b, c in zip(path, path[1:], path[2:]):
            if a[0] != b[0] or b[0] != c[0] or (b[1] - a[1], b[2] - a[2]) != (c[1] - b[1], c[2] - b[2]): seg.append((st, b)); st = b
        seg.append((st, path[-1]))
        for a, b in seg:
            if a == b: continue
            if a[0] != b[0]: via(a[1] * G, a[2] * G, n); continue
            t = pcbnew.PCB_TRACK(board); t.SetStart(V(a[1] * G, a[2] * G)); t.SetEnd(V(b[1] * G, b[2] * G)); t.SetWidth(mm(w)); t.SetLayer((F, B)[a[0]]); t.SetNet(nets[n]); board.Add(t)
        for p in path: disk(p[0], p[1] * G, p[2] * G, w / 2 + PM, nid[n])
    def cells_of(p):
        x1, y1, x2, y2 = p[:4]; cx, cy = (x1 + x2) / 2, (y1 + y2) / 2; hw, hh = (x2 - x1) * .2, (y2 - y1) * .2
        i1, j1 = cell(cx - hw, cy - hh); i2, j2 = cell(cx + hw, cy + hh)
        return [(L, i, j) for L in p[5] for i in range(i1, i2 + 1) for j in range(j1, j2 + 1)]
    for n in nets:
        gs = []
        zc = [[(L, int(i), int(j)) for i, j in zip(*np.nonzero(core))] for L, core, _ in zcells.get(n, [])]
        if n == "VBUF" and len(zc) == 3: zc = [zc[0] + zc[1], zc[2]]                       # Z1-Flaechen sind per Waermevia verbunden
        for p in padinfo:
            if p[4] != n: continue
            c = cells_of(p); hit = None
            for q, (L, core, _) in enumerate(zcells.get(n, [])):
                cx, cy = cell((p[0] + p[2]) / 2, (p[1] + p[3]) / 2)
                if L in p[5] and core[cx, cy]: hit = (0 if q < 2 else 1) if n == "VBUF" else q
            if hit is None: gs.append(c)
        groups[n] = zc + gs
    failed = []
    # U4: GND-Pins nach innen an die Waermeflaeche
    for num, dx, dy in (("2", 1, 0), ("5", 1, 0), ("10", 0, -1), ("20", 0, 1)):
        q = next(p for p in padinfo if p[6] == "U4" and p[7] == num); x, y = round((q[0] + q[2]) / 2, 1), round((q[1] + q[3]) / 2, 1)
        t = pcbnew.PCB_TRACK(board); t.SetStart(V(x, y)); t.SetEnd(V(x + dx * .8, y + dy * .8)); t.SetWidth(mm(0.15)); t.SetLayer(F); t.SetNet(nets["GND"]); board.Add(t)
        for k in range(9): disk(0, x + dx * k * .1, y + dy * k * .1, 0.1 + PM, nid["GND"])
    # Netze mit Innenlage: je SMD-Pad ein kurzer Stich auf eine eigene Via neben dem Pad, Rest ueber die Flaechen
    inzone = lambda p: any(core[cell((p[0] + p[2]) / 2, (p[1] + p[3]) / 2)] for L, core, _ in zcells.get(p[4], []) if L in p[5])
    skip = {("U4", "2"), ("U4", "5"), ("U4", "10"), ("U4", "20"), ("U4", "21")}
    for p in sorted((p for p in padinfo if p[4] in PLANES and len(p[5]) == 1 and (p[6], p[7]) not in skip and not inzone(p)), key=lambda p: (p[6] != "U4", (p[2] - p[0]) * (p[3] - p[1]))):
        n = p[4]; L = p[5][0]
        for w in ((0.2, 0.15) if p[6] == "U4" else (0.5, 0.3, 0.2)):
            g = cells_of(p); blk = blocked(n, w); vb = viablk(n); cx, cy = (p[0] + p[2]) / 2, (p[1] + p[3]) / 2
            m = ~vb & ~blk[L] & ((gx - cx) ** 2 + (gy - cy) ** 2 < 3.2 ** 2)
            tg = [(L, int(i), int(j)) for i, j in zip(*np.nonzero(m))]
            path = astar(g, tg, blk, np.ones((NX, NY), bool)) if tg else None
            if path: break
        if not path: failed.append(n); print("Stich fehlt", n, p[6], p[7]); continue
        emit(n, path + [(1 - L,) + path[-1][1:]], w)
    for n in order:
        gs = groups[n]
        if not gs: continue
        tree = list(gs[0]); rest = gs[1:]
        while rest:
            tc = [(sum(c[1] for c in tree) / len(tree), sum(c[2] for c in tree) / len(tree))]
            def near(g):
                a = np.array([c[1:] for c in tree[::3]] or [tree[0][1:]]); q = g[len(g) // 2]
                return float(np.min((a[:, 0] - q[1]) ** 2 + (a[:, 1] - q[2]) ** 2))
            rest.sort(key=near); g = rest.pop(0); path = None
            cand = []
            for w in widths(n):
                q = astar(g, tree, blocked(n, w), viablk(n))
                if q: cand.append((sum(math.hypot(a[1] - b[1], a[2] - b[2]) if a[0] == b[0] else 30 for a, b in zip(q, q[1:])), w, q))
            if cand:      # breiteste Bahn, solange der Weg hoechstens 25 % laenger als der kuerzeste ist
                lim = 1.25 * min(c[0] for c in cand) + 10; _, w, path = next(c for c in cand if c[0] <= lim)
            if not path: failed.append(n); print("  offen:", n, "bei", g[0][1] * G, g[0][2] * G); continue
            emit(n, path, w); tree += path + list(g)
    return board, fps, nets, failed, dict(cop=cop, cell=cell, padv=padv, vsep=lambda: vsep, viablk=viablk, via=via, gx=gx, gy=gy, padinfo=padinfo, inside=inside)

ORDER = ["FB", "BST", "SW", "EN", "BUS_IN", "BIAS", "VBUF", "BCLK", "MIC_N", "SDA", "VMID", "MIC_P", "ADCREF", "DACREF", 
         "LRCK", "ADOUT", "SCL", "DAIN", "DAC_P", "TON_LP", "INJ_MID", "TON_BUF", "ATT", "BIAS_RAW", "UNUSED_FB", "DRIVE_FB", "DAC_AC", "TON_HV", 
         "DRIVE", "INJ_LIMIT", "ADC_3V3", "INJ_OPEN", "INJ_AC", "COL", "TXR", "BASE", "TX_AC", "ISRC", "MID", "SWG", "SWD", "ISET", 
         "ADC", "A", "B", "BUS+", "3V3E", "VIN", "LMOUT", "RX", "TX"]
assert set(ORDER) | set(PLANES) == set(NETS) and len(ORDER) == len(set(ORDER))

def finish(board, fps, nets, R):
    def zone(n, lays, poly, prio=0, keep=False, thermal=True):
        z = pcbnew.ZONE(board); z.SetAssignedPriority(prio)
        if keep:
            z.SetIsRuleArea(True); z.SetLayerSet(pcbnew.LSET.AllCuMask()); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
            z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False); z.SetZoneName("ESP32-Antenne")
        else:
            z.SetLayer(lays); z.SetNet(nets[n]); z.SetLocalClearance(mm(0.2)); z.SetMinThickness(mm(0.2))
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(0.2)); z.SetThermalReliefSpokeWidth(mm(0.3))
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); z.SetZoneName(f"{n}_{board.GetLayerName(lays)}")
        o = z.Outline(); o.NewOutline()
        for p in poly: o.Append(mm(p[0]), mm(p[1]))
        board.Add(z); return z
    m, e = 0.4, 0.6
    for n, L in (("GND", F), ("GND", B), ("GND", pcbnew.In1_Cu), ("+3V3", pcbnew.In2_Cu)): zone(n, L, [(m + e, m), (BW - m - e, m), (BW - m, m + e), (BW - m, BH - m - e), (BW - m - e, BH - m), (m + e, BH - m), (m, BH - m - e), (m, m + e)])
    for i, (n, L, p) in enumerate(ZONES): zone(n, L, p, prio=i + 1)
    x1, y1, x2, y2 = A3; zone("A3V3", pcbnew.In2_Cu, [(x1, y1), (x2, y1), (x2, y2), (x1, y2)], prio=20)
    zone(None, None, [(ANT[0], ANT[1]), (ANT[2], ANT[1]), (ANT[2], ANT[3]), (ANT[0], ANT[3])], keep=True)
    # GND-Stitching
    for x in np.arange(1.0, BW, 3.0):
        for y in np.arange(1.2, BH, 3.2):
            for ox, oy in ((0, 0), (.6, 0), (0, .6), (-.6, 0), (0, -.6)):
                xx, yy = round(x + ox, 1), round(y + oy, 1)
                if not (0.8 < xx < BW - 0.8 and 0.8 < yy < BH - 0.8): continue
                i, j = R["cell"](xx, yy)
                near = (R["gx"] - xx) ** 2 + (R["gy"] - yy) ** 2 < 0.75 ** 2
                if R["viablk"]("GND")[i, j] or ((R["cop"] != 0) & near).any(): continue
                R["via"](xx, yy, "GND"); break
    pcbnew.ZONE_FILLER(board).Fill(board.Zones()); board.BuildConnectivity()

def silk(board, fps):
    """Beschriftung: feste Texte, danach jede Referenz an die erste kollisionsfreie Position."""
    S = pcbnew.F_SilkS; occ = []                       # belegte Rechtecke je Seite: (seite, x1, y1, x2, y2)
    def box(it, e=0.0):
        if isinstance(it, pcbnew.PCB_TEXT): b = it.GetEffectiveTextShape().BBox(); return tuple(toM(v) for v in (b.GetX(), b.GetY(), b.GetRight(), b.GetBottom()))
        b = it.GetBoundingBox(); return (toM(b.GetX()) - e, toM(b.GetY()) - e, toM(b.GetRight()) + e, toM(b.GetBottom()) + e)
    def free(side, b):
        if b[0] < 0.25 or b[1] < 0.25 or b[2] > BW - 0.25 or b[3] > BH - 0.25: return False
        return not any(s == side and b[0] < o[2] and b[2] > o[0] and b[1] < o[3] and b[3] > o[1] for s, *o in occ)
    for fp in fps.values():
        for pad in fp.Pads():
            b = box(pad, 0.2)
            if pad.IsOnLayer(F): occ.append((0, *b))
            if pad.IsOnLayer(B): occ.append((1, *b))
        for it in fp.GraphicalItems():
            if it.GetLayer() == S: occ.append((0, *box(it, 0.12)))
        fab = [box(it) for it in fp.GraphicalItems() if it.GetLayer() == pcbnew.F_Fab and it.GetClass() == "PCB_SHAPE"]
        if fab: occ.append((0, min(b[0] for b in fab), min(b[1] for b in fab), max(b[2] for b in fab), max(b[3] for b in fab)))   # Koerper
        for it in fp.GraphicalItems():
            if it.GetLayer() == pcbnew.B_SilkS: occ.append((1, *box(it, 0.12)))
    def line(a, b):
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(S); s.SetStart(V(*a)); s.SetEnd(V(*b)); s.SetWidth(mm(0.15)); board.Add(s); occ.append((0, *box(s, 0.1)))
    def txt(t, x, y, h=1.0, w=None, side=0, ang=0, bold=False):
        q = pcbnew.PCB_TEXT(board); q.SetText(t); q.SetLayer((S, pcbnew.B_SilkS)[side]); q.SetTextSize(V(w or h, h)); q.SetTextThickness(mm(max(0.15, h * (0.18 if bold else 0.15))))
        q.SetPosition(V(x, y)); q.SetTextAngleDegrees(ang)
        if side: q.SetMirrored(True)
        b = box(q, 0.05)
        if not free(side, b): print("  Text kollidiert:", t, [round(v, 1) for v in b])
        board.Add(q); occ.append((side, *b))
    # Umriss des Huckepack-Moduls (nur wo keine Pads liegen)
    for a, b in (((1.2, 47.4), (1.2, 51.0)), ((1.2, 51.0), (28.2, 51.0)), ((28.2, 51.0), (28.2, 47.4))): line(a, b)
    txt("BUS+", 30.55, 3.7, ang=90); txt("BUS-", 39.55, 3.7, ang=90)
    txt("SPRINT SCS", 14.7, 45.2, 1.6, bold=True); txt(f"Rev {REV}", 14.7, 47.6, 1.2); txt("Antenne hier, USB-C oben", 14.7, 49.7, 1.0, 0.9)
    txt("USB nur ohne Bus", 36.25, 50.95, 1.0, 0.64)
    # Unterseite
    txt("SPRINT SCS", 14.7, 45.0, 1.8, side=1, bold=True); txt(f"Rev {REV}  {DATE[:7]}", 14.7, 47.4, 1.2, side=1); txt("JLCJLCJLCJLC", 14.7, 49.8, 1.0, side=1)
    txt("BUS+", 32.7, 6.5, side=1); txt("BUS-", 37.3, 6.5, side=1)
    txt("USB nur ohne Bus", 34.9, 42.0, 1.0, 0.8, side=1); txt("oder potentialfrei!", 34.9, 43.6, 1.0, 0.75, side=1)
    for y, t in ((10.0, "3V3"),): txt(t, 4.7, y, side=1)
    for y, t in ((22.7, "TX 27"), (25.24, "RX 26"), (27.78, "ISET 25"), (37.94, "VBUF 34")): txt(t, 26.0 - len(t) * 0.46, y, side=1)
    for ref in sorted(BOTTOM):
        fps[ref].Reference().SetVisible(False); x, y, _ = PLACE[ref]
        if ref[:2] == "TP": txt(PARTS[ref][1], x - (1.7 if ref == "TP1" else 0), y + (1.88 if ref in ("TP1", "TP2") else 1.6), side=1)
    txt("JP_TX Sprechen", 13.0, 8.9, 1.0, 0.9, side=1)
    for ref in ("FID1", "FID2", "FID3"): fps[ref].Reference().SetVisible(False)
    # Referenzen
    miss = []; fixed = []; hidden = []
    for ref, x, y, a in (("JL", 2.9, 48.1, 0), ("JR", 26.5, 48.1, 0), ("C1", 31.3, 37.1, 0), ("C2", 32.6, 49.6, 0), ("Z1", 40.17, 21.6, 90), ("R9", 31.46, 23.2, 90), ("D3", 25.9, 0.95, 0),
                         *((r, 22.45, PLACE[r][1], 0) for r in ("R12", "R13", "R14", "R16", "R15")), ("C12", 22.75, 9.2, 0),
                         *((r, 15.85, PLACE[r][1], 0) for r in ("R4", "R5", "R6")), ("C9", 16.5, 16.9, 0), ("R3", 21.05, 12.2, 90), ("R18", 21.05, 15.5, 90)):
        fixed.append(ref)
        q = fps[ref].Reference(); q.SetLayer(S); q.SetTextSize(V(1, 1)); q.SetTextThickness(mm(0.15)); q.SetKeepUpright(False); q.SetTextAngleDegrees(a); q.SetPosition(V(x, y)); occ.append((0, *box(q, .05)))
    for r in ("R24", "R33"): fps[r].Reference().SetVisible(False); fixed.append(r); hidden.append(r)
    for ref in sorted(fps, key=lambda r: (r not in ("U1", "U2", "U3", "L1", "Z1", "D1", "C1", "C2", "J1"), PLACE[r][1])):
        if ref[:2] in ("TP", "FI") or ref in fixed or ref in BOTTOM: continue
        fp = fps[ref]; q = fp.Reference(); q.SetLayer(S); q.SetVisible(True); q.SetTextThickness(mm(0.15)); q.SetKeepUpright(False)
        cb = [1e9, 1e9, -1e9, -1e9]
        for it in list(fp.Pads()) + [g for g in fp.GraphicalItems() if g.GetLayer() in (S, pcbnew.F_Fab) and g.GetClass() == "PCB_SHAPE"]:
            b = box(it); cb = [min(cb[0], b[0]), min(cb[1], b[1]), max(cb[2], b[2]), max(cb[3], b[3])]
        cx, cy = (cb[0] + cb[2]) / 2, (cb[1] + cb[3]) / 2; done = False
        for h, ww in ((1.0, 1.0), (1.0, 0.85)):
            q.SetTextSize(V(ww, h))
            for ang in (0, 90):
                q.SetTextAngleDegrees(ang); q.SetPosition(V(cx, cy)); b = box(q); tw, th = (b[2] - b[0]) / 2, (b[3] - b[1]) / 2
                cand = []
                for g in (0.25, 0.35, 0.6, 1.0):
                    for sh in (0, .4, -.4, .8, -.8, 1.3, -1.3):
                        cand += [(cx + sh, cb[1] - g - th), (cx + sh, cb[3] + g + th), (cb[2] + g + tw, cy + sh), (cb[0] - g - tw, cy + sh)]
                cand.sort(key=lambda p: math.hypot((p[0] - cx), (p[1] - cy)) + (0 if p[0] < cb[2] + 4 else 5))
                for x, y in cand:
                    if free(0, (x - tw - .1, y - th - .1, x + tw + .1, y + th + .1)):
                        q.SetPosition(V(x, y)); occ.append((0, x - tw - .1, y - th - .1, x + tw + .1, y + th + .1)); done = True; break
                if done: break
            if done: break
        if not done and ref in ("J1", "R10", "U5"):      # kein Platz daneben: Referenz auf dem Bauteilkoerper (nur unbestueckt sichtbar)
            q.SetTextAngleDegrees(90); q.SetTextSize(V(0.85, 1)); q.SetPosition(V(cx, cy)); done = True
        if not done: q.SetVisible(False); hidden.append(ref); done = True      # ohne Platz: nur im Bestueckungsplan (F.Fab)
        if not done: miss.append(ref)
    print("Referenz nur im Bestueckungsplan:", len(hidden), hidden)
    return miss

def rules():
    """Entwurfsregeln im Projekt: mindestens so streng wie die JLCPCB-Grenzwerte, keine Pruefung abgeschaltet."""
    import json
    p = os.path.join(PRJ, NAME + ".kicad_pro"); d = json.load(open(p, encoding="utf8")); ds = d["board"]["design_settings"]
    ds["rules"].update(min_clearance=0.15, min_track_width=0.15, min_connection=0.15, min_copper_edge_clearance=0.3, min_hole_clearance=0.25,
                       min_hole_to_hole=0.45, min_through_hole_diameter=0.3, min_via_diameter=0.5, min_via_annular_width=0.1,
                       min_silk_clearance=0.15, min_text_height=1.0, min_text_thickness=0.15, min_resolved_spokes=2)
    for k, v in ds["rule_severities"].items():
        if v == "ignore": ds["rule_severities"][k] = "warning"
    for c in d["net_settings"]["classes"]: c.update(clearance=0.15, track_width=0.2, via_diameter=0.5, via_drill=0.3)
    ds["drc_exclusions"] = []; d["erc"] = dict(d.get("erc", {}), erc_exclusions=[], meta={"version": 0}, rule_severities=dict(ERC_SEV))
    json.dump(d, open(p, "w", encoding="utf8"), indent=2)

ERC_SEV = {k: "error" for k in ("bus_to_net_conflict conflicting_netclasses different_unit_footprint different_unit_net duplicate_pins duplicate_reference "
            "duplicate_sheet_names hier_label_mismatch label_dangling missing_input_pin multiple_net_names no_connect_connected no_connect_dangling "
            "pin_not_connected pin_not_driven pin_to_pin power_pin_not_driven similar_labels unannotated wire_dangling").split()}
ERC_SEV.update({k: "warning" for k in ("bus_definition_conflict bus_entry_needed endpoint_off_grid extra_units footprint_filter footprint_link_issues four_way_junction "
            "global_label_dangling label_multiple_wires lib_symbol_issues lib_symbol_mismatch missing_bidi_pin missing_power_pin missing_unit simulation_model_issue "
            "single_global_label unconnected_wire_endpoint unit_value_mismatch unresolved_variable").split()})

if __name__ == "__main__":
    order = list(ORDER); best = None
    if "--suche" in sys.argv:      # Hilfsmodus: Reihenfolgen probieren, nichts speichern
        import random
        rnd = random.Random(int(sys.argv[sys.argv.index("--suche") + 1])); sc = 99
        for k in range(12):
            o = list(order)
            if k or rnd.random() < .8:
                for _ in range(3): i = rnd.randrange(5, 32); n = o.pop(i); o.insert(max(5, i + rnd.randint(-8, 8)), n)
            f = build(o)[3]; f0 = list(dict.fromkeys(f)); print(len(f), f0, flush=True)
            if not f: print("ORDER =", o, flush=True); sys.exit(0)
            if len(f) <= sc: sc = len(f); order = [n for n in f0 if n in o] + [n for n in o if n not in f0]; order = [n for n in order if n in o[:5]] + [n for n in order if n not in o[:5]]
        sys.exit(1)
    for attempt in range(8):
        board, fps, nets, failed, R = build(order)
        print(f"Versuch {attempt + 1}: offen {sorted(set(failed))}", flush=True)
        if best is None or len(failed) < best[0]: best = (len(failed), list(order))
        if not failed: break
        f0 = [n for n in dict.fromkeys(failed) if n != "GND"]; order = f0 + [n for n in order if n not in f0]
    finish(board, fps, nets, R); miss = silk(board, fps)
    un = board.GetConnectivity().GetUnconnectedCount(False)
    tr = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"]; vi = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    print(f"offene Verbindungen: {un}; Leiterbahn F {sum(toM(t.GetLength()) for t in tr if t.GetLayer()==F):.0f} mm, B {sum(toM(t.GetLength()) for t in tr if t.GetLayer()==B):.0f} mm; Vias {len(vi)}; Referenz ohne Platz: {miss}")
    bad = [(round(toM(v.GetPosition().x), 2), round(toM(v.GetPosition().y), 2), p[6]) for v in vi for p in R["padinfo"] if not (p[6] == "U4" and abs(toM(v.GetPosition().x) - 8.2) < .01 and abs(toM(v.GetPosition().y) - 32.0) < .01)      # gewollte Via in der Waermeflaeche
           if math.hypot(max(p[0] - toM(v.GetPosition().x), 0, toM(v.GetPosition().x) - p[2]), max(p[1] - toM(v.GetPosition().y), 0, toM(v.GetPosition().y) - p[3])) < VIA_D / 2 + 0.1 - 1e-6]
    print("Via an Pad:", bad or "keine")
    ok = not (failed or un or bad or miss)
    board.Save(OUT if ok or "--debug" in sys.argv else os.path.join(PRJ, "debug.kicad_pcb"))
    rules()
    print("gespeichert" if ok else "NICHT FREIGEGEBEN"); sys.exit(0 if ok else 1)
