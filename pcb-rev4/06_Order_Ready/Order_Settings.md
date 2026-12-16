# Bestelleinstellungen Sprint SCS Rev 4.0 (JLCPCB)

> **Vor der Bestellung klären:** Reicht die Einbautiefe für die Buchsenleisten? Ab Platinenunterkante rechnerisch 15,2–17,7 mm, mit Lötüberständen 17,2–20,7 mm; das Fach der Testanlage misst nur 15 mm.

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

- 88 Teile, 46 BOM-Zeilen, alle auf der Oberseite.
- Kleinste Teile: 0402 und der Codec U4 mit 0,4 mm Pinabstand. Beides liegt **genau an der Grenze** des Economic-Verfahrens. Lehnt JLC das ab, bleibt das Standard-Verfahren; dort gilt mindestens 70 × 70 mm, es braucht also einen Nutzen oder Ränder.
- Bedrahtet (Handlötung durch JLC): **J1, JL, JR**. JL/JR sind Buchsenleisten (8,5 mm), das ESP-Modul mit seinen Stiften wird aufgesteckt.
- **Flache Variante, gleiche Platine:** Zeile JL/JR abwählen und das ESP-Modul direkt einlöten. Vorher prüfen, dass unter dem Modul mindestens 2,5 mm frei sind.
- **R11** (Unterseite, Abgleichplatz) und **JP_TX** (Unterseite, Freigabe Sprechen) bleiben offen. JP1 ist eine geschlossene Lötbrücke, TP1–6 und FID1–3 sind nur Kupfer.

## Vor dem Bezahlen in der JLC-Vorschau ansehen
1. Alle 46 Zeilen sind zugeordnet, keine „shortfall“-Meldung.
2. Kathodenring: D1 rechts, D2 rechts, D4 links, D5 links, Z1 links.
3. C1 und C2: Pluspol oben, schwarze Minusmarkierung unten.
4. Pin 1: U1 rechts unten, U2 links oben, U3 rechts unten, **U4 links oben, U5 links oben**.
5. JL und JR sitzen mittig in ihren Lochreihen; J1 öffnet zur oberen Platinenkante.
6. JLC nimmt U4 (QFN-20, 0,4 mm) im Economic-Verfahren an. Über die Teilesuche war das nicht abfragbar.

## Kostenschätzung (ohne Gewähr)
Grundlage: [JLC-Preisseite](https://jlcpcb.com/help/article/pcb-assembly-price) (Stand 22.10.2026) und Teilepreise vom 16.12.2026.

| Posten | 2 bestückt | 5 bestückt |
|---|---|---|
| Einrichtung 8,18 $ + Schablone 1,53 $ | 9,71 $ | 9,71 $ |
| 14 Extended-Teile × 3,07 $ | 42,98 $ | 42,98 $ |
| SMT, 218 Lötstellen je Platine × 0,0016 $ | 0,70 $ | 1,74 $ |
| Handlötung 3,58 $ + 32 Lötstellen × 0,0164 $ | 4,63 $ | 6,20 $ |
| Bauteile mit Verschnitt | 13,22 $ | 22,40 $ |
| Bestätigung der Bauteillage | 0,45 $ | 0,45 $ |
| **Summe Bestückung** | **≈ 72 $** | **≈ 83 $** |

Nicht enthalten, weil erst im Warenkorb sichtbar: die Leiterplatten (4 Lagen kosten mehr als 2), Versand, Einfuhrabgaben.
