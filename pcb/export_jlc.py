"""Export JLCPCB manufacturing files for pcb/sprint-scs.kicad_pcb.

Run with KiCad's Python (needs kicad-cli next to it):
  <KiCad-Python> pcb/export_jlc.py
Creates pcb/jlcpcb/: gerber zip, BOM csv, CPL csv.
"""
import csv, json, os, shutil, subprocess, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "sprint-scs.kicad_pcb")
OUT = os.path.join(HERE, "jlcpcb")
CLI = os.path.join(os.path.dirname(sys.executable), "kicad-cli.exe")

# ref -> (comment, LCSC). Existing IDs: previously recorded as checked 2026-11-18.
# R5/R6/R14/C10 IDs: supplied in correction request; no new network verification.
# U2/L1/R15/R16/JL/JR replacements supplied by user (availability); not checked online here.
LCSC = {
    "D1": ("M7 1000V 1A", "C95872"),
    "U1": ("LM317DCYR", "C3014305"),
    "R1": ("30R 5% 1206", "C25373"),
    "Z1": ("1SMB5931BT3G 18V 3W SMB", "C146740"),
    "C1": ("470uF 35V 10x10.2", "C3350"),
    "C2": ("470uF 35V 10x10.2", "C3350"),
    "R10": ("270R 1W 2512", "C25477"),
    "C3": ("10uF 50V X5R 1206", "C13585"),
    "C4": ("100nF 50V 0603", "C14663"),
    "U2": ("TPS54202DDCR", "C191884"),
    "C6": ("100nF 50V 0603", "C14663"),
    "L1": ("15uH FNR4020S150MT", "C167837"),
    "C7": ("22uF 25V 0805", "C45783"),
    "C8": ("22uF 25V 0805", "C45783"),
    "U3": ("LM393DR2G", "C7955"),
    "C5": ("100nF 50V 0603", "C14663"),
    "R2": ("10k 1% 0603", "C25804"),
    "R3": ("100k 1% 0603", "C25803"),
    "R4": ("4.7k 1% 0603", "C23162"),
    "R5": ("68k 1% 0603", "C23231"),
    "R12": ("100k 1% 0603", "C25803"),
    "R13": ("10k 1% 0603", "C25804"),
    "R14": ("68k 1% 0603", "C23231"),
    "R15": ("100k 1% 0603", "C25803"),
    "R16": ("22k 1% 0603", "C31850"),
    "R6": ("1M 1% 0603", "C22935"),
    "C9": ("22uF 25V 0805", "C45783"),
    "R7": ("330R 1% 0603", "C23138"),
    "D2": ("1N4148W", "C81598"),
    "R8": ("10k 1% 0603", "C25804"),
    "C10": ("100nF 50V 0603", "C14663"),
    "Q1": ("BC817-40", "C52801"),
    "JL": ("Ckmtw B-2100S15P-A110 1x15 2.54 straight", "C124373"),
    "JR": ("Ckmtw B-2100S15P-A110 1x15 2.54 straight", "C124373"),
    "J1": ("Screw terminal 2P 3.5mm KF350-3.5-2P", "C474892"),
    # v2 (2026-12-12, JLC part search: stock/library type checked then): current switch + VBUF sense
    "R17": ("15R 1% 0603", "C22810"),
    "Q2": ("AO3400A", "C20917"),
    "R18": ("1M 1% 0603", "C22935"),
    "R19": ("470k 1% 0603", "C23178"),
    "R20": ("330k 1% 0603", "C23137"),
    "Q3": ("2N7002", "C8545"),
    "R21": ("100k 1% 0603", "C25803"),
    "R22": ("470k 1% 0603", "C23178"),
    "R23": ("33k 1% 0603", "C4216"),
    "C11": ("100nF 50V 0603", "C14663"),
}

