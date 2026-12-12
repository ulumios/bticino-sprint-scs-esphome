"""Orthogonal router + SVG generator for the Sprint SCS perfboard (17 x 27, A-Q / 1-27).

Usage: python3 tools/route.py aufbau.html
Routes all nets, then replaces the perfboard drawing inside aufbau.html in place.
"""
import heapq, re, sys

COLS = "ABCDEFGHIJKLMNOPQ"
NC, NR = 17, 27
P = 22; X0 = 70; Y0 = 60
def X(c): return X0 + c * P
def Y(r): return Y0 + r * P
def h(s):
    m = re.fullmatch(r"([A-Q])(\d+)", s)
    return COLS.index(m.group(1)), int(m.group(2)) - 1
def name(n): return f"{COLS[n[0]]}{n[1]+1}"

# ---- nets: (colour class, pads) -------------------------------------------
NETS = {
    "gnd":  ("gnd",  "E4 M3 M2 L2 N1 N2 N3 O3 N4 M10 P10 Q10 Q9 O16 M21 O21 Q24 O27 Q11"),
    "bus":  ("bus",  "A1 B1 M12 Q17"),
    "v33":  ("v33",  "O1 O2 P7 Q7 Q6 P9 P12"),
    "vbuf": ("vbuf", "I1 I2 I3 J1 K1 L1 M1 C4"),
    "a":    ("sig",  "M16 M17 N16 M9"),
    "b":    ("sig",  "N20 O20 N21 M8"),
    "rxo":  ("sig",  "M7 P16 P17"),
    "tx":   ("sig",  "P27 Q27"),
    "base": ("sig",  "O23 P23 Q23"),
    "col":  ("sig",  "Q21 Q22"),
    "vin":  ("int",  "F1 G1"),
    "out":  ("int",  "H1 H2"),
    "nc":   ("nc",   "P8"),
}
BRIDGES = {
    "bus": [["A1", "B1"]], "vin": [["F1", "G1"]], "out": [["H1", "H2"]],
    "vbuf": [["I1", "I2", "I3"], ["I1", "J1", "K1", "L1", "M1"]],
    "v33": [["O1", "O2"], ["Q6", "Q7", "P7"]],
    "gnd": [["L2", "M2", "N2"], ["N1", "N2", "N3", "N4"], ["M2", "M3"], ["N3", "O3"], ["P10", "Q10", "Q9"], ["Q10", "Q11"]],
    "a": [["M16", "M17"], ["M16", "N16"]], "b": [["N20", "O20"], ["N20", "N21"]],
    "col": [["Q21", "Q22"]], "base": [["O23", "P23", "Q23"]],
    "rxo": [["P16", "P17"]], "tx": [["P27", "Q27"]],
}
ROUTE_ORDER = []

pad_net = {}
for n, (_, pads) in NETS.items():
    for p in pads.split():
        pad_net[h(p)] = n
# ESP32 is glued on top (headers cut short), so no header pins occupy holes.

# ---- routing state ----------------------------------------------------------
owner = {}      # node -> net (wire passing / junction)
orient = {}     # node -> 'H', 'V' or 'X'
edges_used = set()

def neighbors(n):
    c, r = n
    for dc, dr, o in ((1, 0, "H"), (-1, 0, "H"), (0, 1, "V"), (0, -1, "V")):
        m = (c + dc, r + dr)
        if 0 <= m[0] < NC and 0 <= m[1] < NR:
            yield m, o

