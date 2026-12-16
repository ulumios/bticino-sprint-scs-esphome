# Platine, Bestückung und Fertigung

[Projekt](../README.de.md) · [English](pcb.md) · [Fehlersuche](debugging.de.md)

## Vor der Bestellung lesen

> Diese Seite beschreibt Platine **v2**. Der neuere Entwurf mit Ton, Selbstdiagnose und Schutzschaltung ist [Rev 4.0](pcb-rev4.de.md).

Die Dateien sind Platine **v2** (Siebdruck „Sprint SCS v2“), die flache Fassung mit eingelötetem ESP32. Sie behebt das Problem mit Vias in SMD-Lötpads von v1 ([offener Punkt #11](debugging.de.md)); die Grundschaltung hat sich auf v1 am Bus bewährt (Empfang, Türöffnen, Klingelerkennung, Versorgung nur aus dem Bus).

Hinweis: Die v2-Neuerungen Stromumschaltung (GPIO25) und Pufferspannungsmessung (GPIO34) sind simuliert, aber noch nicht am Bus gemessen und in der Firmware noch nicht aktiv.

**Z1 vor der Bestellung prüfen:** Z1 ist eine Z-Diode 18 V / 3 W im Gehäuse SMB (1SMB5931BT3G, LCSC C146740). Die JLC-Teileliste nennt für C146740 fälschlich 550 mW; laut Herstellerdatenblatt sind es 3 W. Das vor der Bestellung prüfen.

Revisionsnamen: Die frühere Platine (Siebdruck „Sprint SCS v1“, in den Baunotizen **v4**) ist in diesem Repository durch **v2** ersetzt. Phase 2 wurde mit v1 am Bus bestätigt; sie funktionierte trotz ihres Via-in-Pad-Fehlers.

Prüfungen für v2: KiCad-DRC (KiCad 10) mit 0 Fehlern und 0 unverbundenen Pads; `via_check.py` mit 0 Überlappungen (v1: 13); `check_rotation.py` mit allen Typen OK; `simulate.py` mit Start nach 0,34 s und ohne Abschaltungen in den Lastprofilen. Gerber/Stückliste/CPL in `pcb/jlcpcb/` und die Bilder in `pcb/render/` wurden aus v2 neu erzeugt (ein einheitlicher Stand).

## Was ist enthalten?

| Datei / Verzeichnis | Zweck |
|---|---|
| [sprint-scs.kicad_pro](../pcb/sprint-scs.kicad_pro), [sprint-scs.kicad_pcb](../pcb/sprint-scs.kicad_pcb) | KiCad-Projekt und geroutete Platine; ein Schaltplan wurde nicht mitgeliefert |
| [gen_pcb.py](../pcb/gen_pcb.py) | Platziert und routet die Platine, füllt Masseflächen; sperrt Via-Positionen an allen Pads |
| [via_check.py](../pcb/via_check.py) | Überlappungsprüfung Via/SMD-Pad; bricht `gen_pcb.py` und `export_jlc.py` bei einem Treffer ab |
| [export_jlc.py](../pcb/export_jlc.py) | Revisionsprüfung, Flächenfüllung, DRC, Gerber, Bohrdaten, Stückliste und CPL |
| [check_rotation.py](../pcb/check_rotation.py) | Vergleicht heruntergeladene EasyEDA-Padgeometrie mit KiCad-Footprints |
| [simulate.py](../pcb/simulate.py) | Verhaltensrechnungen für Empfang, Versorgung und Senden |
| [jlcpcb/](../pcb/jlcpcb/) | Entpackte Gerber-/Bohr-/Jobdaten, Stückliste und Platzierungsliste |
| [render/](../pcb/render/) | Vorhandene SVGs für Ober-/Unterseite und drei PNG-Ansichten |
| [lib/Sprint.pretty/](../pcb/lib/Sprint.pretty/) | Footprint der KF350-Schraubklemme, eigene Zeichnung nach Herstellerdatenblatt |
| [ausrichtung.md](../pcb/ausrichtung.md) | Ausrichtungsprüfung, für v2 erneut ausgeführt (alle Typen OK) |

Der Exporter kann lokal ein Gerber-ZIP erstellen; die Dateien liegen entpackt bei. Alle Fertigungsdateien aus demselben Platinenstand verwenden und keine neue Stückliste mit alten Gerbern oder Platzierungen mischen.

## Maße und Anschlüsse

- Trägerplatine: **41 × 52 mm**, zwei Kupferlagen. Sperrfläche unter der ESP-Antenne. Siebdruckhinweis neben dem ESP: „USB nur ohne Bus / oder potentialfrei“.
- Gemessenes Fach der Testanlage: **45 × 70 × 15 mm**. Eigenes Gehäuse nachmessen.
- ESP32: klassisches Joy-IT NodeMCU ESP32 USB-C, 2 × 15 Pins, Raster 2,54 mm, **Reihenabstand 25,4 mm**. Passform und Pinbeschriftung prüfen; andere DevKits können abweichen.
- USB-C zeigt nach oben, die Antenne nach unten. Hohe Bauteile sitzen auf dem Seitenstreifen.
- J1: zweipolige Schraubklemme, Raster 3,5 mm (Pads deckungsgleich mit LCSC C474892; Bohrung 1,1 mm, Pad 2,2 mm), Kabeleinführung zur Oberkante. Draufsicht mit USB oben: **links BUS+ = Pad 2**, **rechts BUS− = Pad 1**. Vor Anschluss mit Siebdruck und Netzen abgleichen.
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
| D5 | D25 (Speisestrom-Umschalter, v2) |
| D18 | D33 |
| D19 | D32 |
| D21 | D35 |
| RX0 | D34 (ADC Phase 1; Pufferspannung bei v2) |
| TX0 | VN |
| D22 | VP |
| D23 | EN |

Maßgeblich sind die aufgedruckten GPIO-Namen. Die ADC-Lochrasterzeichnung kann eine andere Blickrichtung verwenden.

## Bestückung prüfen

Beim Joy-IT-ESP32-Modul sind die Stiftleisten bereits angelötet: Dann JL/JR unbestückt lassen und das Modul direkt einlöten. Die männlichen 1×15-Stiftleisten in den Bestelldateien passen nur zu einem Modul mit offenen Lötaugen. Übliche 8,5-mm-Buchsenleisten überschreiten die dokumentierte Bauhöhe. Klemme und Leisten werden durch die Platine gesteckt; dokumentiert ist **Standard PCBA**. R11 ist ein optionaler, unbestückter paralleler Sendewiderstand und darf nicht beliebig ergänzt werden. JP1 gehört zur ESP-Versorgungsbrücke; vorgesehenen geschlossenen Zustand und 3V3-Durchgang vor dem Einschalten prüfen.

Alle gepolten Teile, das Rückkopplungs-/Einschaltnetzwerk um U2 unter der Lupe kontrollieren; neue Z1 (SMB) mit Kupferflächen und Wärmevias prüfen. Vor Aufsetzen des ESP auf Kurzschlüsse und richtige Versorgungsspannung prüfen. Niemals geerdete USB-Geräte bei angeschlossenem Bus verbinden (siehe Siebdruckhinweis). Mit gesperrtem Senden anfangen und den Bus vor ersten Sendeversuchen beobachten.

## Aktuelle Schaltung und früheres Lochraster

| Funktion | Aktueller Generator / Werte der gelieferten Platine |
|---|---|
| Eingangsschutz / Strom | M7, LM317; R1 30 Ω + R17 15 Ω in Reihe, Q2 (AO3400A) überbrückt R17; Q3 (2N7002) an GPIO25 (D25) mit R21 100 kΩ Pulldown. GPIO25 LOW / hochohmig (auch beim Booten) = voller Strom ≈ 41,6 mA; HIGH = sparsam ≈ 27,8 mA. Simuliert; in der Firmware noch nicht aktiv |
| Puffer / Begrenzung | 2 × 470 µF / 35 V, Z1 Z-Diode 18 V / 3 W (SMB, C146740) mit Kupferflächen und Wärmevias |
| Pufferspannungsmessung | R22 470 kΩ / R23 33 kΩ, C11 100 nF an GPIO34 (D34); Teilerfaktor 15,2424; ESPHome `attenuation: 6db`, `multiply: 15.2424`. In der Firmware noch nicht aktiv |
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

Der Generator sperrt Via-Positionen an allen Pads, und `pcb/via_check.py` bricht `gen_pcb.py` und `export_jlc.py` bei jeder Überlappung Via/SMD-Pad ab. Vor der Bestellung die Herstellervorschau (Drehung, Polung) prüfen und Quellplatine, Stückliste, CPL, Gerber und Bilder auf einem Stand halten.

Hardware: [CERN-OHL-P-2.0](../pcb/LICENSE), mit Ausnahmen für Fremdmaterial in [THIRD_PARTY.md](../THIRD_PARTY.md). Python-Skripte: MIT. Der KF350-Klemmen-Footprint ist eine eigene Zeichnung nach Herstellerdatenblatt.
