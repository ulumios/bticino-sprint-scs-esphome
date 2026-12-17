"""Fragt Bestand, Preis und Bibliothekstyp aller Teile live bei JLCPCB ab und schreibt 03_Assembly/Bauteilverfuegbarkeit.md/.csv.

Aufruf: python tools/availability.py [Anzahl Platinen]     (nur lesend, keine Bestellung, keine Anmeldung)
"""
import csv, datetime, json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "03_Assembly"); sys.path.insert(0, HERE)
from design import PARTS, SOCKET_PARTS
PARTS = {**PARTS, **SOCKET_PARTS}
URL = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"; N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
ALT = {"C3350": "C2836436", "C146740": "C22387585", "C25477": "C3000712", "C3014305": "C84244", "C191884": "C2070672", "C167837": "C36407", "C52801": "C20069155",
       "C2977523": "C22446878", "C19077520": "C523841", "C474892": "", "C20917": "C347475", "C7955": "C67470", "C50282": "C2058050", "C19726": "C47546", "C70463": "C282823", "C962342": "", "C27985232": "C56272282", "C27985231": "C56272281"}
NOTE = {"C962342": "kein pingleicher Ersatz bekannt; Codec und Firmware gehoeren zusammen", "C50282": "Ersatz TLV9004IPWR: gleiche Pinbelegung laut Bauform TSSOP-14, vor Einsatz Datenblatt pruefen", "C474892": "kein passgleicher Ersatz gefunden; ersatzweise unbestueckt lassen und Klemme RM 3,5 mm selbst loeten", "C27985232": "unbestueckt lassen, wenn das ESP-Modul direkt eingeloetet wird", "C27985231": "wie C27985232",
        "C191884": "Ersatz elektrisch gleich, andere Verpackungsgroesse"}
def get(c):
    for _ in range(3):
        r = subprocess.run(["curl", "-s", "-m", "30", "-X", "POST", URL, "-H", "Content-Type: application/json", "--data", json.dumps(dict(keyword=c, currentPage=1, pageSize=5))], capture_output=True)
        try:
            for x in json.loads(r.stdout.decode("utf8"))["data"]["componentPageInfo"]["list"] or []:
                if x["componentCode"] == c: return x
        except Exception: pass
        time.sleep(1)
def price(x, n):
    pr = [(q["startNumber"], q["productPrice"]) for q in x["componentPrices"]]; ok = [p for s, p in pr if s <= n]; return ok[-1] if ok else pr[0][1]
def typ(x): return "Basic" if x["componentLibraryType"] == "base" else ("Preferred Extended" if x.get("preferredComponentFlag") else "Extended")
grp = {}
for r, p in PARTS.items():
    if p[7]: grp.setdefault(p[3], []).append(r)
stamp = datetime.datetime.now().astimezone().strftime("%d.%m.%Y %H:%M %z"); rows = []; tot = 0; ext = 0; bad = []
for c, refs in grp.items():
    x = get(c); p = PARTS[refs[0]]
    if not x: bad.append(c); continue
    need = len(refs) * N; order = max(need + (x.get("lossNumber") or 0), x.get("leastPatchNumber") or 0); up = price(x, order); tot += up * order; ext += typ(x) == "Extended"
    tm = re.search(r"-\d+℃~\+\d+℃(@\(\w+\))?|0℃~\+\d+℃(@\(\w+\))?", x.get("describe") or ""); al = ""
    if ALT.get(c):
        a = get(ALT[c]); al = f"{ALT[c]} {a['componentBrandEn']} {a['componentModelEn']} (Bestand {a['stockCount']})" if a else ALT[c] + " nicht gefunden"
    al = "; ".join(v for v in (al, NOTE.get(c, "")) if v) or ("Normwert, viele gleichwertige Teile" if typ(x) != "Extended" else "")
    same = x["componentModelEn"].replace(" ", "").split("/")[0].upper(); mpn = p[4].replace(" ", "").upper()
    if x["stockCount"] < need * 20: bad.append(f"{c}: Bestand {x['stockCount']} < 20 x Bedarf {need}")
    if not (same in mpn or mpn in same): bad.append(f"{c}: MPN {mpn} != {same}")
    rows.append([",".join(refs), p[1], x["componentModelEn"], x["componentBrandEn"], c, x["componentSpecificationEn"], p[2], tm[0] if tm else "nicht angegeben", typ(x), x["stockCount"], need, order, f"{up:.4f}", al])
    time.sleep(.2)
hd = ["Ref", "Wert", "MPN (JLC)", "Hersteller", "LCSC", "Gehaeuse JLC", "Footprint", "Temperatur", "Typ", "Bestand", f"Bedarf {N} Pl.", "berechnet inkl. Verschnitt", "Stueckpreis $", "Alternative / Hinweis"]
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "Bauteilverfuegbarkeit.csv"), "w", newline="", encoding="utf8") as f: csv.writer(f).writerows([hd] + rows)
with open(os.path.join(OUT, "Bauteilverfuegbarkeit.md"), "w", encoding="utf8", newline="\n") as f:
    f.write(f"# Bauteilverfuegbarkeit Rev 4.0\n\nLive abgefragt bei der JLCPCB-Teilesuche am **{stamp}** (`tools/availability.py {N}`). Bestand und Preis aendern sich laufend; vor der Bestellung erneut ausfuehren oder im JLC-Warenkorb ansehen.\n\n"
            f"- Teilearten: {len(rows)}, davon {ext} gebuehrenpflichtige Extended-Teile\n- Bauteilkosten fuer {N} Platinen nach Staffelpreis: **{tot:.2f} $** (einschliesslich Verschnitt und Mindestmenge laut JLC-Datensatz)\n"
            "- Lebenszyklus: Die JLC-Abfrage liefert keinen Abkuendigungsstatus. Er ist **nicht verifiziert**; als Anzeichen dient nur der aktuelle Bestand.\n- Temperaturangaben laut JLC-Datensatz (Tj = Sperrschicht, Ta = Umgebung).\n\n")
    f.write("| " + " | ".join(hd) + " |\n" + "|---" * len(hd) + "|\n" + "".join("| " + " | ".join(str(v).replace("|", "/") for v in r) + " |\n" for r in rows))
    if bad: f.write("\n**Auffaellig:** " + "; ".join(bad) + "\n")
print(stamp, "| Teile", len(rows), "| Extended mit Gebuehr", ext, "| Bauteilkosten", f"{tot:.2f} $ fuer {N}", "| auffaellig:", bad or "nichts"); sys.exit(1 if bad else 0)
