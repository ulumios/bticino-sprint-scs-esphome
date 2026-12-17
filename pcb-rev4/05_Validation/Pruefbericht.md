# Prüfbericht Rev 4.0 (16.12.2026)

| Prüfung | Werkzeug | Ergebnis | Nachweis |
|---|---|---|---|
| Schaltplan (ERC), alle Schweregrade | KiCad 10.0.8 | 0 Meldungen | `ERC.rpt` |
| Platine (DRC), alle Schweregrade, mit Schaltplanabgleich | KiCad 10.0.8 | 0 Verstöße, 0 offene Verbindungen, 0 Abweichungen | `DRC.rpt` |
| Abgeschaltete Prüfungen / Ausnahmen | KiCad 10.0.8 | keine | `ERC.json`, `DRC.json` |
| Netzliste gegen Sollschaltung | `gen_sch.py` | 54 Netze, 243 Anschlüsse gleich | Ausgabe des Skripts |
| Polarität und Drehung, 86 Teile; die vier ESP-Buchsen prüft `verify_output.py` | `check_rotation.py` | 0 Abweichungen | `Polaritaet_Rotation.md` |
| Fertige Bestelldateien, alle vier Lagen | `verify_output.py` | 30 von 30 bestanden | `Pruefung_Bestelldateien.txt` |
| Fehlertest dieser Dateiprüfung | `fehlertest.py` | alle 14 eingebauten Fehler erkannt | `Gegenprobe_Pruefskript.txt` |
| Rechenmodell Versorgung, Senden, Verpolung, Ton | `simulate.py` | bestanden | `simulation.txt` |
| Verfügbarkeit, 47 Teilearten | `availability.py` | alle lieferbar, Zeitstempel in der Datei | `03_Assembly/Bauteilverfuegbarkeit.md` |
| Firmware-Tests am PC | C++ (MSVC), Python | C++ 4/4; Python 16 bestanden, 1 übersprungen | – |
| Unabhängige Durchsicht (zweite KI-Instanz) | eigene Skripte, Datenblätter | kein elektrischer Blocker | siehe unten |

`test_core.cpp` ließ sich mit MSVC nur in einer Kopie übersetzen, in der das Windows-Makro `OVERFLOW` aufgehoben ist. Die Quelle ist unverändert.

## Befunde der Durchsicht
- **Einbautiefe:** mit flachen Buchsen (5,0 mm) entschärft, aber nicht gemessen (siehe `Order_Settings.md`).
- **Dauerwärme** bei 50 mA und Kapazitätsverlust von C30: in `Analyse_Elektrik.md` aufgenommen, nicht geändert.
- **Via in der Wärmefläche von U4:** Etwas Lot kann in die Bohrung laufen. Bei der kleinen Leistung des Codecs hingenommen.
- Pinzuordnung zur Firmware, Codec, Verstärker, Klemmdioden, Antennenzone, Bauhöhe unter dem Modul: ohne Beanstandung.

Die Durchsicht und die Firmware-Tests stammen vom Stand vor der Änderung an JL/JR. Kupfer und Firmware sind seitdem gleich.

## Nicht geprüft
- Echte Maße des ESP-Moduls und Einbautiefe.
- JLC-Dateiprüfung und Bauteilvorschau; ob JLC U4 (0,4 mm Pinabstand) im Economic-Verfahren annimmt; Lebenszyklus der Teile.
- ESPHome-Build mit diesem Stand (der letzte Build lief mit dem Vorläufer der Platine, gleiche Pins und Faktoren).
- Alles, was echte Hardware braucht: Anlauf, Erwärmung, Störabstrahlung, Pulstiefe, Tonpegel, Sprechweg.

In den 3D-Bildern zeigen die Klemme J1 und U4 ähnliche Gehäuse; im STEP-Modell fehlt J1. Das betrifft nur das Bild.
