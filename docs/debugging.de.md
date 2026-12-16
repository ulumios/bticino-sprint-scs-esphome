# Fehlersuche und Erfahrungen

[Projekt](../README.de.md) · [English](debugging.md) · [Platine](pcb.de.md) · [Telegramme](telegrams.de.md)

Diese Hinweise trennen Messungen an der Testanlage, Berechnungen und offene Arbeit. Die Veröffentlichung der Dateien bedeutet keine neue Hardware-Abnahme.

## Vias in SMD-Pads: offener Punkt #11 (in v2 gelöst)

Die Fertigung meldete Durchkontaktierungen in den Lötpads von R12, R13, R16 und weiteren kleinen Bauteilen um U2. Beim Löten floss Lot in die Löcher; an den Bauteilen blieb zu wenig zurück. Für diese Lieferung wurden keine kalten oder offenen Lötstellen gemeldet. Trotzdem ist das ein Entwurfsfehler: Die Platine v1 mit diesem Fehler funktionierte am Bus (Phase 2 am 12. Dezember 2026 bestätigt).

Der eigene A*-Platinenrouter wechselt die Lage überall dort, wo seine Karte `vblk` dies erlaubt. `blocked_map()` sperrt Kupfer fremder Netze, während Pads des gerade gerouteten Netzes gültige Endpunkte sind. So kann eine Durchkontaktierung mitten im eigenen Lötpad landen. Auch zusätzliche Masse-Vias brauchen diese Sperre.

Platine v2 (Siebdruck „Sprint SCS v2“) setzt die Korrektur um:

1. Der Generator sperrt Via-Positionen an **allen** Pads, auch beim eigenen Netz. Ein Masse-Pad erhält einen kurzen Stich zu einer eigenen Via, verbunden über die Masseflächen beider Lagen.
2. Dieselbe Regel gilt für Masse-Vias.
3. Die neue Prüfung `pcb/via_check.py` bricht `gen_pcb.py` und `export_jlc.py` bei jeder Überlappung Via/SMD-Pad ab. v1 hatte 13 Treffer, v2 hat 0.
4. KiCad-DRC (KiCad 10) meldet 0 Fehler und 0 unverbundene Pads; Siebdruckrevision und alle Fertigungsdateien wurden neu erzeugt.

Gefüllte und gedeckelte Vias sind für dieses Layout nicht nötig. Wer noch v1-Platinen hat: R12/R13/R16 und die benachbarten 0603-Teile unter der Lupe prüfen und fehlendes Lot ergänzen.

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

Mit USB oben zeigte die historische Vorschau U1-Kühlfahne rechts, Q1-Einzelpin rechts, D1-/Z1-Kathodenmarke links, D2-Marke unten, C1/C2 Plus unten und J1-Kabeleinführung zur Oberkante. U2-/U3-Pin-1-Punkte müssen zur jeweiligen Platinenansicht passen. Diese alte Vorschau ist keine Freigabe der Teile; mit der aktuellen Herstellervorschau vergleichen.

Die nicht verfügbare Stiftleiste **C2932704** wurde durch **C124373** (Ckmtw B-2100S15P-A110) ersetzt. U2 wechselte von AP63203WU-7 / C780769 auf **TPS54202DDCR / C191884**, dazu **15 µH / C167837** und **100 kΩ / 22 kΩ** als Rückkopplungsteiler. `check_rotation.py` wurde für v2 erneut ausgeführt und meldet alle Typen OK, auch für die neuen Q2, Q3, Z1 (SMB) und die KF350-Klemme. Vorschau vor der Bestellung prüfen. Die Lieferbarkeit wurde für diese Fassung nicht neu geprüft.

## ESP32 anschließen: Stiftleisten, Buchsen oder direkt einlöten?

Korrektur: Beim Joy-IT-ESP32 sind die Stiftleisten bereits angelötet; frühere Fassungen dieser Anleitung nannten fälschlich offene Lötaugen. Die männlichen 1×15-Stiftleisten in den v2-Bestelldateien passen deshalb nur zu einem Modul ohne Stiftleisten. Sind die Stifte schon dran, JL/JR unbestückt lassen und das Modul direkt einlöten; es ist danach nicht einfach abziehbar. Übliche 8,5-mm-Buchsenleisten ergeben rund 17 mm Gesamthöhe, das gemessene Fach ist nur 45 × 70 × 15 mm groß. Rev 4.0 lässt die Plätze deshalb frei für flache 4,57-mm-Buchsenleisten oder direktes Einlöten. Vor Kauf und Löten die genaue ESP32-Ausführung prüfen.

