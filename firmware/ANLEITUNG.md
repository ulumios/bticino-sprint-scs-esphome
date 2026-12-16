# Firmware einrichten

[Projektübersicht](../README.de.md) · [English overview](../README.md) · [Fehlersuche](../docs/debugging.de.md)

## Die richtige Konfiguration wählen

| Datei | Aufbau | Aufgabe |
|---|---|---|
| `scs-sniffer.yaml` | Klassisches ESP32, Spannungsteiler an GPIO34, potentialfreie USB-Versorgung | Phase 1: messen und mitlesen, sendet nichts |
| `sprint-scs.yaml` | SCS-Platine mit LM393 an GPIO26 und Sendestufe an GPIO27 | Phase 2: Mitlesen und experimenteller Türöffner |
| `sprint-scs-v3-messung.yaml` | Platine [Rev 4.0](../docs/pcb-rev4.de.md) | wie `sprint-scs.yaml`, zusätzlich Selbstdiagnose und Messung des Tonpegels; an Hardware ungetestet |
| `sprint-scs-v3-sprechen.yaml` | Rev 4.0 mit geschlossener Lötbrücke JP_TX | vorbereiteter Sprechweg, erst nach der Pegelmessung |

GPIO34 ist kein Ersatz für den Komparatoreingang GPIO26. Die fertige Platine hat nicht automatisch den separaten ADC-Messanschluss. Beide Konfigurationen verwenden ESP-IDF und ein klassisches ESP32. Gebaut, per OTA geflasht und am Bus getestet mit ESPHome **2026.11.3**.

Phase 1 nutzt die beiliegende eigene Komponente `components/scs_sniffer/`. Phase 2 lädt `scs_bticino` aus dem externen Repository am in der YAML festgelegten Commit. Dessen Verfügbarkeit und Lizenz an diesem Stand sind hier nicht abschließend geprüft; siehe [Drittanbieter-Hinweise](../THIRD_PARTY.md).

## Lokale Zugangsdaten

`secrets.yaml.example` im selben Ordner nach `secrets.yaml` kopieren. Alle fünf Platzhalter durch eigene Werte ersetzen:

- `api_key`: Base64-kodierter Schlüssel aus **32 zufälligen Bytes** für die verschlüsselte ESPHome-API.
- `ota_password`: eigenes Passwort für Updates über WLAN.
- `web_username` und `web_password`: eigene Web-Anmeldung.
- `ap_password`: eigenes Passwort für den Einrichtungs-Hotspot, 8–63 Zeichen.

Einen API-Schlüssel lokal erzeugen und nur in der eigenen Secrets-Datei speichern:

```sh
python -c "import base64,os; print(base64.b64encode(os.urandom(32)).decode())"
```

Passwörter getrennt im Passwortmanager erstellen. Die echte Datei wird durch `.gitignore` ausgeschlossen und darf nicht veröffentlicht werden. Die Beispielvorlage ist absichtlich noch nicht lauffähig. WLAN-Name und -Passwort werden in diesen Vorlagen über den Einrichtungs-Hotspot gewählt und im ESP gespeichert. Wer sie stattdessen in der YAML ergänzt, muss auch dafür `!secret` verwenden.

## ESPHome vorbereiten und flashen

Im ESPHome-Dashboard den gesamten Inhalt von `firmware/` in den eigenen ESPHome-Konfigurationsordner übernehmen, einschließlich der lokalen Komponente. Bei vorhandener `secrets.yaml` nur die fünf fehlenden Einträge ergänzen. Wahlweise lokal aus dem Hauptverzeichnis:

```sh
esphome config firmware/scs-sniffer.yaml
esphome run firmware/scs-sniffer.yaml
```

Für die fertige Platine entsprechend `firmware/sprint-scs.yaml` verwenden. `config` prüft die Konfiguration, `run` baut und bietet das Flashen an. Die lokale Prüfung kann eigene Secrets anzeigen; Ausgaben vor dem Teilen bereinigen.

