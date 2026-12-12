# Fehlersuche und Erfahrungen

[Projekt](../README.de.md) · [English](debugging.md) · [Platine](pcb.de.md) · [Telegramme](telegrams.de.md)

Diese Hinweise trennen Messungen an der Testanlage, Berechnungen und offene Arbeit. Die Veröffentlichung der Dateien bedeutet keine neue Hardware-Abnahme.

## Vias in SMD-Pads: offener Punkt #11

Die Fertigung meldete Durchkontaktierungen in den Lötpads von R12, R13, R16 und weiteren kleinen Bauteilen um U2. Beim Löten floss Lot in die Löcher; an den Bauteilen blieb zu wenig zurück. Für diese Lieferung wurden keine kalten oder offenen Lötstellen gemeldet. Trotzdem ist das ein Entwurfsfehler.

Der eigene A*-Platinenrouter wechselt die Lage überall dort, wo seine Karte `vblk` dies erlaubt. `blocked_map()` sperrt Kupfer fremder Netze, während Pads des gerade gerouteten Netzes gültige Endpunkte sind. So kann eine Durchkontaktierung mitten im eigenen Lötpad landen. Auch zusätzliche Masse-Vias brauchen diese Sperre.

Für die nächste Platine, in der Aufgabenliste „v2“ genannt:

1. Vias über **allen** SMD-Pads sperren, auch beim eigenen Netz. Der Via-Mittelpunkt braucht mindestens Via-Radius plus 0,1 mm Abstand vom Padrand.
2. Dieselbe Regel auf Masse-Vias anwenden.
3. Eine automatische Überlappungsprüfung ergänzen, die bei einem Treffer abbricht.
4. KiCad-DRC ausführen, Siebdruckrevision ändern und sämtliche Fertigungsdateien neu erzeugen.

Gefüllte und gedeckelte Vias sind eine optionale besondere Fertigung, nicht die normale Lösung. R12/R13/R16 und die benachbarten 0603-Teile unter der Lupe prüfen und fehlendes Lot vor dem Einbau ergänzen. `gen_pcb.py` bleibt erhalten; der Routerfehler wurde in dieser Dokumentationsfassung **nicht** behoben. Eine bestandene elektrische Entwurfsprüfung beweist noch keine gute Lötbarkeit.

## CPL-Drehung und Teileersatz

KiCad-Winkel entsprechen nicht unbedingt den Winkeln beim Bestücker. Die historische [Ausrichtungsprüfung](../pcb/ausrichtung.md) verglich echte JLC-/EasyEDA-Padgeometrie mit KiCad, statt einer allgemeinen Drehtabelle zu vertrauen. In `export_jlc.py` sind folgende Korrekturen festgehalten:

| Gehäuse | Korrektur |
|---|---|
| SOT-223 | +180° |
| TSOT-23-6 | +270° |
| SOT-23 | +180° |
| SOIC-8 | +270° |
| Elko CP_Elec_10x10 | 0°, Plus ist Pad 1 |
| SMA-/SOD-123-Diode | 0°, Kathode ist Pad 1 |
| Stiftleiste 1 × 15 | +270° sowie Versatz von Pin 1 zum Bauteilmittelpunkt |
| KF350-Klemme | 0° |

Bei der 15-poligen Leiste liegt der Mittelpunkt **7 × 2,54 = 17,78 mm** von Pin 1 entfernt. Der Exporter korrigiert das zusätzlich zum Winkel. Eine Community-Datenbank lieferte für TSOT-23, SOT-23, Elko und Stiftleiste falsche Ergebnisse; der Elko wäre verpolt gewesen. Die tatsächliche Bestückungsvorschau auf Polung prüfen.

Mit USB oben zeigte die historische Vorschau U1-Kühlfahne rechts, Q1-Einzelpin rechts, D1-/Z1-Kathodenmarke links, D2-Marke unten, C1/C2 Plus unten und J1-Kabeleinführung zur Oberkante. U2-/U3-Pin-1-Punkte müssen zur jeweiligen Platinenansicht passen. Diese alte Vorschau ist keine Freigabe für Ersatzteile.

Die nicht verfügbare Stiftleiste **C2932704** wurde durch **C124373** (Ckmtw B-2100S15P-A110) ersetzt. U2 wechselte von AP63203WU-7 / C780769 auf **TPS54202DDCR / C191884**, dazu **15 µH / C167837** und **100 kΩ / 22 kΩ** als Rückkopplungsteiler. Ein gleicher Footprintname beweist weder passende Pins noch Drehung. Die alte Prüfung enthält die früheren Teile; `check_rotation.py` für die Ersatzteile erneut ausführen und die Vorschau prüfen. Die Lieferbarkeit wurde für diese Fassung nicht neu geprüft.

## Warum Stiftleisten statt Buchsen?

Das vorgesehene Joy-IT-ESP32 hat zwei Reihen offener Lötaugen. Auf der Trägerplatine sitzen männliche 1×15-Stiftleisten; das ESP32 wird darübergesetzt und verlötet. Es ist danach nicht einfach abziehbar. Buchsenleisten erhöhen den Aufbau um ungefähr 8,5 mm auf rund 17 mm. Das gemessene Fach ist nur 45 × 70 × 15 mm groß. Vor Kauf und Löten die genaue ESP32-Ausführung prüfen.

