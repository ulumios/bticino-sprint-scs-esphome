# Aufzeichnungen aus Phase 1

[Projekt](../README.de.md) · [English](README.md) · [Protokoll](../docs/telegrams.de.md)

Aufgezeichnet am **18. November 2026** mit dem ADC-Sniffer auf klassischem ESP32 und Teiler 100 kΩ / 4,7 kΩ. Station 21 und Wohnung 02 sind **Beispiele aus der Testanlage**; ein Standort wird nicht angegeben.

| Datei | Inhalt |
|---|---|
| [2026-11-18-phase1-log.txt](2026-11-18-phase1-log.txt) | Messmarkierungen, entschlüsselte Telegramme, Pulsstatistik und Rohdaten; nicht benötigte Start-/Speicher-/WLAN-Suchmeldungen entfernt |
| [2026-11-18-rohdaten-p1.hex](2026-11-18-rohdaten-p1.hex) | Unveränderte Zahlenwerte einer P1-Messung; Eingabe für `pcb/simulate.py` |

Das Rohformat besteht aus dreistelligen Hexwerten für **12-Bit-Messwerte**, ohne Adressen oder Trennzeichen. Die Dumpzeilen im Log beginnen zusätzlich mit `R` und einem Messwertversatz; diesen Vorsatz beim Zusammensetzen entfernen. Zusatzangaben des Dumps: `rate=400198 Hz`, `ratio=22.28`, `base=2748`, `thr=52`. Eingestellt waren 400000 Messungen/s; die geloggte Rate beschreibt den Auslesedurchsatz. Der spätere YAML-Abgleich nutzt Teilerfaktor 21,93; die Rohdaten wurden nicht nachträglich umgerechnet.

Zeitstempel sind verstrichene Laufzeit, keine absoluten Ereigniszeiten und keine genaue Messung der Telegrammabstände. Doppelte ADC-Werte begrenzen die praktische Auflösung auf etwa 5 µs. Busimpedanz und zusätzliche Last wurden nicht gemessen. Diese Dateien sind ein begrenzter Versuch, keine vollständige Busübersicht oder allgemeingültige Befehlsliste. Rohzahlen und Messzeilen blieben nach Prüfung auf private Angaben erhalten; aus Beispieladressen lassen sich keine Teilnehmernamen ableiten.
