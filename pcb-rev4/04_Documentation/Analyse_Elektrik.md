# Elektrische Analyse Rev 4.0

Zahlen: `05_Validation/simulation.txt` (eigenes Rechenmodell) und Datenblätter. Es sind **keine Messwerte**.

## Versorgung, Empfang, Senden
| Block | Ergebnis | Grenze |
|---|---|---|
| Konstantstrom aus dem Bus | **50,0 mA** voll, 31,3 mA sparsam (Platine v2: 41,6/27,8) | F1 hält 0,2 A |
| Anlauf und Dauerbetrieb, vier Lastprofile einschließlich Ton-Stream | Start 0,28 s, VBUF mindestens 17,9 V, keine Neustarts | Stopp 9,8 V |
| U1 LM317 (Handrechnung) | 0,39 W bei 28,3 V, 0,63 W bei 33 V Bus, kurz ca. 1,3 W beim Laden | Kühlfläche am Tab |
| Z1 | höchstens 0,76 W, ohne ESP 0,92 W | 3-W-Typ, abhängig von der Kühlfläche |
| Puffer VBUF | typ. 18,4 V | U2 max. 28 V Betrieb, C1/C2 35 V |
| 3,3 V | 3,305 V | – |
| Q2 Gate | an ≥ 2,24 V, aus ≤ −0,24 V, höchstens 9,59 V | ±12 V |
| Sendestrom | 100,6 mA je Puls | D4 150 mA, Q1 500 mA |
| R10 | höchstens 0,83 W im Telegramm | 1 W |
| Empfänger | Testtelegramm richtig dekodiert, Reserve ±82 mV | – |
| Vertauschte Busadern | 0,31 mA Reststrom, kein Teil überlastet | – |

## Ton
| Block | Ergebnis |
|---|---|
| Abgriff | R24 47 kΩ + C30 100 nF/50 V: kein Gleichstrom vom Bus |
| Pegel, R26 = 470 Ω | −42,9 dB bei 300 Hz und 1 kHz, −43,3 dB bei 3,4 kHz, −62,9 dB bei 100 kHz |
| davon Abschwächer allein | −40,09 dB, wie in der Firmware eingetragen. Der Codec-Eingang (6 kΩ laut Datenblatt) zieht weitere 2,7 dB ab; angezeigte Buspegel sind also ca. 2,7 dB zu klein |
| R26 = 5,1 kΩ / ohne | −23 dB / −3 dB, falls der Buspegel kleiner ist als gedacht |
| Bussprung 33 V | höchstens 0,70 mA in D6 |
| Sprechen | JP_TX offen: elektrisch getrennt. Geschlossen: höchstens 5,8 / 22,9 / 106 mVrms an 50 / 200 / 1000 Ω Busimpedanz (Annahme) |
| C21 oder C22 durchgeschlagen | kein Gleichstrom; beide: 3,0 mA |

## Beim Codec ES8311 nicht durch das Datenblatt belegt
1. MCLK dauerhaft an GND. Die Firmware nimmt den Takt aus BCLK; das Datenblatt verbietet es nicht, nennt es aber auch nicht.
2. OUTN offen. Die Typschaltung nutzt den Ausgang differenziell.
3. Einschaltreihenfolge der Versorgungspins (hier alle gemeinsam an A3V3).
4. Zahlenwert der Vollaussteuerung.

## Restrisiken
1. Fällt Q1 mit Dauerkurzschluss aus, fließen ca. 0,1 A. F1 löst dabei nicht aus, R10 wird mit ca. 2,7–2,9 W überlastet und der Bus gestört. Das galt auch für v1 und v2.
2. F1 löst bei einem Kurzschluss nur aus, wenn das Busnetzteil mehr als ca. 0,46 A liefert. Dessen Grenze ist nicht bekannt.
3. Die Platine zieht dauerhaft 50 mA statt 41,7 mA aus dem Bus. Ob das Busnetzteil das verträgt, ist nicht gemessen.
4. Tonpegel und Impedanz des Busses sind nicht gemessen. R26 und die Sprechstufe können deshalb eine Anpassung brauchen.
5. Keine galvanische Trennung: GND = BUS−. USB nur ohne Bus oder potentialfrei anschließen.
6. **Wärme:** Die Firmware v3 bleibt dauerhaft im vollen Strom. Z1 und U1 geben dann zusammen rund 1–1,3 W im geschlossenen Fach ab. Im Rechenmodell reicht der Sparbetrieb (GPIO25 HIGH, 31,3 mA) auch für den Ton-Stream. Empfehlung: nach dem Verbindungsaufbau auf sparsam schalten; vorher am Gerät messen. Nicht umgesetzt.
7. C30 (100 nF/50 V) verliert unter 28 V Gleichspannung Kapazität. Die untere Grenzfrequenz steigt geschätzt von 34 Hz auf 70–110 Hz, für Sprache unkritisch.
8. F1 ist bis 33 V zugelassen, das ist genau die obere Busspannung.
9. Nicht simuliert: Stabilität des Reglers, EMV, Einstreuung des Schaltreglers in den Ton, Erwärmung im Gehäuse.
