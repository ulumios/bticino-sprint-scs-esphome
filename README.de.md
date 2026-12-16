[English](README.md) · **Deutsch**

# Sprint SCS

Ein ESP32-Modul für die **BTicino Sprint am SCS-Zweidrahtbus**, angeschlossen an deren zwei BUS-Klemmen. Es misst und entschlüsselt den Datenverkehr und bietet einen Türöffner über ESPHome und Home Assistant. Die fertige Platine versorgt sich aus dem Bus; der frühere Aufbau zum reinen Mitlesen verwendet eine potentialfreie USB-Versorgung. Dieses Repository enthält Firmware, Messdaten, Platinenquellen und bebilderte Bauanleitungen.

![Sprint-SCS-Platine Rev 4.0 ohne aufgesetzten ESP32](pcb-rev4/04_Documentation/3D_schraeg.png)

*Ansicht der Platine Rev 4.0, der neueste Entwurf. [Hinweise zu Rev 4.0](docs/pcb-rev4.de.md) · [Hinweise zu v2](docs/pcb.de.md)*

| Platine | Inhalt | Stand |
|---|---|---|
| **Rev 4.0** ([`pcb-rev4/`](pcb-rev4/)) | Türöffner, Mitlesen, Ton, Selbstdiagnose, Schutzschaltung; ESP32 auf flachen Buchsenleisten oder direkt eingelötet; 4 Lagen | am 16. Dezember 2026 fertig entwickelt und am PC geprüft, **noch nicht gefertigt oder getestet** |
| v2 ([`pcb/`](pcb/)) | Türöffner und Mitlesen; ESP32 flach eingelötet; 2 Lagen | am PC geprüft, noch nicht am Bus gemessen |
| v1 | Vorgänger von v2 | am 12. Dezember 2026 **am Bus bestätigt** |

> **Am Bus bestätigt (12. Dezember 2026, Platine v1):** Telegramme werden empfangen, der Türöffner-Button öffnet die Tür, Klingeln wird erkannt, und die Versorgung nur aus dem Bus lief eine Stunde ohne Neustart. Die Firmware sendet das Loslassen (`96 A1 6F A0`) fünf Sekunden nach dem Öffnen-Befehl selbst.
>
> **Noch nicht bestätigt:** alles Neue in v2 und Rev 4.0, vor allem Ton, Schutzschaltung und der höhere Speisestrom. Vor einer Bestellung von Rev 4.0 die Einbautiefe prüfen.

## Funktionen

- ADC-Sniffer zum reinen Mitlesen: Busspannung, Pulstiefe und -breite, Telegramme, Prüfsummen und Rohdaten.
- ESPHome-Anbindung an Home Assistant, verschlüsselte API, Weboberfläche mit Anmeldung und Updates über WLAN mit lokalen Zugangsdaten.
- Türöffner mit automatischem Loslassen nach fünf Sekunden (weiterer Druck wird währenddessen ignoriert) und dauerhaft gespeichertem Schalter **„Senden freigegeben“**.
- Phase 2 zeigt empfangene Telegramme über die externe Komponente, WLAN-Signal, interne ESP-Temperatur und Laufzeit.
- Gemessene Muster für Haustür- und Etagenruf als Grundlage eigener Home-Assistant-Automationen. Diese Automationen sind nicht enthalten.
- Nur Rev 4.0: Messung des Tonpegels über einen Codec ES8311, Selbstdiagnose von Versorgung, Bus und Codec sowie ein vorbereiteter Sprechweg, der ab Werk getrennt ist. An Hardware ungetestet; es wird nichts aufgenommen.
- KiCad-Projekte, Platinengeneratoren, Fertigungsdateien, Ansichten und Decoder-Tests für den PC.

## Hardware-Übersicht

```text
SCS BUS+ (~28 V) ──┬── Schutz / LM317-Stromquelle
                  │       └── Puffer + 18-V-Begrenzung ── 3,3-V-Regler ── ESP32
                  ├── Teiler + LM393-Komparator ──────────────────────── GPIO26 RX
                  └── 270 Ω ── BC817-Kollektor
                                  ↑
ESP32 GPIO27 TX ── 330 Ω ── 100 nF ─┘  (wechselspannungsgekoppelt)
SCS BUS− ─────────────────────────────────────────────────────────────── GND

Nur Phase 1: BUS+ ── 100 kΩ ── GPIO34 ── 4,7 kΩ ── BUS−
ESP32 ── WLAN / ESPHome-API ── Home Assistant
```

