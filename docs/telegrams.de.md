# Telegramme und Messungen

[Projekt](../README.de.md) · [English](telegrams.md) · [Rohmessung](../messung/README.de.md)

Alle Stationsadressen sind **Beispiele aus der Testanlage**: Außenstation 21 und Wohnung 02. Nicht ungeprüft an einem anderen Bus senden.

## Übertragung

Der Bus überträgt Versorgung und Daten über dasselbe Aderpaar. Eine Null ist ein kurzer Spannungseinbruch am Anfang einer Bitzelle; bei Eins bleibt der Bus frei. Nominell dauert ein Bit 104 µs, der Einbruch etwa 35 µs, danach folgt eine freie Zeit. Jedes Byte hat ein dominantes Startbit, acht Datenbits mit dem niedrigsten zuerst und ein freies Stoppbit. Zwischen Bytes liegen etwa 70 µs zusätzliche Pause.

```text
Standard: A8 P0 P1 P2 P3 XOR A3              (7 Byte)
Erweitert: A8 P0 P1 P2 P3 P4 P5 P6 P7 XOR A3 (11 Byte)
Quittung: A5
```

XOR wird nur über die Nutzbytes berechnet. Zum Öffnen von Station 21:

```text
0x96 ^ 0xA1 = 0x37
0x37 ^ 0x6F = 0x58
0x58 ^ 0xA4 = 0xFC
Vollständiges Telegramm: A8 96 A1 6F A4 FC A3
```

Der Kern unterstützt erweiterte Telegramme und einzelne A5. Die gelieferten Messungen zeigen nur kurze Telegramme und **keine beobachtete A5-Quittung**. Dies gilt für diese Aufzeichnung. XOR erkennt manche Übertragungsfehler, ist aber keine Zugriffskontrolle.

## Aufgezeichnete Ereignisse

| Ereignis | Vollständiges Telegramm | Deutung / Grenze |
|---|---|---|
| P1 gedrückt | `A8 96 A1 6F A4 FC A3` | Station 21 öffnen |
| Automatisches Loslassen, etwa 5 s später | `A8 96 A1 6F A0 F8 A3` | Absender unklar; nicht ans Loslassen der Taste gebunden |
| Haustürruf beginnt | `A8 B0 A1 6F 08 76 A3` | Danach adressierter Wohnungsruf |
| Wohnungsruf | `A8 91 02 60 08 FB A3` | Wohnung 02 |
| Status | `A8 B2 A1 6F 08 74 A3` | Während / nach dem Ruf beobachtet |
| Status | `A8 B5 A1 6F 18 63 A3` | Während / nach dem Ruf beobachtet |
| Etagenruf | `A8 B5 02 60 08 DF A3` | Innenstation sendet auf dem Bus |
| Hörer ohne Ruf abheben / auflegen | — | Kein Telegramm beobachtet |

Jede beobachtete Meldung kam dreimal mit ungefähr 10 ms Abstand. Die Logausgabe wird teilweise gesammelt; Zeitstempel können deshalb zusammenfallen oder größere Abstände zeigen. Für genaue Bitzeiten die Wellenform verwenden. Für P2–P5 gibt es kein näher bestimmtes Ergebnis; ein allgemeiner Logmarker beweist nicht, dass alle Tasten geprüft wurden.

Frühere Protokollnotizen nennen Station 20 mit `96 A0 6F A4`, Station 21 mit `96 A1 6F A4`, Station 22 mit `96 A2 6F A4` und Wohnungsrufe mit `91 aa 60 08`. Wie Adressen über das gemessene Beispiel hinaus umgesetzt werden, wurde hier nicht geklärt.

## Elektrische Beobachtungen

| Größe | Aufgezeichneter Wert |
|---|---|
| Ruhespannung, Multimeter | 28,3 V |
| Typische Pulstiefe | 3,9–4,3 V, im Mittel etwa 4,0 V |
| Typische Pulsbreite | 30–35 µs |
| Gemessene Bitzelle | Etwa 104,9 µs |
| Eingestellter ADC / Ausleserate der Aufzeichnung | 400000 / 400198 Messungen/s |
| Praktische Auflösung | Ungefähr 5 µs wegen oft doppelter Werte |

Im Log gibt es auch Ausreißer. Die Einbrüche waren ungefähr rechteckig mit steilen Flanken. Oszilloskop und Messung der Busimpedanz standen nicht zur Verfügung. Pulstiefe unter Last des fertigen Moduls und der 270-Ω-Sendewiderstand bleiben zu prüfen. Die vorgeschlagene zusätzliche 2-kΩ-Last wurde nicht angeschlossen.

## Messdaten verwenden

Die `.hex`-Datei enthält fortlaufende **dreistellige Hexwerte für 12-Bit-ADC-Messungen**, keinen gewöhnlichen Byte-Netzwerkmitschnitt. Zusatzangaben stehen im Log und in den [Messhinweisen](../messung/README.de.md). `pcb/simulate.py` liest die Werte mit dem ursprünglichen Teilerfaktor 22,28 und richtet die Ruhespannung an 28,3 V aus. Der spätere YAML-Abgleich ist 21,93; alte Rohwerte nicht stillschweigend umdeuten.

Für eine Klingel-Automation in Home Assistant die empfangene Entität „Telegram“ der externen Komponente am eigenen Gerät prüfen. In den Ausgangsnotizen wurde auf einen enthaltenen Text `91.02.60.08` reagiert. Tatsächliche Entität und Format kontrollieren und die drei Wiederholungen zusammenfassen, damit keine dreifachen Meldungen entstehen. Die Automation liegt nicht bei; die Empfangsentität stammt aus der externen Komponente und nicht aus einer lokalen Textsensor-Definition der Phase-2-YAML.

Protokollhintergrund: [r0bb10/ESPHome-SCS-Bridge](https://github.com/r0bb10/ESPHome-SCS-Bridge); Abhängigkeiten und Lizenzgrenzen in [THIRD_PARTY.md](../THIRD_PARTY.md). Die Messwerte sind einzelne Beobachtungen und keine vollständige SCS-Spezifikation.
