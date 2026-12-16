# Ton mit Platine Rev 4.0: Firmware und vorbereitete Telefonanbindung

[Projektübersicht](../README.de.md) · [Platine Rev 4.0](../docs/pcb-rev4.de.md)

> Die Firmware-Generation „v3“ gehört zur Platine **Rev 4.0**. Auf echter Hardware ist sie noch nicht getestet; der Tonpegel am Bus ist ungemessen.

Standard ist `sprint-scs-v3-messung.yaml`, Ziel ESPHome **2026.11.3 / ESP-IDF**, klassischer ESP32-WROOM-32 ohne PSRAM.
Die Komponente `components/scs_ton_i2s` enthält Codec-Ansteuerung, TCP-Strom, Marker und passiven RMT-Empfang.
GPIO34 misst ausschließlich die Pufferspannung. Keine Dateien oder Aufnahmen werden im ESP gespeichert.

## Anschlüsse und Takt

| Funktion | GPIO | Leistenpad | Codec-Pad |
|---|---:|---|---:|
| I²C SCL | 18 | JL9 | U4.1 |
| I²C SDA | 19 | JL10 | U4.19 |
| I²S BCLK | 17 | JL7 | U4.6 |
| I²S LRCK | 16 | JL6 | U4.8 |
| ADC → ESP | 35 (nur Eingang) | JR11 | U4.7 |
| ESP → DAC | 21 | JL11 | U4.9 |
| Strom sparsam, HIGH=sparsam | 25 | JR8 | Q3 |
| SCS RX / TX | 26 / 27 | JR7 / JR6 | LM393 / BC817 |
| VBUF | 34 | JR12 | R22/R23/C11 |

ESP32-I²S1 ist exklusiv reserviert. Kein zusätzliches `i2s_audio`, `microphone`, `speaker` oder `audio_dac`
daneben konfigurieren: Die lokale Komponente besitzt den Treiber und die Codec-Register selbst.
32 Bit pro Slot, zwei Slots, 16 kHz: BCLK **1,024 MHz = 64 Fs**. Der ES8311 bezieht den internen Takt aus
BCLK, multipliziert ihn mit 4 auf 256 Fs; sein MCLK-Pad ist an GND. Ein eigener MCLK würde am klassischen
ESP32 GPIO0/1/3 beanspruchen. Boot-Pins, Flash-Pins und USB-UART bleiben hier frei.
GPIO16/17 setzen ein WROOM-Modul voraus; nicht auf ein WROVER mit dort angeschlossenem PSRAM stecken.

## Start und Schutzfunktionen

- I²C-Adresse 0x18 (CE an GND). Initialisierung erst bei bewusstem Einschalten der Messung.
- Standard: R26=470 Ω, PGA=0 dB, Codec-Digitalverstärkung 0 dB, ALC aus. Die HA-Zahl `Ton PGA` bereitet
  0–30 dB in 3-dB-Schritten vor; Änderungen werden nur bei ausgeschalteter Messung angenommen.
  Register 0x14 steuert den analogen PGA; 0x16 bleibt 0. Die genaue Verstärkung muss am Prüfplatz verifiziert werden.
- Stufe 1: DAC stumm, DAC-Stromversorgung abgeschaltet, alle TX-Samples null, Rückdaten werden verworfen.
- `ton_enable` ist ALWAYS_OFF. Nach 599 s, DMA-/RMT-Fehler oder VBUF <16 V endet die Messung.
  Das Zeitlimit wird bei einer neuen TCP-Verbindung nicht verlängert.
- Voller Versorgungsstrom bleibt aktiv. Der Sparausgang ist intern und wird bei Start/Unterspannung LOW.
- Ein TCP-Client, begrenzte Warteschlangen, nicht blockierender Netzwerkzugriff. Verlorene Samples tragen
  fortlaufende Sample-Nummern; unbestimmbare DMA-Lücken beenden die Messung. Kein Zusammenschieben von Tonlücken.
