# Platine, Bestückung und Fertigung

[Projekt](../README.de.md) · [English](pcb.md) · [Fehlersuche](debugging.de.md)

## Vor der Bestellung lesen

Dies ist ein **Referenzstand** mit ungelöstem Problem durch Vias in SMD-Lötpads. Die Veröffentlichung ist keine Hardwarefreigabe für eine neue Fertigung. Die nächste Fassung braucht die Änderungen aus [offenem Punkt #11](debugging.de.md).

In den Quellen stehen mehrere Revisionsnamen: Der Siebdruck der Platine lautet **„Sprint SCS v1“**, die Baunotizen nennen den bestellten Entwurf **v4**, und die nächste Fassung heißt in der Aufgabenliste **v2**. Das sind keine drei unabhängig geprüften öffentlichen Veröffentlichungen.

Einige ältere Notizen sagen, der Umbau auf TPS54202 sei noch nicht erzeugt. Die gelieferten Dateien widersprechen dem: Sowohl `sprint-scs.kicad_pcb` als auch `jlcpcb/sprint-scs-bom.csv` enthalten bereits TPS54202, die 15-µH-Spule und den 22-kΩ-Rückkopplungswiderstand; die Stückliste nennt auch C124373-Stiftleisten. Das belegt den Dateiinhalt, **nicht** eine neue DRC, korrektes Routing, passende Gerberdaten, geprüfte Teileausrichtung oder einen erfolgreichen Hardwaretest. Diese Prüfungen wurden hier nicht erneut ausgeführt.

## Was ist enthalten?

| Datei / Verzeichnis | Zweck |
|---|---|
| [sprint-scs.kicad_pro](../pcb/sprint-scs.kicad_pro), [sprint-scs.kicad_pcb](../pcb/sprint-scs.kicad_pcb) | KiCad-Projekt und geroutete Platine; ein Schaltplan wurde nicht mitgeliefert |
| [gen_pcb.py](../pcb/gen_pcb.py) | Platziert und routet die Platine, füllt Masseflächen |
| [export_jlc.py](../pcb/export_jlc.py) | Revisionsprüfung, Flächenfüllung, DRC, Gerber, Bohrdaten, Stückliste und CPL |
| [check_rotation.py](../pcb/check_rotation.py) | Vergleicht heruntergeladene EasyEDA-Padgeometrie mit KiCad-Footprints |
| [simulate.py](../pcb/simulate.py) | Verhaltensrechnungen für Empfang, Versorgung und Senden |
| [jlcpcb/](../pcb/jlcpcb/) | Entpackte Gerber-/Bohr-/Jobdaten, Stückliste und Platzierungsliste |
| [render/](../pcb/render/) | Vorhandene SVGs für Ober-/Unterseite und drei PNG-Ansichten |
| [lib/Sprint.pretty/](../pcb/lib/Sprint.pretty/) | Lokaler Footprint der KF350-Schraubklemme |
| [ausrichtung.md](../pcb/ausrichtung.md) | Historische Ausrichtungsprüfung vor Abnahme der Ersatzteile |

Der Exporter kann lokal ein Gerber-ZIP erstellen. Die Referenz liegt entpackt bei und bleibt so lesbar. Keine neue Stückliste mit alten Gerbern oder Platzierungen vermischen. Alle Fertigungsdateien müssen aus demselben geprüften Platinenstand stammen.

## Maße und Anschlüsse

- Trägerplatine: **41 × 52 mm**, zwei Kupferlagen. Sperrfläche unter der ESP-Antenne.
- Gemessenes Fach der Testanlage: **45 × 70 × 15 mm**. Eigenes Gehäuse nachmessen.
- ESP32: klassisches Joy-IT NodeMCU ESP32 USB-C, 2 × 15 Pins, Raster 2,54 mm, **Reihenabstand 25,4 mm**. Passform und Pinbeschriftung prüfen; andere DevKits können abweichen.
- USB-C zeigt nach oben, die Antenne nach unten. Hohe Bauteile sitzen auf dem Seitenstreifen.
- J1: zweipolige Schraubklemme, Raster 3,5 mm, Kabeleinführung zur Oberkante. Draufsicht mit USB oben: **links BUS+ = Pad 2**, **rechts BUS− = Pad 1**. Vor Anschluss mit Siebdruck und Netzen abgleichen.
- ESP über **3V3** und GND versorgen; **VIN bleibt frei**. Niemals Busspannung an einen ESP-Pin legen.

Beim vorgesehenen ESP32, Bauteilseite mit USB-C oben:

| Linke Reihe, oben nach unten | Rechte Reihe, oben nach unten |
|---|---|
| 3V3 | VIN |
| GND | GND |
| D15 | D13 |
| D2 | D12 |
| D4 | D14 |
| RX2 | **D27 (TX)** |
| TX2 | **D26 (RX)** |
| D5 | D25 |
| D18 | D33 |
| D19 | D32 |
| D21 | D35 |
| RX0 | D34 (ADC Phase 1) |
| TX0 | VN |
| D22 | VP |
| D23 | EN |

Maßgeblich sind die aufgedruckten GPIO-Namen. Die ADC-Lochrasterzeichnung kann eine andere Blickrichtung verwenden.

## Bestückung prüfen

Männliche 1×15-Stiftleisten auf der Trägerplatine verwenden und die offenen Lötaugen des ESP32 darüber verlöten. Buchsenleisten überschreiten die dokumentierte Bauhöhe. Klemme und Leisten werden durch die Platine gesteckt; dokumentiert ist **Standard PCBA**. R11 ist ein optionaler, unbestückter paralleler Sendewiderstand und darf nicht beliebig ergänzt werden. JP1 gehört zur ESP-Versorgungsbrücke; vorgesehenen geschlossenen Zustand und 3V3-Durchgang vor dem Einschalten prüfen.

Alle gepolten Teile, das Rückkopplungs-/Einschaltnetzwerk um U2 und das Lot an Pad-Vias unter der Lupe kontrollieren. Vor Aufsetzen des ESP auf Kurzschlüsse und richtige Versorgungsspannung prüfen. Niemals geerdete USB-Geräte bei angeschlossenem Bus verbinden. Mit gesperrtem Senden anfangen und den Bus vor ersten Sendeversuchen beobachten.

## Aktuelle Schaltung und früheres Lochraster

| Funktion | Aktueller Generator / Werte der gelieferten Platine |
|---|---|
| Eingangsschutz / Strom | M7, LM317, R1 30 Ω ≈ 41,7 mA |
| Puffer / Begrenzung | 2 × 470 µF / 35 V, Z-Diode 18 V / 1 W |
| Abwärtsregler | TPS54202DDCR, 15 µH; Rückkopplung 100 kΩ / 22 kΩ ≈ 3,305 V |
| Einschalten | 100 kΩ / 10 kΩ / 68 kΩ mit positiver Rückkopplung für Hysterese |
| RX | LM393, 10-kΩ-Pull-up; Teiler 100 kΩ / 4,7 kΩ, Schwelle 68 kΩ / 1 MΩ / 22 µF |
| TX | BC817-40, Kollektorwiderstand 270 Ω / 1 W, Basisansteuerung 330 Ω + 100 nF, Ableitung 10 kΩ, Klemme 1N4148W |
| Leistenersatz | C2932704 → C124373; Geometrie und CPL erneut prüfen |

Die HTML-Lochrasteranleitungen nutzen frühere Teile wie LM317L, 47,5 Ω zur Stromeinstellung, R-78E3.3 und BC337. Diese Anleitung gehört zu diesem Aufbau und ist keine aktuelle Platinenstückliste.

## Werkzeuge und zusammenpassende Exporte

Die Skripte erwarten **KiCad 10**, dessen Python-Modul `pcbnew`, Standard-Footprintbibliotheken und NumPy. `check_rotation.py` lädt außerdem mit `curl` öffentliche Footprints in einen lokalen Zwischenspeicher; dieser wird nicht mitgeliefert. `simulate.py` braucht NumPy und die Rohmessung unter `messung/`. Deshalb bleiben deren Format und Dateiname erhalten.

Mit dem Python-Interpreter der eigenen KiCad-Installation aus dem Hauptverzeichnis ausführen:

```text
<KiCad-Python> pcb/gen_pcb.py
<KiCad-Python> pcb/simulate.py
<KiCad-Python> pcb/check_rotation.py
<KiCad-Python> pcb/export_jlc.py
```

`gen_pcb.py` **überschreibt die Platine**. Der Exporter füllt/speichert sie, prüft erwartete Bauteilwerte und Pinnetze und führt DRC aus, bevor er `pcb/jlcpcb/` ersetzt. Er sucht derzeit `kicad-cli.exe` neben Python; die Footprintskripte leiten den Bibliothekspfad vom Interpreter ab. Diese Annahmen hängen von der Installation ab, besonders außerhalb von Windows. Der Generator wurde für diese Veröffentlichung weder portiert noch repariert.

Vor einer neuen Fertigungsrevision Via-Sperren und Überlappungsprüfung ergänzen. DRC, analoge Leiterbahnführung, alle CPL-Drehungen/-Mittelpunkte und die Fertigungsvorschau prüfen; allein das Neuerzeugen beweist keine Sicherheit. Quellplatine, Stückliste, CPL, Gerber und Bilder mit einem einheitlichen Stand versehen.

Hardware: [CERN-OHL-P-2.0](../pcb/LICENSE), mit Ausnahmen für Fremdmaterial in [THIRD_PARTY.md](../THIRD_PARTY.md). Python-Skripte: MIT. Die Weitergaberechte des aus EasyEDA abgeleiteten Klemmen-Footprints müssen vor Veröffentlichung geklärt werden.
