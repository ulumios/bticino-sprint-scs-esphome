# Platine Rev 4.0: Ton, Selbstdiagnose und Schutzschaltung

[Projekt](../README.de.md) · [English](pcb-rev4.md) · [Platine v2](pcb.de.md)

![Platine Rev 4.0](../pcb-rev4/04_Documentation/3D_schraeg.png)

> **Stand: 16. Dezember 2026 – fertig entwickelt und am PC geprüft, noch nicht gefertigt oder an Hardware getestet.** Die Grundschaltung für Empfangen und Senden hat sich mit Platine v1 am Bus bewährt. Alles Neue in Rev 4.0 (Schutz, höherer Speisestrom, Ton) ist nur berechnet.

## Neu gegenüber v2

| Bereich | v2 | Rev 4.0 |
|---|---|---|
| Lagen | 2 | 4 (Signal / GND / 3,3 V / Signal), gleicher Umriss 41 × 52 mm und gleiche Pinbelegung |
| Schutz | Längsdiode, Z-Diode | zusätzlich Sicherung F1 und Schutzdioden D3–D5 gegen Kurzschluss, Überspannung und vertauschte Busadern |
| Ton hören | – | Codec ES8311 mit gleichstromfreiem Abgriff am Bus |
| Ton sprechen | – | bestückt, aber **ab Werk getrennt** (Lötbrücke JP_TX offen) |
| Selbstdiagnose | Pufferspannung (GPIO34) | zusätzlich 3,3-V-Schiene (GPIO32) und Codec-Selbsttest |
| Speisestrom (GPIO25) | ≈ 41,6 / 27,8 mA | **≈ 50,0 / 31,3 mA** voll / sparsam |
| ESP32 | eingelötet | auf **flache, von JLCPCB bestückte Buchsen** gesteckt |

Der vollständige Schaltplan liegt bei: [Schaltplan.pdf](../pcb-rev4/04_Documentation/Schaltplan.pdf).

## Vor der Bestellung klären

- **JLCPCB bestückt alles, auch die ESP32-Buchsen.** Extra zu bestellen ist nichts. Eine flache 15-polige Buchse gibt es dort nicht, deshalb besteht jede Reihe aus zwei Stücken (Hong Cheng HC-PM254-5.0H, 5,0 mm hoch, 7 + 7 und 7 + 6 Pole). D5, D33 und VIN, die die Platine nicht benutzt, haben keinen Kontakt.
- **Von Hand bleibt:** Kunststoffsteg vom Modul abziehen, die Stifte in kleinen Schritten kürzen, bis das Modul auf den Buchsen aufliegt, und die drei unbenutzten Stifte so weit kürzen, dass sie die Platine nicht berühren. Die Einstecktiefe nennt das Datenblatt der Buchsen nicht.
- **Einbautiefe.** Gerechnete Gesamthöhe mit etwa 1 mm Lötüberstand: rund 13 mm ohne den Kunststoffsteg des Moduls, gut 15 mm mit Steg. Das Fach der Testanlage ist **15 mm** tief. An echten Teilen noch nicht gemessen.
- **Codec U4** (QFN-20, 0,4 mm Pinabstand) und die 0402-Teile liegen genau an der Grenze der Economic-Bestückung von JLCPCB. Ob sie angenommen werden, zeigt erst die Bestellvorschau.
- Alle Einstellungen, die Prüfliste für die Vorschau und eine Kostenschätzung stehen in [Order_Settings.md](../pcb-rev4/06_Order_Ready/Order_Settings.md). Bestelldateien: `Gerber.zip`, `BOM.csv` und `CPL.csv` in [pcb-rev4/06_Order_Ready](../pcb-rev4/06_Order_Ready/).

## Anschlüsse

| GPIO | Aufgabe |
|---|---|
| 26 / 27 | SCS empfangen / senden |
| 25 | Speisestrom, HIGH = sparsam |
| 34 | Pufferspannung, Faktor 15,242 |
| 32 | 3,3-V-Schiene, Faktor 2,4242 |
| 18 / 19 | Codec I²C SCL / SDA |
| 17 / 16 | I²S BCLK / LRCK |
| 35 / 21 | Ton vom / zum Codec |

## Firmware

| Datei | Zweck |
|---|---|
| [sprint-scs.yaml](../firmware/sprint-scs.yaml) | Türöffner und Mitlesen ohne Ton |
| [sprint-scs-v3-messung.yaml](../firmware/sprint-scs-v3-messung.yaml) | **Einstieg für Rev 4.0:** zusätzlich Diagnose und Messung des Tonpegels, keine Toneinspeisung |
| [sprint-scs-v3-sprechen.yaml](../firmware/sprint-scs-v3-sprechen.yaml) | vorbereiteter Sprechweg; erst nach Messung des Buspegels und geschlossener Lötbrücke JP_TX |

Einzelheiten, TCP-Format und Grenzen: [V3-AUDIO.md](../firmware/V3-AUDIO.md). Gespräche annehmen oder beenden ist **nicht** umgesetzt, weil dafür kein Telegramm bestätigt ist. Es wird nichts aufgenommen oder gespeichert. Der Ton-Port hat keine Anmeldung und keine Verschlüsselung: nur im vertrauenswürdigen Netz nutzen. Fremde Gespräche aufzunehmen ist strafbar (in Deutschland § 201 StGB).

## Durchgeführte Prüfungen

| Prüfung | Ergebnis |
|---|---|
| ERC / DRC mit Schaltplanabgleich (KiCad 10.0.8) | 0 / 0, keine offenen Verbindungen |
| Netzliste gegen Sollschaltung | 54 Netze, 243 Anschlüsse gleich |
| Polarität und Drehung von 86 Teilen; die vier ESP32-Buchsen deckt die Prüfung der Bestelldateien ab | 0 Abweichungen |
| Fertige Bestelldateien, alle vier Lagen | 30 von 30 Prüfungen bestanden |
| Gegenprobe mit eingebauten Fehlern | 14 von 14 erkannt |
| Rechenmodell Versorgung, Senden, Verpolung, Ton | bestanden |

**Nicht geprüft:** echte Hardware, Erwärmung, Störabstrahlung, Pulstiefe und Tonpegel am Bus, Sprechweg, die JLCPCB-Vorschau und ein ESPHome-Build mit genau diesem Stand. Restrisiken stehen in der [elektrischen Analyse](../pcb-rev4/04_Documentation/Analyse_Elektrik.md), zum Beispiel rund 1–1,3 W Dauerwärme und dauerhaft 50 mA Last am Busnetzteil.

## Neu erzeugen

`tools/design.py` ist die einzige Quelle für Bauteile und Netze. Aufruf mit dem Python von KiCad in `pcb-rev4/01_Final_Project`:

```text
<KiCad-Python> tools/gen_sch.py          erzeugt Projektbibliothek und Schaltplan, prüft die Netzliste
<KiCad-Python> tools/gen_pcb.py          überschreibt die Platine
<KiCad-Python> tools/check_rotation.py   lädt öffentliche EasyEDA-Footprints in einen lokalen Cache
<KiCad-Python> tools/simulate.py
<KiCad-Python> tools/export.py
<KiCad-Python> tools/verify_output.py    braucht den Cache von check_rotation.py
```

Standard-Footprints von KiCad liegen hier nicht bei. Nach dem Klonen einmal `gen_sch.py` ausführen; bis dahin meldet KiCad fehlende Bibliotheks-Footprints, obwohl die Platine selbst vollständig ist.

Hardware: [CERN-OHL-P-2.0](../pcb/LICENSE). Python-Skripte: [MIT](../LICENSE).