1. **Bus vollständig vom Modul trennen**, dann ESP32 per USB-C verbinden.
2. Im Dashboard **Install → Manual download → Factory format** wählen. In Chrome/Edge mit [ESPHome Web](https://web.esphome.io) die Firmware installieren. Alternativ lokal über `esphome run` flashen.
3. Mit dem geschützten Hotspot **SCS-Sniffer** beziehungsweise **Sprint-SCS** verbinden und eigenes WLAN einrichten. Phase 2 unterstützt zusätzlich Improv über USB.
4. Das erkannte Gerät in Home Assistant hinzufügen und den eigenen API-Schlüssel eintragen. Danach Updates über WLAN verwenden.
5. In Phase 2 **„Senden freigegeben“ ausschalten** und den Zustand nach dem Start prüfen. Die Vorlage verwendet `RESTORE_DEFAULT_ON`; ohne gespeicherten Zustand ist Senden erlaubt.

Die Weboberfläche ist mit Anmeldung geschützt, HTTP aber unverschlüsselt. Weder Weboberfläche noch Türöffner öffentlich freigeben. Der Freigabeschalter ist nur eine Software-Sperre; eine körperliche Trennmöglichkeit vorsehen.

## Phase 1 anschließen und abgleichen

```text
BUS+ ── 100 kΩ ──┬── GPIO34 (ADC1)
                 │
               4,7 kΩ
                 │
BUS− ────────────┴── GND
```

Kein Kondensator am ADC-Messpunkt. Bei 28 V ergibt der Teiler etwa 1,26 V. ESP32 am angeschlossenen Bus nur potentialfrei versorgen, etwa aus einer Powerbank ohne weitere Verbindung. Keinen geerdeten PC, Dock oder HDMI-Anschluss gleichzeitig verbinden. Aderfarben und Polarität vor Ort prüfen.

Die Webseite unter `scs-sniffer.local` oder die Sensoren in Home Assistant prüfen:

- Ruhespannung ungefähr 28 V; mit dem Multimeter vergleichen.
- Abtastrate ungefähr 400 kS/s.
- Abgleich: `neuer divider_ratio = alter Wert × Multimeter / Anzeige`. Der Vorlagenwert **21,93** stammt aus der Testanlage (28,3 V statt vorher 28,75 V bei Faktor 22,28).

## Messfolge und Rohdaten

Vor jeder Aktion die passende Markierung im Web-Log oder ESPHome-Log setzen:

1. P1 dreimal mit mehreren Sekunden Pause drücken.
2. Haustürklingel zweimal auslösen.
3. Etagenruf betätigen.
4. Hörer ohne Ruf abheben und auflegen.
5. Weitere Tasten bei Bedarf einzeln untersuchen; P2–P5 sind in den vorhandenen Ergebnissen nicht bestimmt.
6. **Rohdaten aufzeichnen** drücken, danach P1 betätigen. `R0000 …`-Zeilen zwischen `ROHDATEN START` und `ROHDATEN ENDE` lokal sichern.

Beispiel aus der Testanlage (Außenstation 21):

```text
TG 12 t=345.678s  A8 96 A1 6F A4 FC A3  [OK]
```

Ruhespannung, tiefsten Wert, Pulstiefe und Pulsbreite zusammen mit dem Ereignis notieren. Vor Weitergabe von Logs WLAN-Namen, Netzwerkadressen, Kennungen und Zugangsdaten entfernen. Die [Messdokumentation](../docs/telegrams.de.md) erklärt das dreistellige ADC-Hexformat.

Ein früher vorgeschlagener Zusatzlasttest mit zwei 1-kΩ-Widerständen in Reihe (etwa 14 mA / 0,4 W insgesamt bei 28 V) wurde an der Testanlage **nicht durchgeführt**. Die Busimpedanz ist deshalb unbekannt. Das ist keine Aufforderung, eine gemeinsam genutzte Anlage ungeprüft zu belasten.

## Phase 2 testen

Mit ausgeschalteter Sendefreigabe zuerst Busruhe, Empfang und eigene Adressen prüfen. Der Empfangssensor „Telegram“ wird von der externen Komponente bereitgestellt. Als Beispiel aus der Testanlage steht `91.02.60.08` für den Ruf an Wohnung 02; eine eigene Klingel-Automation muss Format, Entität und Dreifachwiederholung berücksichtigen.

Der Button **„Türöffner“** sendet in dieser Vorlage `96 A1 6F A4` für Außenstation 21, als Beispiel aus der Testanlage. Vor Tests für die eigene Anlage prüfen. Fünf Sekunden später sendet die Firmware selbst `96 A1 6F A0` (Loslassen); ein weiterer Druck in dieser Zeit wird ignoriert. Öffnen und Loslassen sind an der Testanlage bestätigt.

Bei fehlenden Pulsen, falschem XOR, ADC-Lücken, Neustarts oder hoher Temperatur die [Fehlersuche](../docs/debugging.de.md) verwenden. Fehler-/Überlauftelegramme sind ungültig. Die PC-Tests prüfen den Decoder, nicht die angeschlossene Anlage:

```sh
g++ -std=c++17 -O2 -Ifirmware/components/scs_sniffer firmware/test/test_core.cpp -o /tmp/sprint-scs-test
/tmp/sprint-scs-test
```