def run(*args):
    r = subprocess.run([CLI, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit(f"kicad-cli failed: {' '.join(args)}\n{r.stdout}\n{r.stderr}")

# Refill the actual board that will be exported, then fail closed before touching
# existing manufacturing files. --refill on DRC alone need not persist the fill.
import pcbnew
board = pcbnew.LoadBoard(PCB)
# A successful DRC on an old revision is not sufficient for the changed BOM.
expected = {
    "U2": ("TPS54202", {"1": "GND", "2": "SW", "3": "VBUF", "4": "FB", "5": "EN", "6": "BST"}),
    "L1": ("15uH", {"1": "SW", "2": "3V3"}),
    "R15": ("100k", {"1": "3V3", "2": "FB"}),
    "R16": ("22k", {"1": "FB", "2": "GND"}),
    "R5": ("68k", {"1": "A", "2": "B"}),
    "R6": ("1M", {"1": "B", "2": "GND"}),
    "R14": ("68k", {"1": "3V3", "2": "EN"}),
    "R7": ("330R", {"1": "TX", "2": "TX_AC"}),
    "D2": ("1N4148W", {"1": "BASE", "2": "GND"}),
    "C10": ("100nF", {"1": "TX_AC", "2": "BASE"}),
    "C1": ("470uF 35V", {"1": "VBUF", "2": "GND"}),
    "C2": ("470uF 35V", {"1": "VBUF", "2": "GND"}),
    # v2
    "R1": ("30R", {"1": "LMOUT", "2": "MID"}),
    "R17": ("15R", {"1": "MID", "2": "VBUF"}),
    "Z1": ("18V 3W", {"1": "VBUF", "2": "GND"}),
    "Q2": ("AO3400A", {"1": "SWG", "2": "VBUF", "3": "MID"}),
    "R18": ("1M", {"1": "BUS+", "2": "SWG"}),
    "R19": ("470k", {"1": "SWG", "2": "VBUF"}),
    "R20": ("330k", {"1": "SWG", "2": "SWD"}),
    "Q3": ("2N7002", {"1": "ISET", "2": "GND", "3": "SWD"}),
    "R21": ("100k", {"1": "ISET", "2": "GND"}),
    "R22": ("470k", {"1": "VBUF", "2": "ADC"}),
    "R23": ("33k", {"1": "ADC", "2": "GND"}),
    "C11": ("100nF", {"1": "ADC", "2": "GND"}),
}
footprints = {fp.GetReference(): fp for fp in board.GetFootprints()}
for ref, (value, pin_nets) in expected.items():
    fp = footprints.get(ref)
    if fp is None or fp.GetValue() != value or {p.GetNumber(): p.GetNetname() for p in fp.Pads()} != pin_nets:
        sys.exit(f"Stale or mismatched board at {ref}; run gen_pcb.py first")
jr = {p.GetNumber(): p.GetNetname() for p in footprints["JR"].Pads()}
if jr.get("8") != "ISET" or jr.get("12") != "ADC":
    sys.exit("JR8 (GPIO25) / JR12 (GPIO34) not ISET/ADC; run gen_pcb.py first")
texts = [d.GetText() for d in board.GetDrawings() if isinstance(d, pcbnew.PCB_TEXT)]
if "Sprint SCS v2" not in texts:
    sys.exit("Silkscreen revision is not v2; export aborted")
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
sys.path.insert(0, HERE)
from via_check import via_pad_conflicts
conf = via_pad_conflicts(board)
if conf:
    sys.exit("Via ueberlappt Pad:\n" + "\n".join(conf))
board.Save(PCB)
with tempfile.TemporaryDirectory(prefix="drc-", dir=HERE) as tmp:
    report = os.path.join(tmp, "drc.json")
    run("pcb", "drc", "--refill-zones", "--severity-error", "--exit-code-violations",
        "--format", "json", "-o", report, PCB)
    with open(report, encoding="utf-8") as f:
        drc = json.load(f)
    # Missing report fields are an error too; never treat unknown output as clean.
    if "unconnected_items" not in drc or "violations" not in drc:
        sys.exit("DRC report incomplete; export aborted")
    if drc["unconnected_items"] or any(v.get("severity") == "error" for v in drc["violations"]):
        sys.exit("DRC errors or unconnected pads; export aborted")

if os.path.isdir(OUT):
    if os.path.realpath(OUT) != os.path.join(os.path.realpath(HERE), "jlcpcb"):
        sys.exit("Unexpected output directory target; export aborted")
    shutil.rmtree(OUT)
g = os.path.join(OUT, "gerber"); os.makedirs(g)
run("pcb", "export", "gerbers", "--layers", "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
    "--subtract-soldermask", "--use-drill-file-origin", "-o", g + os.sep, PCB)
run("pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm", "--excellon-zeros-format", "decimal",
    "--excellon-oval-format", "alternate", "--generate-map", "--map-format", "gerberx2", "-o", g + os.sep, PCB)
zp = os.path.join(OUT, "sprint-scs-gerber.zip")
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(g)):
        z.write(os.path.join(g, f), f)

pos = os.path.join(OUT, "pos-raw.csv")
run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "front", "--exclude-dnp", "-o", pos, PCB)
rows = list(csv.DictReader(open(pos, encoding="utf-8")))

# Verified with check_rotation.py against the JLC/EasyEDA footprints (2026-11-18, v2 parts 2026-12-12).
# (pad geometry fit, pcb/check_rotation.py): SOT-223 +180, TSOT-23-6 +270, SOT-23 +180, SOIC-8 +270,
# CP_Elec_10x10 0 (plus = pad 1 on both), D_SMA 0 (cathode = pad 1 on both), 1x15 header +270, KF350 0.
ROT_FIX = [("SOT-223", 180), ("TSOT-23", 270), ("SOT-23", 180), ("SOIC-", 270), ("CP_Elec_10x10", 0),
           ("PinHeader_1x15", 270)]
def rot_fix(pkg):
    for pre, d in ROT_FIX:
        if pkg.startswith(pre):
            return d
    return 0
# KiCad pin headers have their origin on pin 1; JLC expects the part centre (7 x 2.54 mm further down).
CENTRE_DY = {"PinHeader_1x15_P2.54mm_Vertical": 7 * 2.54}

with open(os.path.join(OUT, "sprint-scs-cpl.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for r in rows:
        if r["Ref"] not in LCSC: continue
        x, y = float(r["PosX"]), float(r["PosY"])
        y -= CENTRE_DY.get(r["Package"], 0.0)          # pos file y is negative downwards
        rot = (float(r["Rot"]) + rot_fix(r["Package"])) % 360
        w.writerow([r["Ref"], f"{x:.3f}mm", f"{y:.3f}mm", "Top", f"{rot:.1f}"])
os.remove(pos)

groups = {}
for r in rows:
    ref = r["Ref"]
    if ref not in LCSC: continue
    comment, lc = LCSC[ref]
    key = (comment, r["Package"], lc)
    groups.setdefault(key, []).append(ref)
with open(os.path.join(OUT, "sprint-scs-bom.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for (comment, pkg, lc), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
        w.writerow([comment, ",".join(sorted(refs)), pkg, lc])
missing = [r["Ref"] for r in rows if r["Ref"] not in LCSC]
print("ok:", zp, "| BOM lines:", len(groups), "| not in BOM:", missing)
