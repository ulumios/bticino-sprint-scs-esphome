"""Erzeugt alle Fertigungs- und Nachweisdateien aus sprint-scs.kicad_sch / .kicad_pcb.

Aufruf mit KiCad-Python: python.exe tools/export.py     (bricht bei jeder ERC-/DRC-/Paritaetsmeldung ab)
"""
import csv, hashlib, json, os, re, shutil, subprocess, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); PRJ = os.path.dirname(HERE); TOP = os.path.dirname(PRJ); sys.path.insert(0, HERE)
from design import *
from jlc_rot import rot_fix
CLI = os.path.join(os.path.dirname(sys.executable), "kicad-cli.exe")
SCH, PCB = (os.path.join(PRJ, NAME + e) for e in (".kicad_sch", ".kicad_pcb"))
D2, D3, D4, D5, D6 = (os.path.join(TOP, d) for d in ("02_Manufacturing", "03_Assembly", "04_Documentation", "05_Validation", "06_Order_Ready"))
def run(*a):
    r = subprocess.run([CLI, *a], capture_output=True, text=True, encoding="utf8", errors="replace")
    if r.returncode: sys.exit("kicad-cli " + " ".join(a) + "\n" + r.stdout + r.stderr)
for d in (D2, D3, D4, D5, D6): os.makedirs(d, exist_ok=True)
# 1) Pruefungen, alle Schweregrade
for kind, args, src in (("ERC", ["sch", "erc", "--severity-all"], SCH), ("DRC", ["pcb", "drc", "--severity-all", "--schematic-parity"], PCB)):
    run(*args, "--format", "report", "-o", os.path.join(D5, kind + ".rpt"), src)
    run(*args, "--format", "json", "-o", os.path.join(D5, kind + ".json"), src)
    j = json.load(open(os.path.join(D5, kind + ".json"), encoding="utf8"))
    n = sum(len(s["violations"]) for s in j["sheets"]) if kind == "ERC" else len(j["violations"]) + len(j["unconnected_items"]) + len(j["schematic_parity"])
    print(kind, "Meldungen:", n, "| abgeschaltete Pruefungen:", j["ignored_checks"])
    if n or j["ignored_checks"]: sys.exit("Export abgebrochen")
# 2) Gerber + Bohrdaten
g = os.path.join(D2, "gerber"); shutil.rmtree(g, ignore_errors=True); os.makedirs(g)
run("pcb", "export", "gerbers", "--layers", "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts", "--subtract-soldermask", "--use-drill-file-origin", "-o", g + os.sep, PCB)
run("pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm", "--excellon-zeros-format", "decimal", "--excellon-separate-th",
    "--drill-origin", "plot", "-o", g + os.sep, PCB)
npth = os.path.join(g, NAME + "-NPTH.drl")
if not re.search(r"^T\d", open(npth).read(), re.M): os.remove(npth)          # keine NPTH-Bohrungen: leere Datei nicht mitliefern
with zipfile.ZipFile(os.path.join(D2, "Gerber.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(g)): z.write(os.path.join(g, f), f)
# 3) CPL
raw = os.path.join(D3, "pos.csv"); run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "--use-drill-file-origin", "--exclude-dnp", "-o", raw, PCB)
rows = list(csv.DictReader(open(raw, encoding="utf8"))); os.remove(raw)
fit = {r for r, p in PARTS.items() if p[7]}
if {r["Ref"] for r in rows} != fit: sys.exit(f"CPL/Bestueckung uneinheitlich: {({r['Ref'] for r in rows}) ^ fit}")
key = lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0))
with open(os.path.join(D3, "CPL.csv"), "w", newline="", encoding="utf8") as f:
    w = csv.writer(f); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for r in sorted(rows, key=lambda r: key(r["Ref"])):
        x, y = float(r["PosX"]), float(r["PosY"])
        if r["Package"].startswith("PinSocket_1x15"): y -= 7 * 2.54                # KiCad-Ursprung = Pin 1, JLC = Mitte
        w.writerow([r["Ref"], f"{x:.3f}mm", f"{y:.3f}mm", {"top": "Top", "bottom": "Bottom"}[r["Side"]], f"{(float(r['Rot']) + rot_fix(r['Package'])) % 360:.0f}"])
    import pcbnew                                                                # ESP-Buchsen: Mitte der belegten Pins, Pin 1 oben
    bd = pcbnew.LoadBoard(PCB); o0 = bd.GetDesignSettings().GetAuxOrigin(); mm = pcbnew.ToMM
    for s, (j, a, cnt, *_) in SOCKETS.items():
        q = [p.GetPosition() for p in bd.FindFootprintByReference(j).Pads() if a <= int(p.GetNumber()) < a + cnt]; assert len(q) == cnt
        w.writerow([s, f"{mm(sum(p.x for p in q) / cnt - o0.x):.3f}mm", f"{mm(o0.y - sum(p.y for p in q) / cnt):.3f}mm", "Top", "270"])