def route(net, sources, targets, allow_cross):
    # Dijkstra over (node, incoming orientation); bends cost extra.
    BEND, CROSS, ESP_ZONE = 3.0, 100, 0.05
    dist = {}; prev = {}; pq = []
    for s in sources:
        dist[(s, None)] = 0
        heapq.heappush(pq, (0, s, None))
    while pq:
        d, n, o = heapq.heappop(pq)
        if d > dist.get((n, o), 1e9):
            continue
        if n in targets and (n, o) != (n, None) or (n in targets and n not in sources):
            path = [n]; key = (n, o)
            while key in prev:
                key = prev[key]; path.append(key[0])
            return path[::-1]
        for m, mo in neighbors(n):
            e = frozenset((n, m))
            if e in edges_used:
                continue
            cost = 1
            if m in pad_net and pad_net[m] != net:
                continue
            if m in owner and owner[m] != net:
                om = orient.get(m)
                if not allow_cross or om == "J" or om == mo:
                    continue
                cost += CROSS * (2 if om == "T" else 1)
            if o is not None and o != mo:
                if n in owner and owner[n] != net:   # cannot turn on a crossing
                    continue
                cost += BEND
            if m[0] <= 10 and 5 <= m[1]:
                cost += (6.0 if NETS[net][0] == "sig" else ESP_ZONE)
            nd = d + cost
            if nd < dist.get((m, mo), 1e9):
                dist[(m, mo)] = nd; prev[(m, mo)] = (n, o)
                heapq.heappush(pq, (nd, m, mo))
    return None

