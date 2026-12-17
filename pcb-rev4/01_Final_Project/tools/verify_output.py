"""Unabhaengige Pruefung der Bestelldateien in 06_Order_Ready.

Liest nur Gerber.zip, BOM.csv, CPL.csv, die Schaltplan-Netzliste und die JLC/EasyEDA-Footprints (Cache), nicht die Platinendatei.
Aufruf mit KiCad-Python (numpy): python.exe tools/verify_output.py
"""
import csv, io, itertools, json, math, os, re, sys, zipfile, xml.etree.ElementTree as ET
from collections import defaultdict
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PRJ = os.path.dirname(HERE); TOP = os.path.dirname(PRJ); sys.path.insert(0, HERE)
from design import PARTS, REV, NAME, NETS, SOCKETS, SOCKET_PARTS
O = os.path.join(TOP, "06_Order_Ready"); G = 0.04; W, H = 41.0, 52.0; NX, NY = int(W / G) + 1, int(H / G) + 1
bad = []
def chk(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f" - {info}" if info != "" else ""))
    if not ok: bad.append(name)
z = zipfile.ZipFile(os.path.join(O, "Gerber.zip")); F = {n: z.read(n).decode("utf8") for n in z.namelist()}
need = ["F_Cu.gtl", "In1_Cu.g1", "In2_Cu.g2", "B_Cu.gbl", "F_Mask.gts", "B_Mask.gbs", "F_Paste.gtp", "F_Silkscreen.gto", "B_Silkscreen.gbo", "Edge_Cuts.gm1", "PTH.drl", "job.gbrjob"]
chk("Gerber.zip vollstaendig", sorted(F) == sorted(f"{NAME}-{n}" for n in need), ", ".join(sorted(n[len(NAME) + 1:] for n in F)))
def L(s): return F[f"{NAME}-{s}"]
chk("Revision in allen Gerbern", all(f",{REV}*%" in re.search(r"%TF.ProjectId.*", v)[0] for n, v in F.items() if re.search(r"\.g(t|b|m|\d)", n[-4:]) and "job" not in n), "Rev " + REV)
dates = {re.search(r"CreationDate,([^*\n]+)", v)[1][:16] for n, v in F.items() if "CreationDate," in v}
chk("ein Erzeugungsstand", len(dates) <= 2, sorted(dates))

