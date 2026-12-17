# Bestelleinstellungen Sprint SCS Rev 4.0 (JLCPCB)

> **JLC bestückt alles, auch die Buchsen für das ESP-Modul.** Extern zu bestellen ist nichts. Von Hand bleibt: Stifte am vorhandenen ESP-Modul kürzen und aufstecken, siehe „ESP-Modul montieren“. Die Höhen dort sind gerechnet; das Modul und das eigene Fach bitte nachmessen (Testanlage: 15 mm).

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

- 90 Teile, 47 BOM-Zeilen, alle auf der Oberseite.
- Kleinste Teile: 0402 und der Codec U4 mit 0,4 mm Pinabstand. Beides liegt **genau an der Grenze** des Economic-Verfahrens. Lehnt JLC das ab, bleibt das Standard-Verfahren; dort gilt mindestens 70 × 70 mm, es braucht also einen Nutzen oder Ränder.
- Bedrahtet (Handlötung durch JLC): **J1** und die Buchsen **JL1, JL2, JR1, JR2**.
- **R11** (Unterseite, Abgleichplatz) und **JP_TX** (Unterseite, Freigabe Sprechen) bleiben offen. JP1 ist eine geschlossene Lötbrücke, TP1–6 und FID1–3 sind nur Kupfer.

## Vor dem Bezahlen in der JLC-Vorschau ansehen
1. Alle 47 Zeilen sind zugeordnet, keine „shortfall“-Meldung.
2. Kathodenring: D1 rechts, D2 rechts, D4 links, D5 links, Z1 links.
3. C1 und C2: Pluspol oben, schwarze Minusmarkierung unten.
4. Pin 1: U1 rechts unten, U2 links oben, U3 rechts unten, **U4 links oben, U5 links oben**.
5. JL und JR tragen je zwei Buchsenstücke mit einer Lücke dazwischen (JR zusätzlich oben ein freier Platz); J1 öffnet zur oberen Platinenkante.
6. JLC nimmt U4 (QFN-20, 0,4 mm) im Economic-Verfahren an. Über die Teilesuche war das nicht abfragbar.

## ESP-Modul montieren (selbst)
Zuerst die Platine ohne ESP prüfen (Labornetzteil 28 V mit 70 mA Strombegrenzung an J1: TP2 ca. 18 V, TP5 3,3 V; mit vertauschten Adern unter 1 mA) und das ESP-Modul einzeln per USB flashen. **USB nie anschließen, solange der Bus verbunden ist.**

1. Kunststoffsteg an den Stiften des Moduls abziehen.
2. Stifte in kleinen Schritten kürzen, bis das Modul auf den Buchsen aufliegt. Die Einstecktiefe nennt das [Datenblatt](https://www.lcsc.com/datasheet/C27985232.pdf) nicht.
3. Aufstecken: Antenne über dem Feld „Antenne hier“, USB-C zur Klemme hin. In den Lücken (D5, D33, VIN) steckt der Stift in keiner Buchse; diese drei Stifte so weit kürzen, dass sie die Platine nicht berühren.

Gesamthöhe gerechnet rund 13 mm, mit Steg gut 15 mm. Annahmen: Steg 2,5 mm, Modulplatine 1,6 mm, Aufbau 3,5 mm, Lötüberstand etwa 1 bis 1,4 mm.

**Buchsen:** Hong Cheng HC-PM254-5.0H, 5,0 mm hoch. Eine flache 15-polige gibt es bei JLC nicht, deshalb zwei Stücke je Reihe: JL1 (Pin 1–7), JL2 (9–15), JR1 (2–8), JR2 (10–15). Der Körper ist 0,4 mm länger als das Raster, daher die Lücken. Alle Pins, die die Platine benutzt, haben Kontakt.

**Alternative:** JL1, JL2, JR1, JR2 in der JLC-Teileliste abwählen und das Modul direkt einlöten (Steg dranlassen, mindestens 2,5 mm frei unter dem Modul) oder je Platine 2 × Samtec SLW-115-01-T-S selbst einlöten.

## Kostenschätzung (ohne Gewähr)
Grundlage: [JLC-Preisseite](https://jlcpcb.com/help/article/pcb-assembly-price) (Stand 22.10.2026) und Teilepreise vom 16.12.2026.

| Posten | 2 bestückt | 5 bestückt |
|---|---|---|
| Einrichtung 8,18 $ + Schablone 1,53 $ | 9,71 $ | 9,71 $ |
| 15 Extended-Teile × 3,07 $ | 46,05 $ | 46,05 $ |
| SMT, 218 Lötstellen je Platine × 0,0016 $ | 0,70 $ | 1,74 $ |
| Handlötung 3,58 $ + 29 Lötstellen je Platine × 0,0164 $ | 4,53 $ | 5,96 $ |
| Bauteile mit Verschnitt | 13,54 $ | 23,21 $ |
| Bestätigung der Bauteillage | 0,45 $ | 0,45 $ |
| **Summe Bestückung** | **≈ 75 $** | **≈ 87 $** |

Nicht enthalten, weil erst im Warenkorb sichtbar: die Leiterplatten (4 Lagen kosten mehr als 2), Versand, Einfuhrabgaben.