def groups_of(net):
    pads = [h(p) for p in NETS[net][1].split()]
    parent = {p: p for p in pads}
    def f(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for g in BRIDGES.get(net, []):
        for a, b in zip(g, g[1:]):
            parent[f(h(a))] = f(h(b))
    gs = {}
    for p in pads:
        gs.setdefault(f(p), set()).add(p)
    return list(gs.values())

import itertools
def run(order):
    global owner, orient, edges_used
    owner, orient, edges_used = {}, {}, set()
    wires, junctions = {}, []
    for net in order:
        gs = groups_of(net)
        gs.sort(key=lambda g: (min(p[1] for p in g), min(p[0] for p in g)))
        tree = set(gs[0])
        for g in gs[1:]:
            path = route(net, g, tree, True)
            if path is None:
                return None
            for a, b in zip(path, path[1:]):
                edges_used.add(frozenset((a, b)))
            for i, n in enumerate(path):
                if n in pad_net:
                    continue
                if n in owner and owner[n] != net:
                    continue
                if n in owner and owner[n] == net:
                    junctions.append((n, net)); orient[n] = "J"; continue
                a = path[i - 1]; b = path[i + 1]
                o_ = "H" if a[1] == b[1] else ("V" if a[0] == b[0] else "T")
                owner[n] = net; orient[n] = o_
            wires.setdefault(net, []).append(path)
            tree |= set(path) | g
    nx = sum(1 for n in owner for net, ps in wires.items() if net != owner[n] for p in ps if n in p)
    length = sum(len(p) for ps in wires.values() for p in ps)
    bends = 0
    for ps in wires.values():
        for p in ps:
            for a, b, c in zip(p, p[1:], p[2:]):
                if not ((a[0] == b[0] == c[0]) or (a[1] == b[1] == c[1])):
                    bends += 1
    return (nx * 100 + bends * 3 + length, nx, bends, length, wires, junctions, dict(owner))

best = None
def siglen(w): return sum(len(p) for n in ("a", "b", "rxo") for p in w.get(n, []))
for order in itertools.permutations(["gnd", "bus", "v33", "vbuf", "a", "b", "rxo"]):
    res = run(list(order))
    if not res:
        continue
    key = (res[1], siglen(res[4]), res[2], res[3])
    if best is None or key < best[0]:
        best = (key, res, list(order))
if best is None:
    sys.exit("no routable order")
_, (score, NX, NB, NL, wires, junctions, owner), ORDER = best
print("order", ORDER, "crossings", NX, "bends", NB, "len", NL)

def simplify(path):
    out = [path[0]]
    for i in range(1, len(path) - 1):
        a, b, c = out[-1], path[i], path[i + 1]
        if (a[0] == b[0] == c[0]) or (a[1] == b[1] == c[1]):
            continue
        out.append(b)
    out.append(path[-1])
    return out

# ---- SVG --------------------------------------------------------------------
o = []
W, H = 900, 700
o.append(f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Lochrasterplan 17 mal 27 Löcher mit rechtwinklig verlegten Drahtverbindungen: oben die Stromversorgung, links das ESP32-Board in den Spalten A bis K, rechts Komparator, Teiler und Sendestufe. Farbige Lötaugen und Drähte zeigen die Netze.">')
bx, by = X(0) - 14, Y(0) - 14
o.append(f'<rect x="{bx}" y="{by}" width="{16*P+28}" height="{26*P+28}" rx="3" class="board"/>')
for c in range(NC):
    o.append(f'<text x="{X(c)}" y="{by-8}" text-anchor="middle" class="t-xs">{COLS[c]}</text>')
for r in range(NR):
    o.append(f'<text x="{bx-6}" y="{Y(r)+3.5}" text-anchor="end" class="t-xs">{r+1}</text>')
ex1, ex2 = X(0) - 15, X(10) + 15
ey1, ey2 = Y(0) + 5.4 * P, Y(0) + 26.6 * P
o.append(f'<rect x="{ex1}" y="{ey1:.1f}" width="{ex2-ex1}" height="{ey2-ey1:.1f}" rx="5" class="esp-outline"/>')
for c in range(NC):
    for r in range(NR):
        n = (c, r)
        if pad_net.get(n) == "esp":
            o.append(f'<rect x="{X(c)-5}" y="{Y(r)-5}" width="10" height="10" class="hdr"/>')
        elif n not in pad_net:
            o.append(f'<circle cx="{X(c)}" cy="{Y(r)}" r="2.4" class="hole"/>')
# wires (under bridges/pads)
def cls(net): return NETS[net][0]
for net, paths in wires.items():
    for p in paths:
        pts = " ".join(f"{X(c)},{Y(r)}" for c, r in simplify(p))
        o.append(f'<polyline points="{pts}" class="wire-case"/>')
        o.append(f'<polyline points="{pts}" class="wr s-{cls(net)}"/>')
for n, net in junctions:
    o.append(f'<circle cx="{X(n[0])}" cy="{Y(n[1])}" r="4.5" class="f-{cls(net)}"/>')
for net, groups in BRIDGES.items():
    for g in groups:
        pts = " ".join(f"{X(h(p)[0])},{Y(h(p)[1])}" for p in g)
        o.append(f'<polyline points="{pts}" class="br s-{cls(net)}"/>')
for n, net in pad_net.items():
    if net == "esp":
        continue
    o.append(f'<circle cx="{X(n[0])}" cy="{Y(n[1])}" r="6.5" class="pad f-{cls(net)}"/>')

# components (top side, translucent)
def res_v(a, b, ref):
    (c, r1), (_, r2) = h(a), h(b); x = X(c); ym = (Y(r1) + Y(r2)) / 2
    o.append(f'<rect x="{x-6}" y="{Y(r1)+9}" width="12" height="{Y(r2)-Y(r1)-18}" rx="3" class="cb"/>')
    o.append(f'<text x="{x}" y="{ym+3.5}" text-anchor="middle" class="t-ref" transform="rotate(-90 {x} {ym})">{ref}</text>')
def res_h(a, b, ref, band, label_dy=-10):
    (c1, r), (c2, _) = h(a), h(b); y = Y(r)
    o.append(f'<rect x="{X(c1)+9}" y="{y-6}" width="{X(c2)-X(c1)-18}" height="12" rx="3" class="cb"/>')
    bxp = X(c2) - 17 if band == "right" else X(c1) + 13
    o.append(f'<rect x="{bxp}" y="{y-6}" width="4" height="12" class="band"/>')
    o.append(f'<text x="{(X(c1)+X(c2))/2}" y="{y+label_dy}" text-anchor="middle" class="t-ref">{ref}</text>')
res_h("B1", "F1", "D1", "right")
res_h("I3", "M3", "Z1", "left", label_dy=20)
gx1, gx2, gy = X(6) - 9, X(8) + 9, Y(0)
o.append(f'<path d="M{gx1},{gy+8} L{gx1},{gy-2} Q{(gx1+gx2)/2},{gy-16} {gx2},{gy-2} L{gx2},{gy+8} Z" class="cb-dark"/>')
o.append(f'<text x="{X(7)}" y="{gy+24}" text-anchor="middle" class="t-ref">U1</text>')
o.append(f'<circle cx="{X(7)}" cy="{Y(1)}" r="8" class="cb"/>')
o.append(f'<line x1="{X(7)}" y1="{Y(1)}" x2="{X(8)}" y2="{Y(1)}" class="lead"/>')
o.append(f'<text x="{X(7)-14}" y="{Y(1)+4}" text-anchor="end" class="t-ref">R1</text>')
r1 = 5 / 2.54 * P
o.append(f'<circle cx="{X(3)}" cy="{Y(3)}" r="{r1:.1f}" class="cb"/>')
o.append(f'<text x="{X(3)}" y="{Y(3)-16}" text-anchor="middle" class="t-ref">C1</text>')
o.append(f'<text x="{X(2)}" y="{Y(3)+20}" text-anchor="middle" class="t-ref">+</text>')
o.append(f'<circle cx="{X(11)}" cy="{Y(0)+P/2}" r="13" class="cb"/>')
o.append(f'<circle cx="{X(14)}" cy="{Y(1)+P/2}" r="13" class="cb"/>')
o.append(f'<text x="{X(11)-16}" y="{Y(1)+4}" text-anchor="end" class="t-ref">C2</text>')
o.append(f'<text x="{X(14)+16}" y="{Y(1)+P/2+4}" class="t-ref">C3</text>')
o.append(f'<rect x="{X(12)-10}" y="{Y(0)-10}" width="{X(14)-X(12)+20}" height="14" rx="2" class="cb-dark"/>')
o.append(f'<text x="{X(13)}" y="{Y(0)+1}" text-anchor="middle" class="t-ic2" style="font-size:9.5px">U2</text>')
lx1, lx2, ly1, ly2 = X(12) + 8, X(15) - 8, Y(6) - 10, Y(9) + 10
o.append(f'<rect x="{lx1}" y="{ly1}" width="{lx2-lx1}" height="{ly2-ly1}" rx="2" class="cb-dark"/>')
o.append(f'<path d="M{(lx1+lx2)/2-6},{ly1} A6,6 0 0 0 {(lx1+lx2)/2+6},{ly1}" class="notch"/>')
o.append(f'<text x="{(lx1+lx2)/2}" y="{(ly1+ly2)/2+4}" text-anchor="middle" class="t-ic2">U3</text>')
o.append(f'<rect x="{X(16)-6}" y="{Y(6)+8}" width="12" height="{Y(8)-Y(6)-16}" rx="3" class="cb"/>')
o.append(f'<text x="{X(16)+12}" y="{Y(7)+4}" class="t-ref">C5</text>')
for a, b, ref in (("M12", "M16", "Ra"), ("M17", "M21", "Rb"), ("N16", "N20", "Rc"), ("O16", "O20", "Rd"),
                  ("P12", "P16", "Rpu"), ("Q17", "Q21", "R_TX"), ("P23", "P27", "Rt"), ("O23", "O27", "Rpd")):
    res_v(a, b, ref)
o.append(f'<circle cx="{(X(13)+X(14))/2}" cy="{Y(20)}" r="14" class="cb"/>')
o.append(f'<text x="{(X(13)+X(14))/2}" y="{Y(21)+14}" text-anchor="middle" class="t-ref">C4</text>')
tx, ty1, ty2 = X(16), Y(21) - 9, Y(23) + 9
o.append(f'<path d="M{tx-8},{ty1} L{tx-8},{ty2} L{tx+2},{ty2} Q{tx+16},{(ty1+ty2)/2} {tx+2},{ty1} Z" class="cb-dark"/>')
o.append(f'<text x="{tx+14}" y="{Y(22)+4}" class="t-ref">T1</text>')
o.append(f'<text x="{(ex1+ex2)/2}" y="{Y(14)}" text-anchor="middle" class="t-esp">ESP32-Board</text>')
o.append(f'<text x="{(ex1+ex2)/2}" y="{Y(14)+18}" text-anchor="middle" class="t-xs">mit Schaumklebeband aufgeklebt</text>')
for p, lab in (("Q6", "Q6 → ESP 3V3"), ("Q11", "Q11 → ESP GND"), ("P17", "P17 → ESP G26 (RX)"), ("Q27", "Q27 → ESP G27 (TX)")):
    c, r = h(p)
    o.append(f'<circle cx="{X(c)}" cy="{Y(r)}" r="9.5" class="esp-pt"/>')
    o.append(f'<text x="{X(16)+22}" y="{Y(r)+4}" class="t-tag">{lab}</text>')
for p, t in (("A1", "+"), ("N4", "−")):
    c, r = h(p)
    o.append(f'<text x="{X(c)}" y="{Y(r)+4}" text-anchor="middle" class="t-padsym">{t}</text>')


# legend
lx, ly = 590, 70
o.append(f'<text x="{lx}" y="{ly}" class="t-eye">NETZE</text>')
items = [("bus", "BUS+ · rote Litze an A1"), ("gnd", "GND = BUS− · schwarze Litze an N4"), ("vbuf", "18 V Puffer"),
         ("v33", "3,3 V"), ("sig", "Signale (Teiler, RX, TX, Basis)"), ("int", "intern Versorgung (D1 → U1 → R1)")]
for i, (n, t) in enumerate(items):
    yy = ly + 24 + i * 22
    o.append(f'<circle cx="{lx+7}" cy="{yy-4}" r="6.5" class="pad f-{n}"/>')
    o.append(f'<text x="{lx+22}" y="{yy}">{t}</text>')
yy = ly + 24 + len(items) * 22 + 18
o.append(f'<text x="{lx}" y="{yy}" class="t-eye">VERBINDUNGEN (UNTERSEITE)</text>')
o.append(f'<line x1="{lx}" y1="{yy+20}" x2="{lx+30}" y2="{yy+20}" class="br s-gnd"/>')
o.append(f'<text x="{lx+40}" y="{yy+24}">Lötbrücke zum Nachbarloch</text>')
o.append(f'<line x1="{lx}" y1="{yy+44}" x2="{lx+30}" y2="{yy+44}" class="wire-case"/>')
o.append(f'<line x1="{lx}" y1="{yy+44}" x2="{lx+30}" y2="{yy+44}" class="wr s-gnd"/>')
o.append(f'<text x="{lx+40}" y="{yy+48}">isolierter Draht</text>')
o.append(f'<circle cx="{lx+15}" cy="{yy+68}" r="4.5" class="f-gnd"/>')
o.append(f'<text x="{lx+40}" y="{yy+72}">Abzweig: hier verlöten</text>')
o.append(f'<circle cx="{lx+15}" cy="{yy+91}" r="8" class="esp-pt"/>')
o.append(f'<text x="{lx+40}" y="{yy+96}">Draht nach oben zum ESP32</text>')
yy += 132
o.append(f'<text x="{lx}" y="{yy}" class="t-eye">BEREICHE</text>')
for i, t in enumerate(["Reihe 1–4: Versorgung aus dem Bus", "Spalten A–K: ESP32 aufgeklebt",
                       "darunter nur Drähte, keine Bauteile", "M7–P10: Komparator LM393",
                       "M12–O21: Teiler und Schwelle", "O23–Q27: Sendestufe"]):
    o.append(f'<text x="{lx}" y="{yy+22+i*20}" class="t-s" style="fill:var(--fg)">{t}</text>')
ncross = sum(1 for n in owner for net, ps in wires.items() if net != owner[n] for p in ps if n in p)
o.append('</svg>')
svg = "\n".join(o)

path = sys.argv[1]
html = open(path, encoding="utf-8").read()
marker = 'aria-label="Lochrasterplan 17 mal 27'
start = html.rindex("<svg", 0, html.index(marker))
end = html.index("</svg>", start) + len("</svg>")
html = html[:start] + svg + html[end:]
open(path, "w", encoding="utf-8").write(html)

print("crossings:", ncross)
for net, ps in wires.items():
    for p in ps:
        print(net, " -> ".join(name(n) for n in simplify(p)))
print("junctions:", [(name(n), net) for n, net in junctions])
