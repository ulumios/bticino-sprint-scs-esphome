"""Polaritaets- und Drehungspruefung gegen die JLC/EasyEDA-Daten der bestellten LCSC-Nummern.

Aufruf mit KiCad-Python: python.exe tools/check_rotation.py [--md Datei]
Je Teil: 1) EasyEDA-Footprint auf den KiCad-Footprint einpassen (Padnummern) -> noetige CPL-Korrektur,
2) Pinnamen des EasyEDA-Symbols gegen die Pinnamen des Schaltplansymbols (Anode/Kathode, Plus, G/D/S ...),
3) tatsaechliche Lage von Pad 1 auf der fertigen Platine. Ende mit Code 1 bei jeder Abweichung.
"""
import json, math, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); PRJ = os.path.dirname(HERE); sys.path.insert(0, HERE)
import pcbnew
from design import *
from jlc_rot import rot_fix
CACHE = os.path.join(HERE, "easyeda_cache")
def load(c):
    os.makedirs(CACHE, exist_ok=True); f = os.path.join(CACHE, c + ".json")
    if not os.path.exists(f):
        subprocess.run(["curl", "-s", "-m", "30", "-o", f, f"https://easyeda.com/api/products/{c}/components?version=6.4.19.5"], check=True)
    return json.load(open(f, encoding="utf8"))["result"]
def avg(v): return tuple(sum(p[i] for p in v) / len(v) for i in (0, 1))
def ee(c):
    d = load(c); pk = d["packageDetail"]["dataStr"]; hx, hy = float(pk["head"]["x"]), float(pk["head"]["y"]); pads = {}
    for s in pk["shape"]:
        p = s.split("~")
        if p[0] == "PAD": pads.setdefault(p[8], []).append(((float(p[2]) - hx) * .254, (float(p[3]) - hy) * .254))
    pins = {}; sy = d["dataStr"]; shapes = list(sy.get("shape", []))
    for sp in d.get("subparts") or []: shapes += sp["dataStr"]["shape"]
    for s in shapes:
        if s.startswith("P~"):
            seg = s.split("^^")
            try: pins[seg[4].split("~")[4]] = seg[3].split("~")[4]
            except IndexError: pass
    return d["packageDetail"]["title"], {k: avg(v) for k, v in pads.items()}, pins, d.get("title", "")
def rot(p, deg):
    a = math.radians(deg); return (p[0] * math.cos(a) + p[1] * math.sin(a), -p[0] * math.sin(a) + p[1] * math.cos(a))
def fit(e, k):
    common = sorted(set(e) & set(k)); best = None
    for phi in (0, 90, 180, 270):
        r = {n: rot(e[n], phi) for n in common}; o = [sum(k[n][i] - r[n][i] for n in common) / len(common) for i in (0, 1)]
        err = max(math.hypot(k[n][0] - r[n][0] - o[0], k[n][1] - r[n][1] - o[1]) for n in common)
        if best is None or err < best[1] - 1e-9: best = (phi, err, o)
    return best, len(common)
# Bedeutung der Pads laut Schaltplansymbol, und zulaessige Schreibweisen in den EasyEDA-Symbolen
WANT = {"D": {"1": "K", "2": "A"}, "D_Zener": {"1": "K", "2": "A"}, "C_Polarized": {"1": "+", "2": "-"},
        "BC817": {"1": "B", "2": "E", "3": "C"}, "AO3400A": {"1": "G", "2": "S", "3": "D"}, "2N7002": {"1": "G", "2": "S", "3": "D"},
        "LM317_SOT-223": {"1": "ADJ", "2": "OUT", "3": "IN"}, "TPS54202DDC": {"1": "GND", "2": "SW", "3": "VIN", "4": "FB", "5": "EN", "6": "BOOT"},
        "BAT54S": {"1": "A", "2": "K", "3": "A/C"},
        "MCP6004": {"1": "OUT1", "2": "IN1-", "3": "IN1+", "4": "VCC", "5": "IN2+", "6": "IN2-", "7": "OUT2", "8": "OUT3", "9": "IN3-", "10": "IN3+", "11": "GND", "12": "IN4+", "13": "IN4-", "14": "OUT4"},
        "ES8311": {"1": "CCLK", "2": "MCLK", "3": "PVDD", "4": "DVDD", "5": "DGND", "6": "SCLK", "7": "ASDOUT", "8": "LRCK", "9": "DSDIN", "10": "AGND", "11": "AVDD", "12": "OUTP",
                   "13": "OUTN", "14": "DACVREF", "15": "ADCVREF", "16": "VMID", "17": "MIC1N", "18": "MIC1P", "19": "CDATA", "20": "CE", "21": "EP"},
        "LM393": {"1": "OUT1", "2": "IN1-", "3": "IN1+", "4": "GND", "5": "IN2+", "6": "IN2-", "7": "OUT2", "8": "VCC"}}
