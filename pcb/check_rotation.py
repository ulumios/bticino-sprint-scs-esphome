"""Check JLC placement rotations against the real JLC/EasyEDA footprints of the ordered LCSC parts.

Run with KiCad's Python:  <KiCad-Python> pcb/check_rotation.py
Downloads each part's EasyEDA footprint once into pcb/easyeda_cache/ (not in git), fits the pad geometry
against the KiCad footprint used on the board and compares the needed rotation with ROT_FIX in export_jlc.py.
Exit code 1 if any part disagrees.
"""
import json, math, os, re, sys, urllib.request
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "easyeda_cache")
FPLIB = os.path.join(os.path.dirname(os.path.dirname(sys.executable)), "share", "kicad", "footprints")
URL = "https://easyeda.com/api/products/{}/components?version=6.4.19.5"

def easyeda(c):
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, c + ".json")
    if not os.path.exists(f):
        # EasyEDA's CDN rejects Python's default client; plain curl is accepted.
        import subprocess
        subprocess.run(["curl", "-s", "-m", "20", "-o", f, URL.format(c)], check=True)
    d = json.load(open(f, encoding="utf-8"))["result"]
    pk = d["packageDetail"]["dataStr"]
    hx, hy = float(pk["head"]["x"]), float(pk["head"]["y"])
    pads = {}
    for s in pk["shape"]:
        p = s.split("~")
        if p[0] == "PAD":
            pads.setdefault(p[8], []).append(((float(p[2]) - hx) * 0.254, (float(p[3]) - hy) * 0.254))
    return d["packageDetail"]["title"], {k: avg(v) for k, v in pads.items()}

def avg(v): return (sum(p[0] for p in v) / len(v), sum(p[1] for p in v) / len(v))

def kicad(lib, name):
    path = os.path.join(HERE, lib[2:] + ".pretty") if lib.startswith("./") else os.path.join(FPLIB, lib + ".pretty")
    m = pcbnew.FootprintLoad(path, name)
    pads = {}
    for p in m.Pads():
        if p.GetNumber():
            q = p.GetPosition(); pads.setdefault(p.GetNumber(), []).append((pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)))
    return {k: avg(v) for k, v in pads.items()}

def rot(pt, deg):
    a = math.radians(deg); x, y = pt
    return (x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a))

def fit(ep, kp):
    common = sorted(set(ep) & set(kp))
    best = None
    for phi in (0, 90, 180, 270):
        er = {k: rot(ep[k], phi) for k in common}
        ox = sum(kp[k][0] - er[k][0] for k in common) / len(common)
        oy = sum(kp[k][1] - er[k][1] for k in common) / len(common)
        err = max(math.hypot(kp[k][0] - er[k][0] - ox, kp[k][1] - er[k][1] - oy) for k in common)
        if best is None or err < best[1]:
            best = (phi, err)
    return best

# parts on the board: footprint -> LCSC, from gen_pcb.py PARTS and export_jlc.py LCSC
gen = open(os.path.join(HERE, "gen_pcb.py"), encoding="utf-8").read()
exp = open(os.path.join(HERE, "export_jlc.py"), encoding="utf-8").read()
lcsc = dict(re.findall(r'"(\w+)": \("[^"]*", "(C\d+)"\)', exp))
parts = re.findall(r'\("(\w+)", "([^"]+)", "([^"]+)", [^,]+, [^,]+, -?\d+, "[^"]*", \{[^}]*\}, (True|False)\)', gen)
ns = {}
exec(re.search(r"ROT_FIX = \[.*?\]\n", exp, re.S).group(0), ns)
ROT_FIX = ns["ROT_FIX"]
def rot_fix(pkg):
    for pre, d in ROT_FIX:
        if pkg.startswith(pre): return d % 360
    return 0

seen, bad = {}, 0
for ref, lib, fp, dnp in parts:
    if ref not in lcsc or dnp == "True": continue
    key = (lcsc[ref], lib, fp)
    seen.setdefault(key, []).append(ref)
for (c, lib, fp), refs in sorted(seen.items(), key=lambda kv: kv[1][0]):
    title, ep = easyeda(c)
    phi, err = fit(ep, kicad(lib, fp))
    want, have = phi % 360, rot_fix(fp)
    ok = want == have or (err > 1.0 and len(ep) <= 2)
    # two-pad parts without polarity are symmetric: 0 and 180 are both fine
    if not ok and len(ep) == 2 and (want - have) % 180 == 0 and not fp.startswith(("D_", "CP_")):
        ok = True
    bad += not ok
    print(f"{'OK  ' if ok else 'FEHL'} {','.join(refs):12s} {c:9s} {fp:38s} JLC '{title}': noetig {want:3d}, CPL {have:3d}, Passfehler {err:.2f} mm")
sys.exit(1 if bad else 0)