- Bei Ausschalten, Client-Verlust oder Fehler wird die Einspeisung stumm. Nach neuer Verbindung ist eine neue
  Sprechfreigabe nötig. Es gibt keine automatische Gesprächsannahme und keine Speicherung.

## TCP 7070

Der Rahmen heißt **SCT1**: 32-Byte-Kopf `<4scBHIIQQ`, kleine Byte-Reihenfolge, Typen H (JSON),
A (Audio), E (JSON-Ereignis), Version 1. Audio ist `s16le_codec`, Mono, 16 kHz;
der linke 32-Bit-I²S-Slot wird auf die oberen 16 Bit gekürzt. H nennt `codec=ES8311`, `pga_db`,
`attenuation_db`, `calibrated=false`, Sitzung, Rate und Zeitlimit.
Sample-Zeitstempel sind vom DMA-Start geschätzte Bootzeiten, nicht kalibrierte Bus-/ADC-Laufzeiten.

Nur in Stufe 2 und nach `Sprechen freigegeben` akzeptiert dieselbe TCP-Verbindung in Gegenrichtung
**rohes S16LE, 16 kHz, Mono ohne Rahmen**. Je 512 Byte bilden 256 Samples. Teilpakete werden gesammelt,
bei Unterlauf werden Nullen ausgespielt, bei übervoller Warteschlange endet die Sitzung. Der Sender muss
in Echtzeit mit **32 000 Byte/s** liefern; ein schneller Dateiupload ist kein gültiger Sprechstrom.
Der DAC steht zunächst auf −31,5 dB digital (Register 0x32=0x80 gegenüber 0xBF bei 0 dB).
Für spätere Pegelanpassung ist diese Registerstelle dokumentiert; ab Werk keine HA-Lautstärke mit hohen Pegeln.

Der Port hat keine eigene Anmeldung oder Verschlüsselung. Er öffnet nur während der bewusst gestarteten,
zeitlich begrenzten Sitzung. Nur aus dem vorhandenen vertrauenswürdigen HA-Netz nutzen, nicht ins Internet
weiterleiten. Hier werden keine Netzwerk- oder Firewall-Einstellungen geändert.

## Stufe 2: Intercom statt Assist als Telefonersatz

`sprint-scs-v3-sprechen.yaml` ergänzt nur die freigabepflichtige Rückrichtung. Ein schlanker PCM-Intercom
passt zum WROOM ohne PSRAM und ermöglicht gemeinsame RX/TX-Takte. ESPHome Assist ist eine Sprachassistenten-
Pipeline und kein fertiger SIP-Telefonanschluss. Deshalb werden hier weder Assist noch ein zusätzlicher
Media-Player parallel zum eigenen I²S-Treiber gestartet.

Vorbereiteter Weg: HA bedient `Tonmessung`, Marker, `Sprechen freigegeben` und `Auflegen` über die bestehende
ESPHome-Anbindung. Ein späterer Medienadapter im HA-Umfeld hält TCP 7070, entfernt SCT1-Köpfe und überträgt
PCM zum Telefon. Rückton liefert er als den beschriebenen Rohstrom. **go2rtc versteht SCT1 nicht direkt**;
es braucht eine passende Medienquelle bzw. diesen Adapter. Ein solcher Adapter oder Server ist nicht enthalten.

Für SIP: IP-Telefon am Router ↔ Asterisk-SIP-Nebenstelle ↔ RTP-/PCM-Medienadapter ↔ TCP 7070.
Asterisk kann die Telefonseite und Gesprächssignalisierung übernehmen; der Adapter muss RTP/PCM bzw.
8-kHz-G.711 auf 16-kHz-S16LE umsetzen, Zeitlage und Verbindungsende behandeln und HA-Schalter steuern.
Keine Zugangsdaten oder Serverkonfiguration liegen bei.
Zuerst mit wechselnder Sprechrichtung prüfen: Die Schaltung hat keine Echounterdrückung und keinen
nachgewiesenen SCS-Audiohybrid. Vollduplex-DMA allein garantiert kein rückkopplungsfreies Gegensprechen.