def parse(t):
    """Gerber X2 -> Objektliste (art, geometrie, polaritaet, netz, (ref, pin))"""
    ap = {}; obj = []; x = y = 0.; cur = None; net = None; pin = None; pol = 1; reg = False; pts = []; mode = 1
    for m in re.finditer(r"%([^%]*)%|([^*%\n]*)\*", t):
        if m[1] is not None:
            c = m[1].strip().rstrip("*")
            a = re.match(r"ADD(\d+)(\w+),([^*]*)", c)
            if a: ap[a[1]] = (a[2], [float(v) for v in a[3].split("X")])
            elif c.startswith("TO.N,"): net = c[5:]
            elif c.startswith("TO.P,"): pin = tuple(c[5:].split(",")[:2])
            elif c.startswith("TO.C,"): pass
            elif c == "TD": net = pin = None
            elif c.startswith("TD"): net, pin = (None if ".N" in c else net), (None if ".P" in c else pin)
            elif c.startswith("LP"): pol = 1 if c == "LPD" else -1
            continue
        c = m[2].strip()
        if not c or c.startswith("G04"): continue
        if c == "G36": reg = True; pts = []; continue
        if c == "G37":
            if len(pts) > 2: obj.append(("reg", pts, pol, net, pin))
            reg = False; continue
        g = re.match(r"(G0[123])", c)
        if g: mode = int(g[1][2]); c = c[3:]
        if re.fullmatch(r"D[1-9]\d+", c): cur = c[1:]; continue
        q = re.match(r"(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?(D0[123])?$", c)
        if not q or not c: continue
        nx = int(q[1]) / 1e6 if q[1] else x; ny = int(q[2]) / 1e6 if q[2] else y; op = q[5]
        if op == "D03": obj.append(("flash", (nx, ny, ap[cur]), pol, net, pin))
        elif op == "D01":
            P = [(x, y), (nx, ny)]
            if mode != 1:
                i, j = int(q[3] or 0) / 1e6, int(q[4] or 0) / 1e6; cx, cy = x + i, y + j; r = math.hypot(i, j); a0 = math.atan2(y - cy, x - cx); a1 = math.atan2(ny - cy, nx - cx)
                if mode == 3 and a1 <= a0: a1 += 2 * math.pi
                if mode == 2 and a1 >= a0: a1 -= 2 * math.pi
                n = max(4, int(abs(a1 - a0) * r / 0.05)); P = [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
            if reg: pts = (pts or [P[0]]) + P[1:]
            else: obj.append(("draw", (P, ap[cur][1][0]), pol, net, pin))
        elif op == "D02" and reg:
            if len(pts) > 2: obj.append(("reg", pts, pol, net, pin))
            pts = []
        x, y = nx, ny
    return obj
gx, gy = np.meshgrid(np.arange(NX) * G, np.arange(NY) * G, indexing="ij")
def box(x1, y1, x2, y2): return (slice(max(0, int(x1 / G) - 1), max(0, int(x2 / G) + 2)), slice(max(0, int(y1 / G) - 1), max(0, int(y2 / G) + 2)))
def seg(img, a, b, r, v):
    s = box(min(a[0], b[0]) - r, min(a[1], b[1]) - r, max(a[0], b[0]) + r, max(a[1], b[1]) + r); X, Y = gx[s], gy[s]
    dx, dy = b[0] - a[0], b[1] - a[1]; l = dx * dx + dy * dy; t = np.clip(((X - a[0]) * dx + (Y - a[1]) * dy) / l, 0, 1) if l else 0
    img[s][(X - a[0] - t * dx) ** 2 + (Y - a[1] - t * dy) ** 2 <= r * r] = v
def poly(img, p, v):
    xs, ys = [q[0] for q in p], [q[1] for q in p]; s = box(min(xs), min(ys), max(xs), max(ys)); X, Y = gx[s], gy[s]; m = np.zeros(X.shape, bool)
    for (xa, ya), (xb, yb) in zip(p, p[1:] + p[:1]):
        if ya == yb: continue
        j0 = max(0, int(min(ya, yb) / G) - 1 - s[1].start); j1 = max(0, int(max(ya, yb) / G) + 2 - s[1].start); i1_ = max(0, int(max(xa, xb) / G) + 2 - s[0].start)      # nur der betroffene Streifen
        u, v_ = X[:i1_, j0:j1], Y[:i1_, j0:j1]; m[:i1_, j0:j1] ^= ((v_ < ya) != (v_ < yb)) & (u < xa + (v_ - ya) * (xb - xa) / (yb - ya))
    img[s][m] = v
def raster(obj):
    img = np.zeros((NX, NY), bool)
    for k, d, pol, *_ in obj:
        v = pol > 0
        if k == "draw":
            for a, b in zip(d[0], d[0][1:]): seg(img, a, b, max(d[1] / 2, G / 2), v)
        elif k == "reg": poly(img, d, v)
        else:
            x, y, (t, a) = d
            if t == "C": seg(img, (x, y), (x, y), a[0] / 2, v)
            elif t == "R": poly(img, [(x - a[0] / 2, y - a[1] / 2), (x + a[0] / 2, y - a[1] / 2), (x + a[0] / 2, y + a[1] / 2), (x - a[0] / 2, y + a[1] / 2)], v)
            elif t == "RoundRect":
                c = [(x + a[i], y + a[i + 1]) for i in (1, 3, 5, 7)]; poly(img, c, v)
                for p, q in zip(c, c[1:] + c[:1]): seg(img, p, q, a[0], v)
            else: sys.exit("unbekannte Blende " + t)
    return img
def label(img):
    lab = np.zeros(img.shape, np.int32); n = 0
    runs = []; prev = []; par = []
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for i in range(img.shape[0]):
        c = np.concatenate(([0], img[i].astype(np.int8), [0])); d = np.diff(c); st, en = np.flatnonzero(d == 1), np.flatnonzero(d == -1); now = []; k = 0
        for a, b in zip(st, en):
            me = None
            for (pa, pb, pid) in prev:
                if pa < b and pb > a:
                    if me is None: me = find(pid)
                    else:
                        o = find(pid)
                        if o != me: par[o] = me
            if me is None: me = len(par); par.append(me)
            now.append((a, b, me)); runs.append((i, a, b, me))
        prev = now
    for i, a, b, m in runs: lab[i, a:b] = find(m) + 1
    return lab
# Kontur
e = [o for o in parse(L("Edge_Cuts.gm1")) if o[0] == "draw"]; P = [p for o in e for p in o[1][0]]; ends = defaultdict(int)
for o in e:
    for p in (o[1][0][0], o[1][0][-1]): ends[(round(p[0], 3), round(p[1], 3))] += 1
dim = (max(p[0] for p in P) - min(p[0] for p in P), max(p[1] for p in P) - min(p[1] for p in P))
chk("Kontur geschlossen", all(v == 2 for v in ends.values()), f"{len(e)} Elemente"); chk("Aussenmass 41 x 52 mm", abs(dim[0] - 41) < .001 and abs(dim[1] - 52) < .001, f"{dim[0]:.3f} x {dim[1]:.3f}")
# Kupfer: Netze aus der Geometrie rekonstruieren
fo, o1, o2, bo = (parse(L(n)) for n in ("F_Cu.gtl", "In1_Cu.g1", "In2_Cu.g2", "B_Cu.gbl")); fi, i1, i2, bi = map(raster, (fo, o1, o2, bo)); fl, l1, l2, bl = map(label, (fi, i1, i2, bi))
drl = []; tool = {}; t = None
for ln in L("PTH.drl").splitlines():
    if m := re.match(r"T(\d+)C([\d.]+)", ln): tool[m[1]] = float(m[2])
    elif m := re.match(r"T(\d+)$", ln): t = m[1]
    elif m := re.match(r"X(-?[\d.]+)Y(-?[\d.]+)$", ln): drl.append((float(m[1]), float(m[2]), tool[t]))
def flashes(o): return [(d[0], d[1], d[2][1][0], pin) for k, d, pol, net, pin in o if k == "flash"]
vf, vb = ({(round(x, 2), round(y, 2)) for x, y, w, pin in flashes(o) if pin is None} for o in (fo, bo)); dv = {(round(x, 2), round(y, 2)) for x, y, d in drl if d < .5}
chk("jede Via-Flaeche gebohrt und umgekehrt", vf == vb == dv, f"{len(dv)} Vias")
tf, tb = ({pin: (round(x, 2), round(y, 2)) for x, y, w, pin in flashes(o) if pin and pin[0] in ("J1", "JL", "JR")} for o in (fo, bo)); dt = {(round(x, 2), round(y, 2)) for x, y, d in drl if d >= .5}
chk("jedes THT-Pad gebohrt und umgekehrt", tf == tb and set(tf.values()) == dt and len(tf) == 32, f"{len(dt)} Bohrungen")
par = {}
def find(a):
    par.setdefault(a, a)
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
miss = 0; inner = defaultdict(list)
hole = {}
for x, y, d in drl:
    i, j = int(round(x / G)), int(round(y / G)); a, b = fl[i, j], bl[i, j]
    if not a or not b: miss += 1; continue
    par[find(("F", a))] = find(("B", b)); r = d / 2 + 0.06
    for nm, lab in (("1", l1), ("2", l2)):          # Innenlagen: Kupfer an der Bohrwand (Ring knapp ausserhalb der Bohrung)
        ring = {int(lab[int(round((x + r * math.cos(t)) / G)), int(round((y + r * math.sin(t)) / G))]) for t in np.arange(0, 6.28, .39)} - {0}
        hole[nm, x, y] = ring
        for c in ring: par[find((nm, c))] = find(("F", a)); inner[nm].append((x, y, c))
near = []                                            # Innenlagen: Abstand Bohrung zu fremdem Kupfer (JLC: Via 0,2 mm, THT 0,3 mm)
big = {nm: {int(c) for c in np.flatnonzero(np.bincount(lab.ravel()) * G * G > 20) if c} for nm, lab in (("1", l1), ("2", l2))}      # Flaechen; alles Kleinere sind die Pad-Ringe um die Bohrungen
for nm, lab in (("1", l1), ("2", l2)):
    for x, y, d in drl:
        lim = d / 2 + (0.2 if d < .5 else 0.3) - G; s_ = box(x - lim, y - lim, x + lim, y + lim); m = (gx[s_] - x) ** 2 + (gy[s_] - y) ** 2 < lim * lim
        if set(np.unique(lab[s_][m])) - {0} - hole[nm, x, y]: near.append((nm, x, y))
chk("Innenlagen: Abstand Bohrung zu fremdem Kupfer", not near, near[:3] or f"an Flaechen angeschlossen: In1 {sum(bool(hole['1', x, y] & big['1']) for x, y, d in drl)}, In2 {sum(bool(hole['2', x, y] & big['2']) for x, y, d in drl)} von {len(drl)} Bohrungen")
chk("jede Bohrung trifft Kupfer auf beiden Aussenlagen", miss == 0, f"{len(drl)} Bohrungen, Durchmesser {sorted(tool.values())}")
root = ET.parse(os.path.join(PRJ, NAME + ".net.xml")).getroot(); want = {(n.get("ref"), n.get("pin")): x.get("name") for x in root.iter("net") for n in x.iter("node")}
isl = defaultdict(set); pads = {}; nmis = []; n_of = defaultdict(set)
for side, obj, lab in (("F", fo, fl), ("B", bo, bl)):
    for k, d, pol, net, pin in obj:
        if k != "flash" or not pin: continue
        c = find((side, lab[int(round(d[0] / G)), int(round(d[1] / G))])); isl[c].add(want.get(pin)); n_of[want.get(pin)].add(c)
        pads.setdefault(pin, []).append(d)
        if want.get(pin) != net and not (want.get(pin) is None and (net in (None, "", "N/C"))): nmis.append((pin, net, want.get(pin)))
smt = {p for p in pads if not p[0].startswith("FID")}
chk("Pads in Gerber = Anschluesse im Schaltplan", set(want) <= set(pads) and all(p in want or p[0].startswith("FID") for p in pads), f"{len(want)} Anschluesse")
chk("Netznamen der Gerber-Pads = Schaltplan", not nmis, nmis[:3] or "")
jp = find(("F", fl[int(round(pads[('JP1', '1')][0][0] / G)), int(round(pads[('JP1', '1')][0][1] / G))]))
short = [v for v in isl.values() if len(v - {None}) > 1]
chk("keine Kurzschluesse (Kupferinseln gegen Netze)", short in ([], [{"+3V3", "/3V3E"}]), "einzige Verbindung zweier Netze: JP1 (+3V3/3V3E, gewollte Loetbruecke)" if short else "")
pl = {nm: [(isl[find((nm, c))], round(float((lab == c).sum()) * G * G)) for c in big[nm]] for nm, lab in (("1", l1), ("2", l2))}
chk("In1 ist eine zusammenhaengende Masseflaeche", [v[0] for v in pl["1"]] == [{"GND"}], f"{[v[1] for v in pl['1']]} mm2")
chk("In2 traegt nur die Flaechen +3V3 und A3V3", sorted(sorted(v[0] - {"/3V3E"}) for v in pl["2"]) == [["+3V3"], ["/A3V3"]], [(sorted(v[0]), f"{v[1]} mm2") for v in pl["2"]])
rest = [(nm, int(c)) for nm, lab in (("1", l1), ("2", l2)) for c in np.unique(lab) if c and c not in big[nm] and not any(int(c) in hole[nm, x, y] for x, y, d in drl)]
chk("Innenlagen: kein loses Kupfer", not rest, rest[:3] or "alles ausser den Flaechen gehoert zu Bohrungen")
chk("JP_TX ab Werk offen", find(("B", bl[tuple(int(round(v / G)) for v in pads[("JP_TX", "1")][0][:2])])) != find(("B", bl[tuple(int(round(v / G)) for v in pads[("JP_TX", "2")][0][:2])])), "Sprechweg elektrisch getrennt")
chk("keine offenen Netze", all(len(v) == 1 for n, v in n_of.items() if n), f"{len([n for n in n_of if n and not n.startswith('unconnected')])} Netze, je genau eine Kupferinsel")
# BOM / CPL
B = list(csv.DictReader(open(os.path.join(O, "BOM.csv"), encoding="utf8"))); C = {r["Designator"]: r for r in csv.DictReader(open(os.path.join(O, "CPL.csv"), encoding="utf8"))}
refs = {r: b for b in B for r in b["Designator"].split(",")}; fit = {r for r, p in PARTS.items() if p[7]} | set(SOCKETS); sch = {c.get("ref"): c for c in root.iter("comp")}
chk("BOM = CPL = bestueckte Teile des Schaltplans", set(refs) == set(C) == fit, f"{len(fit)} Teile, {len(B)} BOM-Zeilen"); chk("Stueckzahlen", all(int(b["Quantity"]) == len(b["Designator"].split(",")) for b in B))
fld = lambda r, n: next((q.text for q in sch[r].iter("field") if q.get("name") == n), None)
chk("LCSC/MPN/Wert/Footprint BOM = Schaltplan", all((b["LCSC Part #"], b["MPN"], b["Comment"], b["Footprint"]) == tuple(SOCKET_PARTS[r][i] for i in (3, 4, 1, 2)) if r in SOCKETS else r in sch and b["LCSC Part #"] == fld(r, "LCSC") and b["MPN"] == fld(r, "MPN") and b["Comment"] == sch[r].findtext("value") and sch[r].findtext("footprint") == "Sprint:" + b["Footprint"] for r, b in refs.items()))
chk("jede BOM-Zeile mit LCSC-Nummer", all(re.fullmatch(r"C\d+", b["LCSC Part #"]) for b in B)); chk("DNP nicht in BOM/CPL", not (({"R11", "JP1", "JP_TX", "JL", "JR"} | {f"TP{i}" for i in range(1, 7)}) & (set(refs) | set(C)))); chk("alles auf der Oberseite", {r["Layer"] for r in C.values()} == {"Top"})
# JLC-Footprint mit CPL-Lage und -Drehung auf die Gerber-Pads legen
worst = (0, ""); wrong = []
for r, c in C.items():
    if r not in refs or not os.path.exists(os.path.join(HERE, "easyeda_cache", refs[r]["LCSC Part #"] + ".json")): wrong.append((r, "kein BOM-Eintrag oder Footprint")); continue
    d = json.load(open(os.path.join(HERE, "easyeda_cache", refs[r]["LCSC Part #"] + ".json"), encoding="utf8"))["result"]["packageDetail"]["dataStr"]; hx, hy = float(d["head"]["x"]), float(d["head"]["y"])
    X, Y, a = float(c["Mid X"][:-2]), float(c["Mid Y"][:-2]), math.radians(float(c["Rotation"]))
    for s in d["shape"]:
        p = s.split("~")
        if p[0] != "PAD": continue
        ex, ey = (float(p[2]) - hx) * .254, -(float(p[3]) - hy) * .254; px, py = X + ex * math.cos(a) - ey * math.sin(a), Y + ex * math.sin(a) + ey * math.cos(a)
        if r in SOCKETS:                              # Teilstueck: Pin n der Buchse gehoert auf Pin a+n-1 der Lochreihe
            j, a0 = SOCKETS[r][:2]; near = min((math.hypot(q[0] - px, q[1] - py), k[1]) for k, v in pads.items() if k[0] == j for q in v)
            if near[0] > 0.1 or int(near[1]) != a0 + int(p[8]) - 1: wrong.append((r, p[8], near))
            continue
        num = "2" if r == "U1" and p[8] == "4" else p[8]
        near = min((math.hypot(q[0] - px, q[1] - py), k[1]) for k, v in pads.items() if k[0] == r for q in v)
        if near[1] != num and PARTS[r][0] not in ("R", "C", "L", "Polyfuse", "D_TVS"): wrong.append((r, num, near))
        if near[0] > worst[0]: worst = (near[0], r)
        if near[0] > 0.6: wrong.append((r, num, near))
chk("JLC-Footprint + CPL-Drehung trifft Pads mit gleicher Nummer", not wrong, wrong[:4] or f"groesste Abweichung Padmitte {worst[0]:.2f} mm ({worst[1]}, andere Padlaenge)")
belegt = [(j, i) for j, a, n, *_ in SOCKETS.values() for i in range(a, a + n)]
gebraucht = {(r, int(p)) for (r, p), n in want.items() if r in ("JL", "JR") and not n.startswith("unconnected")}
spalt = [b[1] - a[1] - a[2] for a, b in itertools.combinations(sorted(SOCKETS.values()), 2) if a[0] == b[0]]
chk("ESP-Buchsen: alle benutzten Pins belegt, Stuecke getrennt", len(belegt) == len(set(belegt)) and gebraucht <= set(belegt) and min(spalt) >= 1, f"{len(belegt)} von 30 Plaetzen, {len(gebraucht)} benutzt")
# Masken/Paste
BOT = {"R11", "JP_TX"} | {f"TP{i}" for i in range(1, 7)}; mk = raster(parse(L("F_Mask.gts"))); mo = all(mk[int(round(d[0] / G)), int(round(d[1] / G))] for p, v in pads.items() for d in v if p[0] not in BOT)
chk("Loetstopp ueber allen Pads offen", mo); pa = raster(parse(L("F_Paste.gtp"))); smd = [(p, d) for p, v in pads.items() for d in v if p[0] in fit and p[0] not in ("JL", "JR", "J1")]
ep = pads[("U4", "21")][0]; nop = [p for p, d in smd if not pa[int(round(d[0] / G)), int(round(d[1] / G))]]; w = box(ep[0] - .82, ep[1] - .82, ep[0] + .82, ep[1] + .82); cov = pa[w].mean()
chk("Paste auf allen SMD-Pads", nop == [("U4", "21")] and .4 < cov < .85, f"{len(smd)} Pads; Waermeflaeche U4 mit geteilter Paste, {cov * 100:.0f} % bedeckt")
mb = raster(parse(L("B_Mask.gbs"))); chk("Loetstopp der Unterseiten-Pads offen", all(mb[int(round(d[0] / G)), int(round(d[1] / G))] for p, v in pads.items() for d in v if p[0] in BOT), "R11, JP_TX, TP1-6")
via = [(x, y) for x, y, d in drl if d < .5 and math.hypot(x - ep[0], y - ep[1]) > .9]; chk("Vias abgedeckt (kein Maskenfenster, ausser Waermeflaeche U4)", not any(mk[int(round(x / G)), int(round(y / G))] for x, y in via), f"{len(via)} Vias")
ant = (gx < 28.9) & (gy < H - 42.85); chk("Antennenzone kupferfrei (ausser Stiftleisten)", not ((fi | bi | i1 | i2) & ant & (np.abs(gx - 2) > .9) & (np.abs(gx - 27.4) > .9)).any())
print("INFO Kupferflaeche F/In1/In2/B:", " / ".join(f"{m.mean() * 100:.0f} %" for m in (fi, i1, i2, bi)))
print("ERGEBNIS:", "ALLE PRUEFUNGEN BESTANDEN" if not bad else f"{len(bad)} FEHLER: {bad}"); sys.exit(1 if bad else 0)