PARTS.update(SOCKET_PARTS); fit |= set(SOCKETS)
# 4) BOM: Bestelldatei (nur bestueckte Teile) und vollstaendige Liste
def bom(path, refs):
    grp = {}
    for r in refs: grp.setdefault(PARTS[r][1:7] + (PARTS[r][7],), []).append(r)
    with open(path, "w", newline="", encoding="utf8") as f:
        w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "MPN", "Manufacturer", "Quantity", "DNP"])
        for k, rs in sorted(grp.items(), key=lambda kv: key(sorted(kv[1], key=key)[0])): w.writerow([k[0], ",".join(sorted(rs, key=key)), k[1], k[2], k[3], k[4], len(rs), "No" if k[6] else "DNP"])
    return len(grp)
# gleiche Bauteile mit verschiedener Beschreibung zusammenfassen
for r, p in list(PARTS.items()): PARTS[r] = p[:6] + ("",) + p[7:]
n = bom(os.path.join(D3, "BOM.csv"), fit); bom(os.path.join(D3, "BOM_vollstaendig_mit_DNP.csv"), fit | {"R11"})
print("BOM-Zeilen:", n, "| Bauteile:", len(fit))
for f in ("BOM.csv", "CPL.csv"): shutil.copyfile(os.path.join(D3, f), os.path.join(D6, f))
shutil.copyfile(os.path.join(D2, "Gerber.zip"), os.path.join(D6, "Gerber.zip"))
# 5) Dokumente und Ansichten
run("sch", "export", "pdf", "-o", os.path.join(D4, "Schaltplan.pdf"), SCH)
for s, l in (("innen1_GND", "In1"), ("innen2_3V3", "In2")):
    run("pcb", "export", "pdf", "--mode-single", "--scale", "0", "--layers", f"{l}.Cu,Edge.Cuts", "-o", os.path.join(D4, f"Layout_{s}.pdf"), PCB)
for s, l in (("oben", "F"), ("unten", "B")):
    run("pcb", "export", "pdf", "--mode-single", "--scale", "0", "--layers", f"{l}.Cu,{l}.Mask,{l}.Silkscreen,Edge.Cuts", "-o", os.path.join(D4, f"Layout_{s}.pdf"), PCB)
BW = ["pcb", "export", "pdf", "--mode-single", "--black-and-white", "--scale", "0", "--exclude-value"]
run(*BW, "--layers", "F.Silkscreen,F.Mask,Edge.Cuts", "-o", os.path.join(D3, "Bestueckungsplan_oben.pdf"), PCB)
run(*BW, "--layers", "F.Fab,Edge.Cuts", "--sketch-pads-on-fab-layers", "--crossout-DNP-footprints-on-fab-layers", "-o", os.path.join(D3, "Bestueckungsplan_Pinnummern.pdf"), PCB)
# Ansichten und STEP aus einer Kopie mit den echten Buchsenstuecken (nur 3D-Modelle getauscht)
for j in ("JL", "JR"):
    md = bd.FindFootprintByReference(j).Models(); md.clear()
    for jj, a, cnt, *_ in SOCKETS.values():
        if jj != j: continue
        m = pcbnew.FP_3DMODEL(); m.m_Filename = f"${{KICAD10_3DMODEL_DIR}}/Connector_PinSocket_2.54mm.3dshapes/PinSocket_1x{cnt:02d}_P2.54mm_Vertical.step"
        m.m_Offset = pcbnew.VECTOR3D(0, -(a - 1) * 2.54, 0); m.m_Scale = pcbnew.VECTOR3D(1, 1, 5.0 / 8.5); md.append(m)
tmp = tempfile.mkdtemp(); PCB = os.path.join(tmp, NAME + ".kicad_pcb"); bd.Save(PCB)
run("pcb", "export", "step", "--force", "--subst-models", "-o", os.path.join(D4, NAME + ".step"), PCB)
# Nur fuer die Bilder: aehnliche Klemme (Phoenix PT 3,5 mm), fuer KF350-3.5-2P liefert KiCad kein Modell
m = pcbnew.FP_3DMODEL(); m.m_Filename = "${KICAD10_3DMODEL_DIR}/TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_PT-1,5-2-3.5-H_1x02_P3.50mm_Horizontal.step"
m.m_Offset = pcbnew.VECTOR3D(-1.75, 0, 0); bd.FindFootprintByReference("J1").Models().append(m); bd.Save(PCB)
for s, side in (("vorn", "top"), ("hinten", "bottom")):
    run("pcb", "render", "--side", side, "--quality", "high", "--background", "opaque", "-w", "1800", "-h", "2200", "--zoom", "0.95", "-o", os.path.join(D4, f"3D_{s}.png"), PCB)
run("pcb", "render", "--side", "top", "--quality", "high", "--background", "opaque", "--perspective", "--rotate", "-45,0,30", "-w", "2200", "-h", "1800", "--zoom", "0.72", "-o", os.path.join(D4, "3D_schraeg.png"), PCB)
shutil.rmtree(tmp, ignore_errors=True); print("Export fertig")