**Abheben/Auflegen bleibt für Busbefehle gesperrt.** In den Messdaten fehlt ein bestätigtes Telegramm dafür;
„Hörer ab/auf ohne Ruf“ erzeugte keines. Die bekannte Türöffnerfolge ist kein Ersatz. In Stufe 2 sind die
Einfügestellen für bestätigte `scs_bticino.send`-Aktionen markiert; `Auflegen` beendet bereits lokal den Ton.
Vor einer vollständigen Telefonfunktion ist die Gesprächsannahme am Bus zu untersuchen.

## Aufnahme

Der Codec besitzt einen ADC. Es gibt weder Aufnahme-Dienst noch Speicherpfad oder Aufnahme-Entität.
`ton_empfang.py --nur-pegel` berechnet nur Zahlen im RAM. Der Dateimodus verweigert Codec-Daten.
Eine spätere Speicherung benötigt eine gesonderte Freischaltung (in Deutschland § 201 StGB beachten: fremde Gespräche aufzunehmen ist strafbar)
und eine eigene geprüfte Erweiterung; sie ist hier nicht implementiert.

## Selbstdiagnose

Beide Stufen verwenden `packages/scs-diagnose.yaml`. Passive Audio-/RMT-Auswertung startet
beim Booten, `Tonmessung` steuert nur noch den externen, zeitbegrenzten TCP-Stream.
Die Strom-/Wärmeabnahme muss diese dauerhaft aktive RAM-Auswertung berücksichtigen.
GPIO32/ADC1 ergänzt die ESP-3V3-Messung, GPIO34 bleibt beim vorhandenen Pufferteiler.
Gesprächs-/Ruhe-RMS werden über die HA-Markierung `Diagnose Gespraech aktiv` unterschieden.

`Selbsttest` benutzt DACL→ASDOUT links (0x44=0x40), DAC-Power-down und Stummschaltung mit
Register-Rücklesen, 1 kHz / −21,07 dBFS RMS. Keine analoge DAC→ADC-Schleife: deren
Wandler und Außenbeschaltung sind dadurch nicht getestet. Erst 16 Nullblöcke und eine Sekunde
Nachlauf erlauben später wieder Sprechen. Hardwareabnahme dieser Sequenz bei offener JP_TX
steht aus. Es gibt keinen SCS-Sendeaufruf im Selbsttest und keine Speicherung.

Prüfstand und offene Punkte: [Platine Rev 4.0](../docs/pcb-rev4.de.md).

## Quellen und Grenzen

- [ES8311 Herstellerdatenblatt Rev. 7, bei Espressif](https://docs.espressif.com/projects/esp-dev-kits/zh-cn/latest/_static/esp32-s2-kaluga-1/datasheet/Audio_ES8311.pdf)
  für Pins, Versorgung, Entkopplung, I²C-Adresse und Taktprinzip.
- [Espressif ES8311-Treiber](https://github.com/espressif/esp-bsp/blob/master/components/es8311/es8311.c)
  für Registerfunktion und BCLK-Taktweg; die lokale Implementierung verwendet keine heruntergeladene Treiberbibliothek.
- [ESPHome 2026.11.3 ES8311](https://github.com/esphome/esphome/blob/2026.11.3/esphome/components/es8311/es8311.cpp)
  als zusätzlicher Registervergleich.
- [ESP-IDF I²S](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/i2s.html)
  für gemeinsame RX/TX-Konfiguration und ESP32-MCLK-Beschränkung.

Die Quellenprüfung ersetzt keine Prüfung von Registerfolge, Kanalwahl, PGA-Skalierung und Fehlerverhalten auf echter Hardware.