| Anschluss | Aufgabe |
|---|---|
| GPIO34 / ADC1 | Analoge Messung in Phase 1 über den Spannungsteiler; auf v2 und Rev 4.0 (D34) stattdessen der Teiler für die Pufferspannung |
| GPIO26 | Phase 2 RX vom LM393; Ruhe HIGH, Puls LOW |
| GPIO27 | Phase 2 TX; HIGH treibt über die Kopplung einen Puls |
| GPIO25 | Umschalter für den Speisestrom, LOW / hochohmig = voll, HIGH = sparsam. v2: ≈ 41,6 / 27,8 mA, Rev 4.0: ≈ 50,0 / 31,3 mA |
| GPIO16–19, 21, 32, 35 | Nur Rev 4.0: Ton-Codec und 3,3-V-Messung, siehe [Anschlüsse](docs/pcb-rev4.de.md#anschlüsse) |
| 3V3, GND | Platinenversorgung; GND ist mit BUS− verbunden |
| VIN | Bei Versorgung über 3V3 frei lassen |

Verwendet wird der klassische **ESP32 WROOM-32 / Joy-IT NodeMCU ESP32 USB-C** mit 2 × 15 Anschlüssen, Raster 2,54 mm und Reihenabstand 25,4 mm. Beim hier verwendeten Joy-IT-Modul sind die **Stiftleisten bereits angelötet**. Beide Platinen messen 41 × 52 mm. Einzelheiten: [Rev 4.0](docs/pcb-rev4.de.md), [v2](docs/pcb.de.md).

## SCS-Bus-Grundlagen

Die beiden Adern übertragen etwa **28 V Gleichspannung** und Daten. Eine dominante Null ist ein kurzer Spannungseinbruch; bei einer Eins bleibt der Bus frei. Ein Bit dauert ungefähr 104 µs (9600 Bit/s). Acht Datenbits werden mit dem niedrigsten Bit zuerst gesendet, eingerahmt von Start- und Stoppbit.

Standardtelegramm: `A8 <vier Nutzbytes> <XOR der Nutzbytes> A3`.

```text
A8 96 A1 6F A4 FC A3
   96 XOR A1 = 37
   37 XOR 6F = 58
   58 XOR A4 = FC
```

`A8` und `A3` gehen nicht in die Prüfsumme ein. An der Testanlage kam jedes Telegramm **dreimal mit ungefähr 10 ms Abstand**. Eine Quittung `A5` wurde nicht beobachtet; daraus folgt nicht, dass es grundsätzlich keine Quittungen gibt. Der Sniffer-Kern erkennt auch erweiterte Telegramme und `A5`. [Protokoll und Messhinweise](docs/telegrams.de.md).

## Gemessene Telegramme

**Beispiel aus der Testanlage:** Außenstation **21**, Wohnung **02**. Dies sind Beispieladressen und keine allgemeingültigen Vorgaben. Vor dem Senden die eigene Anlage mitlesen.

| Ereignis | Vier Nutzbytes | XOR | Beobachtung |
|---|---|---|---|
| P1 / Türöffner | `96 A1 6F A4` | `FC` | Außenstation 21 öffnen |
| Etwa 5 s später | `96 A1 6F A0` | `F8` | Loslassen; in der Aufzeichnung Absender unbekannt, die Firmware sendet es jetzt selbst |
| Haustürruf, erstes Telegramm | `B0 A1 6F 08` | `76` | Danach Ruf an die Wohnung |
| Ruf an Wohnung 02 | `91 02 60 08` | `FB` | Grundlage für Klingel-Automation |
| Während / nach dem Ruf | `B2 A1 6F 08` | `74` | Status der Außenstation |
| Während / nach dem Ruf | `B5 A1 6F 18` | `63` | Status der Außenstation |
| Etagenruf | `B5 02 60 08` | `DF` | Von der Innenstation gesendet |
| Hörer ohne Ruf abheben / auflegen | — | — | Kein Telegramm beobachtet |

P2–P5 wurden nicht näher untersucht. Herkunft und Grenzen der Aufzeichnungen stehen bei den [Messdaten](messung/README.de.md).

## Schnellstart

1. **Platine wählen und bestellen.** Für Rev 4.0 die [Hinweise zu Rev 4.0](docs/pcb-rev4.de.md) lesen und zuerst die Einbautiefe messen. Für die flache v2 die [Hinweise zu v2](docs/pcb.de.md) lesen: v2 besteht die KiCad-DRC (0 Fehler), die Drehungsprüfung und die Via-Prüfung. Vor der Bestellung die Leistung von Z1 (siehe Hinweise) und die Herstellervorschau prüfen.
2. **Bestücken und ESP32 aufsetzen.** Kleine Bauteile um U2 auf genügend Lot prüfen. **Rev 4.0** kommt ohne ESP32-Steckplätze: entweder zwei flache Buchsenleisten (Samtec SLW-115-01-T-S) einlöten und das Modul mit gekürzten Stiften aufstecken, oder das Modul direkt einlöten. **v2:** Bei einem Modul mit bereits angelöteten Stiften JL/JR unbestückt lassen und das Modul direkt einlöten; die Stiftleisten in den v2-Bestelldateien passen nur zu einem Modul mit offenen Lötaugen. Vor dem Einschalten Polung, Pinbeschriftung und Abstände prüfen.
3. **Zugangsdaten vorbereiten und ohne Bus flashen.** [firmware/secrets.yaml.example](firmware/secrets.yaml.example) nach `firmware/secrets.yaml` kopieren und alle Platzhalter ersetzen. Für ADC-Messungen [scs-sniffer.yaml](firmware/scs-sniffer.yaml), für die Komparator-/Sendeplatine [sprint-scs.yaml](firmware/sprint-scs.yaml), für Rev 4.0 mit Tonmessung und Diagnose [sprint-scs-v3-messung.yaml](firmware/sprint-scs-v3-messung.yaml) verwenden. Alle nutzen ESP-IDF. Getestet ist ESPHome 2026.11.3. Befehle und Unterschiede der Verdrahtung stehen in der [Firmware-Anleitung](firmware/ANLEITUNG.md).
4. **WLAN und Home Assistant einrichten.** Mit dem geschützten Hotspot `SCS-Sniffer` oder `Sprint-SCS` verbinden, eigenes WLAN eintragen und das erkannte ESPHome-Gerät mit dem API-Schlüssel hinzufügen. Phase 2 unterstützt zusätzlich Improv über USB. Web-Anmeldung und Update-Passwort privat halten.
5. **Zuerst nur mitlesen.** In Phase 2 ist Senden derzeit standardmäßig erlaubt. Vor Tests **„Senden freigegeben“ ausschalten** und den Zustand nach dem Start prüfen. Erst nach Prüfung der eigenen Adressen und Signalqualität den Türöffner testen. Der Schalter sperrt die Software; er trennt die Hardware nicht.

Bebilderte deutsche Anleitungen: [Phase 1](anleitung-phase1.html), [Lochraster mit ESP32-Pins](anleitung-platine.html), [Übersicht und Verdrahtung](aufbau.html), [Lötfolge](loetfolge.html). Die HTML-Dateien lokal im Browser öffnen; die letzten drei beschreiben den früheren Lochrasteraufbau mit anderer Versorgung und anderen Bauteilwerten als die Platine.

## Projektstand und nächste Schritte

| Bereich | Stand / nächster Schritt |
|---|---|
| Phase 1 | Messungen und reines Mitlesen an der Testanlage abgeschlossen |
| Phase 2 | Am Bus mit Platine v1 bestätigt (12. Dezember 2026): Telegrammempfang, Türöffnen, Klingelerkennung, eine Stunde Versorgung nur aus dem Bus ohne Neustart |
| Platine Rev 4.0 | Entwurf, Bestelldateien und Prüfungen am PC fertig (ERC 0, DRC 0). Offen: Einbautiefe, Fertigung, alle Messungen an Hardware |
| Ton | Firmware und Hardware vorbereitet. Nächster Schritt: Tonpegel am Bus messen; erst danach JP_TX schließen und Sprechen testen. Gespräche annehmen geht noch nicht, dafür ist kein Telegramm bekannt |
| Offener Punkt #11: Platine v2 | In den Dateien erledigt: keine Vias in SMD-Pads, Generator sperrt Via-Positionen an allen Pads, `via_check.py` bricht bei Überlappung ab (v1: 13 Treffer, v2: 0), DRC fehlerfrei, Siebdruck und Fertigungsdaten erneuert |
| Offener Punkt #12: Loslassen | Erledigt: Die Firmware sendet `96 A1 6F A0` fünf Sekunden nach `96 A1 6F A4` (Skript `tuer_oeffnen`, Modus `single`) |
| Speisestrom und Pufferspannung | Hardware vorhanden (Schalter an GPIO25, Teiler an GPIO34), simuliert. Die Firmware für Rev 4.0 misst die Pufferspannung und bleibt im vollen Strom. Geplant: nach WLAN-Verbindung sparsam, unter etwa 16 V Pufferspannung zurück auf voll |
| Weitere Arbeit | Busimpedanz / 270-Ω-Sendewiderstand, Pulstiefe unter Last, Wärmeverhalten (Z-Diode, Regler) und Klingel-Automationen prüfen |

Die Nummern stammen aus der Aufgabenliste des Ursprungsprojekts und bezeichnen keine bereits angelegten Issues dieses öffentlichen Repositories.

## Erfahrungen und Fehlersuche

Die [Fehlersuche](docs/debugging.de.md) enthält alle dokumentierten Erkenntnisse: Lotverlust durch Vias, CPL-Drehungen und Bauteilmittelpunkte, Stiftleistenersatz **C2932704 → C124373**, niedrige Bauhöhe mit Stiftleisten, interne Temperatur, das Loslassen nach fünf Sekunden, ADC-Abgleich und Datenlücken, Windows-Buildpfade, Versorgungspuffer und Fallen beider Router.

Im Gehäuse wurden intern etwa **61–68 °C** angezeigt. Die Ausgangsnotizen schätzen 20–30 K Unterschied zur Umgebung; das ist weder eine kalibrierte Umgebungsmessung noch ein Nachweis sicherer Bauteiltemperaturen. Regler und Z-Diode getrennt auf Erwärmung prüfen.

Decoder-Tests aus dem Hauptverzeichnis starten:

```sh
g++ -std=c++17 -O2 -Ifirmware/components/scs_sniffer firmware/test/test_core.cpp -o /tmp/sprint-scs-test
/tmp/sprint-scs-test
```

Die Tests `test_codec_core.cpp`, `test_diagnose_core.cpp` und `test_ton_core.cpp` im selben Ordner lassen sich ohne Include-Pfad übersetzen. Ton-Werkzeuge: `python werkzeuge/test/test_v3.py`; `werkzeuge/ton_empfang.py --nur-pegel` zeigt Pegel, ohne Ton zu speichern.

## Sicherheit

Eingriffe in die Sprechanlage erfolgen auf eigene Gefahr und nur mit Erlaubnis für die Anlage. Kurzschluss oder fehlerhaftes Senden können die gemeinsame Anlage stören. Konfiguratoren und den vorhandenen Schalter S1 unverändert lassen. USB-Flashen nur ohne Busanschluss; am Bus nur eine potentialfreie Versorgung nutzen und nie einen geerdeten PC oder ein Dock anschließen. Das Modul selbst ist nicht galvanisch getrennt.

**„Senden freigegeben“** als Software-Not-Aus nutzen und das Modul bei Bedarf auch körperlich abtrennen können. Türöffner, ESPHome-API und Weboberfläche nicht öffentlich erreichbar machen. Eine Web-Anmeldung verschlüsselt HTTP nicht. Die Wechselspannungskopplung begrenzt ein festhängendes Sendesignal, ersetzt aber weder sicheren Einbau noch eine Trennmöglichkeit.

## Danksagung und Lizenzen

Danke an [r0bb10/ESPHome-SCS-Bridge](https://github.com/r0bb10/ESPHome-SCS-Bridge) für die Untersuchung des SCS-Protokolls und die externe Komponente für Phase 2, [krahabb/esphome](https://github.com/krahabb/esphome/wiki/scs_bridge) für frühere SCS-Bridge-Arbeit und [Mat931/esp32-doorbell-bus-interface](https://github.com/Mat931/esp32-doorbell-bus-interface) für Schaltungsideen an einem anderen Bus. ESPHome und KiCad ermöglichen Firmware und Platinenentwurf. Genaue Abgrenzung und offene Rechtefragen stehen in den [Drittanbieter-Hinweisen](THIRD_PARTY.md).

Eigene Software, Firmware und Dokumentation: [MIT](LICENSE). Eigener Hardwareentwurf und Fertigungsdateien: [CERN-OHL-P-2.0](pcb/LICENSE). Beides gilt für `pcb/` und `pcb-rev4/`; die Python-Werkzeuge dort bleiben MIT-Software. Für Fremdmaterial gelten dessen eigene Bedingungen. Der Klemmen-Footprint ist jetzt nach Herstellerdatenblatt selbst gezeichnet. **Die Lizenz der externen Sendekomponente am festgelegten Stand ist noch ungeklärt**; dieses Repository vergibt dafür keine MIT-/CERN-Rechte.