## Loslassen nach fünf Sekunden: offener Punkt #12

Nach `96 A1 6F A4` erscheint ungefähr fünf Sekunden später `96 A1 6F A0`, unabhängig vom Loslassen der Taste. Die Messung verrät nicht, ob Innen- oder Außenstation das sendet. Die aktuelle `sprint-scs.yaml` sendet **nur A4**; bei einer anderen Anlage darf man sich nicht auf ein fremdes automatisches A0 verlassen.

Geplant ist ein eigenes A0 fünf Sekunden nach A4, wie bei bekannten Gateways. Laut Ausgangsnotizen dürfte doppeltes Loslassen unschädlich sein; diese Veröffentlichung ergänzt weder den Zeitgeber noch eine Hardwarebestätigung. Vor Umsetzung klären, wie die verzögerte Freigabe mit der Sendesperre zusammenspielt. Der vorhandene Schalter verwaltet keine verzögerte Freigabe.

## Interne Temperatur und Versorgung

Der interne ESP32-Fühler zeigte im Gehäuse **61–68 °C**. Die Ausgangsnotizen schätzen 20–30 K Abstand zur Umgebung. Daraus keine feste Korrektur für eine angeblich genaue Raumtemperatur ableiten. Die Notizen stuften die Anzeige als akzeptabel ein; eine unabhängige Wärmeprüfung liegt nicht bei. Regler, Z-Diode, Gehäuse und Versorgung bei längerer WLAN-Nutzung prüfen.

Die frühere Lochrasterversorgung nutzte 47,5 Ω am LM317 für etwa 26 mA. Die Platine verwendet **30 Ω** für etwa **41,7 mA**, zwei 470-µF-Kondensatoren und eine 18-V-Begrenzung. Das sind unterschiedliche Aufbauten; Lochrasterzeichnungen und Platinenstückliste nicht vermischen.

Das Verhaltensmodell für TPS54202 ergibt Start bei etwa **15,0 V**, Stopp bei etwa **9,8 V**; bei hoher steigender EN-Schwelle etwa **15,9 V** Start. Der Rückkopplungsteiler 100 kΩ / 22 kΩ ergibt rechnerisch **3,305 V**. Das sind Berechnungen mit Bauteilannahmen, keine gemessenen Einschaltwerte und keine Prüfung der Reglerstabilität. Die Versorgungssimulation bildet den Schaltregler nicht im Detail nach.

Ohne ESP-Last ergeben sich etwa **0,76 W** an einer 1-W-Z-Diode. Wärme beobachten, statt allein auf die Nennleistung zu vertrauen. Einschalten und WLAN können den Puffer entladen: Bei Neustarts Spannungen und Einschalthysterese prüfen; größere Puffer oder geringere Funkleistung erst nach Messung erwägen. `power_save_mode: light` ist in Phase 2 bereits gesetzt. Umschaltbarer Strom oder größere Z-Diode mit mehr Kupferfläche sind mögliche spätere Änderungen und noch nicht umgesetzt.

## Empfang und Senden prüfen

- **RX:** GPIO26 braucht HIGH in Ruhe und LOW während des Einbruchs. Der offene Kollektorausgang des LM393 nutzt 10 kΩ als Pull-up. Aktuell R3/R4 = 100 kΩ/4,7 kΩ und gekoppelte Schwelle R5/R6/C9 = 68 kΩ/1 MΩ/22 µF. Das Modell ergab rund 82 mV Abstand in Ruhe und im Puls; dies sind simulierte Komparatoreingangswerte, keine Pulstiefen am Bus.
- **TX:** GPIO27 → 330 Ω → 100 nF → BC817, dazu 10 kΩ Basisableitung und 1N4148W-Klemme. Bei festem HIGH sperrt die Kopplung im Modell nach ungefähr 130 µs. Bei neun Null-Bits hintereinander blieben im Modell mindestens etwa 1,85 mA Basisstrom. Das schützt nicht vor jedem Firmware- oder Transistorfehler.
- **Buslast:** Der gemessene Einbruch liegt um 4 V; die Busimpedanz wurde nicht bestimmt. Der vorgeschlagene Zusatzlasttest mit 2 kΩ fand nicht statt. Der 270-Ω-Sendewiderstand und die Pulstiefe mit kompletter Versorgung sind noch zu prüfen: erst passiv mitlesen, dann einzelne Testsendungen.
- **Ausweichlösung:** Als Alternative wurde ein PhotoMOS AQY212 parallel zu P1 festgehalten: Eingang über 330 Ω vom GPIO, ungefähr 800 ms Ansteuerung. Das ist ein anderer Anschluss und weder die hier gelieferte Bus-Schaltung noch enthaltene Firmware.

## ADC-Messung und Decoder

