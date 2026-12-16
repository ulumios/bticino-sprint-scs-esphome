# Bestelleinstellungen Sprint SCS Rev 4.0 (JLCPCB)

> **Die Steckplätze JL/JR bleiben bei JLC frei.** Das ESP-Modul kommt danach von Hand auf die Platine, siehe „ESP-Modul montieren“. Die Höhen dort sind gerechnet; das Modul und das eigene Fach bitte nachmessen (Testanlage: 15 mm).

Hochladen: **Gerber.zip** (Leiterplatte), danach **BOM.csv** und **CPL.csv** (Bestückung). Alle drei stammen aus demselben CAD-Stand.

## Leiterplatte
| Feld | Einstellung |
|---|---|
| Base Material | FR-4 |
| Layers | **4** |
| Layer Sequence | L1 `F_Cu.gtl`, L2 `In1_Cu.g1` (GND), L3 `In2_Cu.g2` (+3V3), L4 `B_Cu.gbl` |
| Dimensions | 41 × 52 mm |
| PCB Qty | 5 |
| Product Type / Design / Format | Industrial/Consumer, 1 Design, Single PCB |
| PCB Thickness | 1,6 mm, Standard-Lagenaufbau (keine Impedanzvorgabe) |
| PCB Color / Silkscreen | Green / White |
| Surface Finish | LeadFree HASL |
| Outer / Inner Copper Weight | 1 oz / 0,5 oz |
| Via Covering | Tented |
| Min via hole size/diameter | 0,3 mm / 0,5 mm |
| Kleinste Bahn / kleinster Abstand | 0,15 mm / 0,15 mm |
| Board Outline Tolerance | Regular |
| Mark on PCB | Order Number (Specify Position): Text `JLCJLCJLCJLC` auf der Unterseite |
| Castellated Holes, Edge Connector, Impedance, Via in Pad | nein (die eine Via in der Wärmefläche von U4 braucht keine Füllung) |
| Confirm Production file | empfohlen |

## Bestückung
| Feld | Einstellung |
|---|---|
| PCBA Type | **Economic** |
| Assembly Side | Top Side |
| PCBA Qty | 2 oder 5 |
| Tooling holes / Edge Rails | Added by JLCPCB / keine Nutzenränder nötig |
| Confirm Parts Placement | **Yes** |
| Board Cleaning, Conformal Coating, Function Test | nein |

- 86 Teile, 45 BOM-Zeilen, alle auf der Oberseite.
- Kleinste Teile: 0402 und der Codec U4 mit 0,4 mm Pinabstand. Beides liegt **genau an der Grenze** des Economic-Verfahrens. Lehnt JLC das ab, bleibt das Standard-Verfahren; dort gilt mindestens 70 × 70 mm, es braucht also einen Nutzen oder Ränder.
- Bedrahtet (Handlötung durch JLC): nur **J1**. **JL und JR stehen absichtlich nicht in BOM und CPL.**
- **R11** (Unterseite, Abgleichplatz) und **JP_TX** (Unterseite, Freigabe Sprechen) bleiben offen. JP1 ist eine geschlossene Lötbrücke, TP1–6 und FID1–3 sind nur Kupfer.

## Vor dem Bezahlen in der JLC-Vorschau ansehen
1. Alle 45 Zeilen sind zugeordnet, keine „shortfall“-Meldung.
2. Kathodenring: D1 rechts, D2 rechts, D4 links, D5 links, Z1 links.
3. C1 und C2: Pluspol oben, schwarze Minusmarkierung unten.
4. Pin 1: U1 rechts unten, U2 links oben, U3 rechts unten, **U4 links oben, U5 links oben**.
5. JL und JR sind leer; J1 öffnet zur oberen Platinenkante.
6. JLC nimmt U4 (QFN-20, 0,4 mm) im Economic-Verfahren an. Über die Teilesuche war das nicht abfragbar.

## ESP-Modul montieren (selbst)
Zuerst die Platine ohne ESP prüfen (Labornetzteil 28 V mit 70 mA Strombegrenzung an J1: TP2 ca. 18 V, TP5 3,3 V; mit vertauschten Adern unter 1 mA) und das ESP-Modul einzeln per USB flashen. **USB nie anschließen, solange der Bus verbunden ist.**

| | Flache Buchsenleiste (empfohlen für die erste Platine) | Direkt einlöten |
|---|---|---|
| Teile je Platine | 2 × Samtec **SLW-115-01-T-S** (1×15, 2,54 mm, 4,57 mm hoch), nicht bei JLC, z. B. Samtec oder DigiKey | keine |
| ESP-Stifte | auf etwa 2,5 mm kürzen; Samtec nennt 2,16–2,92 mm Einstecktiefe | durchstecken, löten, unten abschneiden |
| Kunststoffsteg am Modul | abziehen (flach) oder dranlassen | **dranlassen**, unter dem Modul müssen mindestens 2,5 mm frei sein |
| Gesamthöhe, gerechnet mit etwa 1 mm Lötüberstand | rund 13 mm ohne Steg, knapp 15 mm mit Steg | rund 13 mm |
| Modul tauschen | abziehen | 30 Stifte auslöten |

- Höchste Teile sind in beiden flachen Varianten die Elkos C1/C2. Annahmen: Steg 2,5 mm, Modulplatine 1,6 mm, Aufbau 3,5 mm.
- Samtec empfiehlt 0,86-mm-Löcher, die Platine hat 1,0 mm. Die Beinchen (0,64 × 0,41 mm) haben etwas Spiel: zum Löten mit aufgestecktem Modul ausrichten.
- Lage: Antenne über dem Feld „Antenne hier“, USB-C zur Klemme hin.

## Kostenschätzung (ohne Gewähr)
Grundlage: [JLC-Preisseite](https://jlcpcb.com/help/article/pcb-assembly-price) (Stand 22.10.2026) und Teilepreise vom 16.12.2026.

| Posten | 2 bestückt | 5 bestückt |
|---|---|---|
| Einrichtung 8,18 $ + Schablone 1,53 $ | 9,71 $ | 9,71 $ |
| 13 Extended-Teile × 3,07 $ | 39,91 $ | 39,91 $ |
| SMT, 218 Lötstellen je Platine × 0,0016 $ | 0,70 $ | 1,74 $ |
| Handlötung 3,58 $ + 2 Lötstellen × 0,0164 $ | 3,65 $ | 3,74 $ |
| Bauteile mit Verschnitt | 12,37 $ | 20,27 $ |
| Bestätigung der Bauteillage | 0,45 $ | 0,45 $ |
| **Summe Bestückung** | **≈ 67 $** | **≈ 76 $** |

Nicht enthalten, weil erst im Warenkorb sichtbar: die Leiterplatten (4 Lagen kosten mehr als 2), Versand, Einfuhrabgaben. Dazu kommen die Samtec-Leisten (1,78 € je Stück bei DigiKey, 1,91 $ bei Samtec, Stand 16.12.2026, ohne Versand).