# Sonderfaelle: JLC-Symbol ohne eindeutige Pinnamen; Beleg steht in der Ausgabe und im Bericht
SPECIAL = {("C7955", "2"): ("IN/A/2", "= IN A invertierend, onsemi-Datenblatt LM393/D"), ("C7955", "3"): ("IN/A", "= IN A +, onsemi-Datenblatt LM393/D"),
           ("C7955", "5"): ("IN/B", "= IN B +, onsemi-Datenblatt LM393/D"), ("C7955", "6"): ("IN/B/2", "= IN B invertierend, onsemi-Datenblatt LM393/D"),
           ("C52801", "1"): ("1", "JLC-Symbol ohne Namen; KiCad-Symbol BC817 und v1-Hardware"), ("C52801", "2"): ("2", "wie Pin 1"), ("C52801", "3"): ("3", "wie Pin 1")}
def norm(s): s = re.sub(r"^(SCLK|MIC1P)/DMIC_\w+$", r"\1", s); return _n(s)
def _n(s): return re.sub(r"[^A-Z0-9+\-]", "", s.upper())
ALT = {"OUT": {"OUT", "VOUT", "OUTPUT", "VO"}, "IN": {"IN", "VIN", "INPUT", "VI"}, "ADJ": {"ADJ", "ADJUST", "ADJGND", "GNDADJ"}, "VCC": {"VCC", "V+", "VDD"}, "BOOT": {"BOOT", "BST"},
       "K": {"K", "C", "1"}, "+": {"+", "1"}, "-": {"-", "2"}, "A/C": {"AC"}, **{f"OUT{i}": {f"VOUT{l}"} for i, l in ((3, "C"), (4, "D"))}, **{f"IN{i}{s}": {f"VIN{l}{s}"} for i, l in ((3, "C"), (4, "D")) for s in "+-"},
       "GND": {"VSS", "GND", "V-", "VEE", "VEEGND", "GNDVEE"},
       "OUT1": {"VOUTA", "OUT1", "1OUT", "OUTA", "OUTPUTA", "AOUT"}, "OUT2": {"VOUTB", "OUT2", "2OUT", "OUTB", "OUTPUTB", "BOUT"}, "IN1-": {"VINA-", "IN1-", "1IN-", "INA-", "-INA", "INPUTA-", "INPUTSA-", "A-"},
       "IN1+": {"VINA+", "IN1+", "1IN+", "INA+", "+INA", "INPUTA+", "INPUTSA+", "A+"}, "IN2+": {"VINB+", "IN2+", "2IN+", "INB+", "+INB", "INPUTB+", "INPUTSB+", "B+"}, "IN2-": {"VINB-", "IN2-", "2IN-", "INB-", "-INB", "INPUTB-", "INPUTSB-", "B-"}}
board = pcbnew.LoadBoard(os.path.join(PRJ, NAME + ".kicad_pcb")); fps = {f.GetReference(): f for f in board.GetFootprints()}
DIR = {(1, 0): "rechts", (-1, 0): "links", (0, 1): "unten", (0, -1): "oben"}
bad = 0; rows = []; seen = {}
for c in {v[3] for v in SOCKETS.values()}: load(c)      # Footprints der ESP-Buchsen fuer verify_output.py
for ref, p in PARTS.items():
    if p[7]: seen.setdefault((p[3], p[2], p[0]), []).append(ref)