## Loslassen nach fünf Sekunden: offener Punkt #12 (umgesetzt)

Nach `96 A1 6F A4` erscheint ungefähr fünf Sekunden später `96 A1 6F A0`, unabhängig vom Loslassen der Taste. Die Messung verrät nicht, ob Innen- oder Außenstation das sendet.

Die `sprint-scs.yaml` sendet A0 jetzt selbst fünf Sekunden nach A4 (Skript `tuer_oeffnen`, Modus `single`). Weiterer Druck während dieser fünf Sekunden wird ignoriert. Getestete ESPHome-Version ist 2026.11.3. Laut Ausgangsnotizen dürfte doppeltes Loslassen unschädlich sein. Der Schalter „Senden freigegeben“ verwaltet keine verzögerte Freigabe.

## Interne Temperatur und Versorgung

Der interne ESP32-Fühler zeigte im Gehäuse **61–68 °C**. Die Ausgangsnotizen schätzen 20–30 K Abstand zur Umgebung. Daraus keine feste Korrektur für eine angeblich genaue Raumtemperatur ableiten. Die Notizen stuften die Anzeige als akzeptabel ein; eine unabhängige Wärmeprüfung liegt nicht bei. Regler, Z-Diode, Gehäuse und Versorgung bei längerer WLAN-Nutzung prüfen.

Die frühere Lochrasterversorgung nutzte 47,5 Ω am LM317 für etwa 26 mA. Platine v1 verwendete **30 Ω** (etwa **41,7 mA**). Platine v2 hat R1 30 Ω + R17 15 Ω in Reihe; Q2 (AO3400A) überbrückt R17, Q3 (2N7002) hängt an GPIO25 (D25): GPIO25 LOW oder hochohmig (auch beim Booten, R21 100 kΩ Pulldown) ergibt vollen Strom ≈ **41,6 mA**, GPIO25 HIGH sparsamen Strom ≈ **27,8 mA**. Dazu kommen zwei 470-µF-Kondensatoren und eine 18-V-Begrenzung. Das sind unterschiedliche Aufbauten; Lochrasterzeichnungen und Platinenstückliste nicht vermischen.

Das Verhaltensmodell für TPS54202 ergibt Start bei etwa **15,0 V**, Stopp bei etwa **9,8 V**; bei hoher steigender EN-Schwelle etwa **15,9 V** Start. Der Rückkopplungsteiler 100 kΩ / 22 kΩ ergibt rechnerisch **3,305 V**. Das sind Berechnungen mit Bauteilannahmen, keine gemessenen Einschaltwerte und keine Prüfung der Reglerstabilität. Die Versorgungssimulation bildet den Schaltregler nicht im Detail nach.

Bei Platine v1 ergaben sich ohne ESP-Last etwa **0,76 W** an einer 1-W-Z-Diode. Platine v2 hat deshalb für Z1 eine Z-Diode 18 V / **3 W** im Gehäuse SMB (1SMB5931BT3G, LCSC C146740) mit Kupferflächen und Wärmevias. Rechnerischer Verlust der Z-Diode: voller Strom mit ESP 0,33–0,60 W, sparsam 0,07–0,35 W; ESP abgetrennt 0,75 W bei vollem und 0,49 W bei sparsamem Strom. **Die JLC-Teileliste nennt für C146740 fälschlich 550 mW; laut Herstellerdatenblatt sind es 3 W.**

Einschalten und WLAN können den Puffer entladen: Bei Neustarts Spannungen und Einschalthysterese prüfen. `power_save_mode: light` ist in Phase 2 bereits gesetzt. Platine v1 lief eine Stunde nur aus dem Bus ohne Neustart (12. Dezember 2026). Auf v2 lässt sich die Pufferspannung über R22 470 kΩ / R23 33 kΩ und C11 100 nF an GPIO34 (D34; Faktor 15,2424, ESPHome `attenuation: 6db`, `multiply: 15.2424`) messen. Geplant ist sparsamer Strom nach der WLAN-Verbindung und die Rückkehr auf vollen Strom unter etwa 16 V Pufferspannung. Beides ist simuliert, noch nicht am Bus gemessen und in der Firmware noch nicht aktiv. `simulate.py` zeigt Start nach 0,34 s und keine Abschaltungen in den Lastprofilen.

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