Klassisches ESP32 mit **ADC1 GPIO34** verwenden. ADC2 kollidiert mit WLAN; C3/S3 verhalten sich bei der ADC-Aufzeichnung anders und sind kein direkter Ersatz. Der Teiler 100 kΩ / 4,7 kΩ belastet den Bus mit etwa 0,27 mA und ergibt bei 28 V ungefähr 1,26 V. Kein Kondensator am Messpunkt: Er würde die kurzen Einbrüche verwischen. Der ADC nutzt 6 dB Dämpfung.

Mit Teilerfaktor **22,28** wurden 28,75 V angezeigt, das Multimeter zeigte 28,3 V. Deshalb steht in der YAML **21,93**: `neuer Faktor = alter Faktor × Multimeter / Anzeige`. Dies ist ein Abgleichbeispiel der Testanlage und kein allgemeingültiger Präzisionswert. In den Rohdaten steht weiterhin der ursprüngliche Faktor.

400 kS/s bedeuten rechnerisch 2,5 µs Abtastabstand. Doppelte Messwerte verminderten die wirksame Auflösung auf ungefähr **5 µs**. Gemessen wurden etwa **104,9 µs** pro Bit, **3,9–4,3 V** Pulstiefe und **30–35 µs** Pulsbreite, mit Ausnahmen im Log. Drei Wiederholungen hatten grob 10 ms Abstand. Verzögerte Logausgabe macht die gedruckten Zeitstempel ungeeignet für genaue Zeitmessungen.

| Beobachtung | Prüfen |
|---|---|
| Keine Pulse trotz Betätigung | Verdrahtung, GPIO34, dann Schwelle von 0,5 V auf 0,3 / 0,2 V senken |
| Ständige falsche Pulse / Formatfehler | Schwelle Richtung 0,8 / 1,0 V erhöhen; Versorgung und Leitungen prüfen |
| Falsche Ruhespannung | Masse, Teiler, Abgleich und gewählten Pin prüfen |
| Falsches XOR, Zeitfehler oder Überlauf | Telegramm als ungültig behandeln; Rohdaten aufzeichnen |
| ADC-Lesefehler / Datenlücke | Unvollständiger Burst und Dump werden verworfen; nach Ruhepause wird neu synchronisiert |
| Neustart oder fehlgeschlagene Mess-Task | Speicher-/Taskfehlermeldung und Versorgung prüfen; alte Anzeigen nicht als gültige Messung deuten |

Der Detektor behandelt langsame Basislinienänderungen und lange Einbrüche getrennt. Pulse und Dumps nutzen den **konfigurierten ADC-Takt**; die angezeigte Abtastrate ist der Auslesedurchsatz. Statistiken werden als einheitliche Momentaufnahme übertragen. Rohdaten werden auf mehrere Schleifendurchläufe verteilt: höchstens zwei Zeilen und 1 ms Zeitbudget, wobei ein einzelner Logaufruf länger dauern kann. Prüfsummen-, Zeit- und Überlauffehler dürfen nie als gültiges Telegramm gelten.

Die PC-Tests behandeln Öffnen/Loslassen, Haustür- und Etagenruf, Quittungen, Zeitstreuung, falsche Prüfsummen und Zeitlagen, Puffergrenzen, Datenlücken und Burst-Zeitbasis. Sie prüfen weder echten ESP-ADC noch WLAN-Übertragung oder Bus-Hardware.

## Fallen beim Bauen und bei den Routern

Ein ESP-IDF-Build scheiterte unter Windows an einem Pfad mit Umlauten und unter Git Bash/MSYS. Ein sauberer Arbeitsordner ohne Sonderzeichen und PowerShell funktionierten im dokumentierten Versuch. `.esphome/`-Zwischenstände nicht zwischen diesen Pfaden kopieren. Historische Flash-/RAM-Belegung: ungefähr 46 %/27 % in Phase 1 und 49 %/31 % in Phase 2; abhängig von den Werkzeugversionen.

`pcb/gen_pcb.py` benötigt **KiCad-10-Python-Bindings und NumPy**. Ein normales Python kann `pcbnew` nicht automatisch laden. Die Footprintsuche setzt voraus, dass KiCads Python im Installationsordner `bin` liegt; bei anderen Installationen die Umgebung anpassen. Der Exporter sucht derzeit daneben `kicad-cli.exe`. Vor dem Ausführen die [Werkzeughinweise](pcb.de.md) lesen. Fertiges Routing ersetzt weder DRC noch Lötbarkeits- oder Schaltungsprüfung. Der SW-Knoten muss vom empfindlichen Rückkopplungsbereich fernbleiben; eine alte DRC bestätigt keine veränderten Teile oder Leiterbahnen.

`tools/route.py` ist ein **anderer Router**: Er überschreibt die historische Lochrasterzeichnung in `aufbau.html`. Seine rechtwinkligen Drähte können sich ohne Verbindung kreuzen; nur markierte Knoten verbinden. Kreuzungen isolieren und Bauteil-/Unterseitenansicht beachten. Das Raster setzt einen aufgeklebten ESP mit kurzen Pinresten voraus und lässt Löcher darunter frei; das entspricht nicht der Trägerplatine mit Stiftleisten. Vor dem Neuerzeugen eine Kopie sichern.
