"""Pegelanzeige im Arbeitsspeicher; keine Tonwiedergabe und keine Dateien."""
import math
import struct
import time

from ton_format import ProtocolError, json_payload, validate_metadata


def bestueckung(peak_dbfs, pga_db, attenuation_db):
    """Kandidaten mit Ziel ≤ −18 dBFS; zuerst vorhandene Bestückung nutzen.

    Nur bei unverzerrten Samples sinnvoll. Datenpulse gehören zum Spitzenpegel.
    Ein anderer Buspegel kann außerhalb des gerade beobachteten Fensters liegen.
    """
    if not all(math.isfinite(x) for x in (peak_dbfs, pga_db, attenuation_db)):
        raise ValueError('Endliche Pegel erwartet')
    if peak_dbfs > -1:
        return 'Übersteuerung: R26=470R und PGA=0 dB; erneut messen, keine Pegelrückrechnung.'
    candidates = []
    for resistance, attenuation in [('DNP', 0.40), ('5.1k', 20.23), ('470R', 40.09)]:
        for gain in range(0, 31, 3):
            predicted = peak_dbfs + gain - pga_db + attenuation_db - attenuation
            if predicted <= -18:
                # Vorhandener Widerstand hat Vorrang, danach größte Aussteuerung.
                candidates.append((predicted < -30, abs(attenuation - attenuation_db) > .5,
                                   abs(predicted + 18), resistance, gain, predicted))
    if not candidates:
        return 'R26=470R/PGA=0 dB reicht nicht für 18 dB Reserve; Messung stoppen und Schaltung prüfen.'
    _, _, _, resistor, gain, predicted = min(candidates)
    return f'Vorschlag: R26={resistor}, PGA={gain} dB; erwartete Spitze {predicted:.1f} dBFS. Danach neu messen.'


class PegelMonitor:
    directory = 'RAM (keine Speicherung)'

    def __init__(self):
        self.meta = None
        self.seq = self.expected_sample = self.expected_us = None
        self.last = time.monotonic()
        self.count = self.squares = self.peak = 0

    def accept(self, kind, seq, us, sample, payload):
        if self.seq is not None and seq != self.seq + 1:
            raise ProtocolError('Lücke in der Rahmenfolge')
        self.seq = seq
        if kind == 'H':
            if self.meta is not None or seq != 0:
                raise ProtocolError('Unerwarteter Kopf')
            self.meta = validate_metadata(json_payload(payload))
            if self.meta['encoding'] != 's16le_codec':
                raise ProtocolError('--nur-pegel ist für den v3-Codec vorgesehen')
            print('Codec-Pegel in dBFS; keine kalibrierte Busspannung.')
        elif self.meta is None:
            raise ProtocolError('Daten ohne Kopf')
        elif kind == 'E':
            event = json_payload(payload)
            if event.get('kind') == 'fault':
                raise ProtocolError('Messfehler des Senders')
            if event.get('kind') == 'mark':
                print('Markierung:', event.get('label'))
        elif kind == 'A':
            if len(payload) % 2:
                raise ProtocolError('Ungerade PCM-Länge')
            if self.expected_sample is not None and (sample != self.expected_sample or abs(us-self.expected_us)>2):
                raise ProtocolError('Abtastlücke: Messung wiederholen')
            values = struct.unpack('<' + 'h' * (len(payload)//2), payload)
            self.count += len(values)
            self.squares += sum(x*x for x in values)
            self.peak = max(self.peak, max(map(abs, values), default=0))
            self.expected_sample = sample + len(values)
            self.expected_us = us + len(values)*1000000//self.meta['rate']
            if time.monotonic()-self.last >= 1:
                self.report()

    def report(self):
        if self.count:
            peak = 20*math.log10(max(1, self.peak)/32768)
            rms = 20*math.log10(max(1, math.sqrt(self.squares/self.count))/32768)
            print(f'Spitze {peak:.1f} dBFS; Effektivwert {rms:.1f} dBFS; ' +
                  bestueckung(peak, self.meta['pga_db'], self.meta['attenuation_db']))
        self.last = time.monotonic()
        self.count = self.squares = self.peak = 0

    def disconnect(self, reason):
        self.report()
        print('Unterbrechung:', reason)
        self.meta = None
        self.seq = self.expected_sample = self.expected_us = None

    def close(self):
        self.report()