for (c, fp, symb), refs in seen.items():
    title, e, pins, name = ee(c)
    m = pcbnew.FootprintLoad(os.path.join(PRJ, "Sprint.pretty"), fp); k = {}
    for q in m.Pads():
        if q.GetNumber(): k.setdefault(q.GetNumber(), []).append((pcbnew.ToMM(q.GetPosition().x), pcbnew.ToMM(q.GetPosition().y)))
    if fp.startswith("SOT-223"):      # Kuehlfahne: KiCad Pad 2 doppelt, JLC Pad 4 (gleiches Netz OUT)
        k["4"] = [v for v in k["2"] if v[0] > 0]; k["2"] = [v for v in k["2"] if v[0] < 0]; assert norm(pins.get("4", "")) in ALT["OUT"] | {"EP"}, pins
    k = {n: avg(v) for n, v in k.items()}
    (phi, err, off), nc = fit(e, k); have = rot_fix(fp) % 360
    pol = symb not in ("R", "C", "L", "Polyfuse", "D_TVS")
    ok = phi == have or (not pol and (phi - have) % 180 == 0)
    ok &= nc == len(k) and err < 1.0
    sem = "ohne Polaritaet" if not pol else ""
    if symb in WANT:
        res = []
        for n, w in WANT[symb].items():
            got = norm(pins.get(n, "")); good = got in ALT.get(w, {w}); res.append(f"{n}={w}/{pins.get(n, '?')}")
            if not good and SPECIAL.get((c, n), ("",))[0] == pins.get(n): good = True; res[-1] += f" ({SPECIAL[(c, n)][1]})"
            if not good: ok = False; res[-1] += " (!)"
        sem = ", ".join(res)
    for ref in refs:
        f = fps[ref]; q1 = [q for q in f.Pads() if q.GetNumber() == "1"][0].GetPosition(); bb = avg([(q.GetPosition().x, q.GetPosition().y) for q in f.Pads()])
        dx, dy = q1.x - bb[0], q1.y - bb[1]
        side = DIR[(0, 1 if dy > 0 else -1)] if abs(dy) > abs(dx) else DIR[(1 if dx > 0 else -1, 0)]
        if symb in ("BC817", "AO3400A", "2N7002", "TPS54202DDC", "LM393", "LM317_SOT-223", "BAT54S", "MCP6004", "ES8311"): side = ("oben" if dy < 0 else "unten") + "/" + ("rechts" if dx > 0 else "links")
        r = f.GetOrientationDegrees() % 360
        rows.append((ref, p_ := PARTS[ref][1], c, fp, title, f"{r:.0f}", have, f"{(r + have) % 360:.0f}", side, f.Pads()[0].GetNetname().lstrip("/") if f.Pads()[0].GetNumber() == "1" else "", sem, f"{err:.2f}", "OK" if ok else "FEHLER"))
    bad += not ok
    print(f"{'OK  ' if ok else 'FEHL'} {','.join(refs):20s} {c:9s} {fp:34s} '{title}' noetig {phi} CPL {have} Fehler {err:.2f} mm Pads {nc}/{len(k)} Versatz {off[0]:.2f}/{off[1]:.2f} | {sem}")
if "--md" in sys.argv:
    with open(sys.argv[sys.argv.index("--md") + 1], "w", encoding="utf8", newline="\n") as h:
        h.write("| Ref | Wert | LCSC | Footprint | JLC-Gehaeuse | Drehung CAD | JLC-Korrektur | CPL-Drehung | Pad 1 liegt | Netz Pad 1 | Pinbedeutung Schaltplan/JLC-Symbol | Passfehler mm | Ergebnis |\n" + "|---" * 13 + "|\n")
        for r in sorted(rows, key=lambda r: (re.sub(r"\d", "", r[0]), int(re.sub(r"\D", "", r[0]) or 0))): h.write("| " + " | ".join(map(str, r)) + " |\n")
print("Abweichungen:", bad); sys.exit(1 if bad else 0)
