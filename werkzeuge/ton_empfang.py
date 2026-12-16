#!/usr/bin/env python3
"""Empfang ohne Zusatzpakete. Exit: 0=normal/Strg-C, 1=IO/Netz, 2=Argumente, 3=Protokoll."""
import argparse
import datetime
import json
from pathlib import Path
import socket
import sys
import time
import wave

from ton_format import HEADER, ProtocolError, json_payload, parse_header, validate_metadata


class Finished(Exception):
    pass


class Recorder:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=False)
        self.events = (self.directory / 'ereignisse.jsonl').open('x', encoding='utf-8')
        self.wav = None
        self.meta = None
        self.part = 0
        self.frames = 0
        self.expected_sample = None
        self.last_seq = None
        self.expected_us = None
        self.connection = 0

    def log(self, obj):
        self.events.write(json.dumps(obj, ensure_ascii=False) + '\n')
        self.events.flush()

    def finish_part(self):
        if self.wav:
            self.wav.close()  # Patch RIFF lengths even on Ctrl-C or disconnect.
            self.wav = None
            self.meta['frames'] = self.frames
            path = self.directory / f'ton-{self.part:04d}.json'
            temporary = path.with_suffix('.json.tmp')
            with temporary.open('x', encoding='utf-8') as f:
                json.dump(self.meta, f, ensure_ascii=False, indent=2)
            temporary.replace(path)

    def disconnect(self, reason):
        self.finish_part()
        self.log({'kind': 'disconnect', 'connection': self.connection, 'reason': reason,
                  'session': self.meta.get('session') if self.meta else None,
                  'us': self.expected_us or 0, 'time_quality': 'last_audio_boundary'})
        self.meta = None
        self.last_seq = None
        self.expected_sample = self.expected_us = None

    def accept(self, kind, seq, us, sample, payload):
        if self.last_seq is not None and seq != self.last_seq + 1:
            raise ProtocolError('Lücke in der TCP-Rahmenfolge')
        self.last_seq = seq
        if kind == 'H':
            if self.meta is not None or seq != 0:
                raise ProtocolError('Kopf nicht am Verbindungsanfang')
            self.meta = validate_metadata(json_payload(payload))
            if self.meta['encoding'] == 's16le_codec':
                raise ProtocolError('v3 speichert keinen Ton: --nur-pegel verwenden')
            self.connection += 1
            self.meta['connection'] = self.connection
            self.log({**self.meta, 'us': us})
            return
        if self.meta is None:
            raise ProtocolError('Audio/Ereignis ohne Kopf')
        if kind == 'E':
            obj = json_payload(payload)
            # Sender cannot overwrite receiver-assigned connection/time.
            self.log({**obj, 'us': us, 'session': self.meta['session'], 'connection': self.connection})
            return
        if kind != 'A':
            raise ProtocolError('Unbekannter Rahmen')
        if self.expected_sample is not None and (
            sample != self.expected_sample or abs(us - self.expected_us) > 2
        ):
            self.log({'kind': 'gap', 'us': us, 'expected_sample': self.expected_sample,
                      'sample': sample, 'missing_samples': sample - self.expected_sample,
                      'session': self.meta['session'], 'connection': self.connection})
            self.finish_part()  # Separate WAV: no fabricated silence or compressed time.
        if self.wav is None:
            self.part += 1
            self.frames = 0
            self.meta = {**self.meta, 'first_us': us, 'first_sample': sample,
                         'wav': f'ton-{self.part:04d}.wav', 'pcm_scale': 'ADC counts * 8; signed 16-bit; DC retained',
                         'bus_volts': 'interpolate adc_lut_uv at PCM/8; multiply 1e-6 * divider_ratio'}
            self.wav = wave.open(str(self.directory / self.meta['wav']), 'wb')
            self.wav.setparams((1, 2, self.meta['rate'], 0, 'NONE', 'not compressed'))
        self.wav.writeframesraw(payload)
        n = len(payload) // 2
        self.frames += n
        self.expected_sample = sample + n
        self.expected_us = us + n * 1000000 // self.meta['rate']

    def close(self):
        self.finish_part()
        self.events.close()


def recv_exact(sock, size, deadline):
    data = bytearray()
    while len(data) < size:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise Finished()
        sock.settimeout(min(2, remaining))
        try:
            part = sock.recv(size - len(data))
        except socket.timeout:
            if time.monotonic() >= deadline:
                raise Finished()
            raise OSError('Kein Datenempfang seit 2 Sekunden')
        if not part:
            raise EOFError('Verbindung beendet')
        data.extend(part)
    return bytes(data)


def receive(host, port, recorder, duration, reconnect, retry_delay):
    deadline = time.monotonic() + duration
    successes = 0
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((host, port), timeout=min(3, max(0.01, deadline-time.monotonic()))) as sock:
                print(f'Verbunden, Aufnahme nach {recorder.directory}', file=sys.stderr)
                while True:
                    kind, size, seq, us, sample = parse_header(recv_exact(sock, HEADER.size, deadline))
                    payload = recv_exact(sock, size, deadline)
                    recorder.accept(kind, seq, us, sample, payload)
                    if kind == 'A':
                        successes += 1
        except Finished:
            break
        except ProtocolError:
            raise
        except (OSError, EOFError) as exc:
            recorder.disconnect(str(exc))
            print(f'Empfang unterbrochen: {exc}', file=sys.stderr)
            if not reconnect:
                return 1
            time.sleep(min(retry_delay, max(0, deadline-time.monotonic())))
    return 0 if successes else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('host', help='ESP-Adresse bzw. ausdrücklich freigegebene Weiterleitung')
    parser.add_argument('--port', type=int, default=7070)
    parser.add_argument('--nur-pegel', action='store_true', help='v3: ausschließlich Pegel im RAM auswerten, keine Dateien')
    parser.add_argument('--ausgabe', type=Path, default=None, help='Neuer Ordner; vorhandene Ordner werden nicht überschrieben')
    parser.add_argument('--dauer', type=float, default=540, help='Gesamtdauer einschließlich Verbindungsversuchen in Sekunden (Standard 540)')
    parser.add_argument('--ohne-wiederverbindung', action='store_true')
    parser.add_argument('--retry', type=float, default=2, help='Wartezeit vor neuer Verbindung')
    args = parser.parse_args(argv)
    if not (1 <= args.port <= 65535) or not (0 < args.dauer <= 86400) or not (0.05 <= args.retry <= 60):
        parser.error('Port, Dauer oder Wartezeit außerhalb des gültigen Bereichs')
    directory = args.ausgabe or Path('tonmessung-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    recorder = None
    try:
        if args.nur_pegel:
            from ton_pegel import PegelMonitor
            recorder = PegelMonitor()
        else:
            recorder = Recorder(directory)
        return receive(args.host, args.port, recorder, args.dauer, not args.ohne_wiederverbindung, args.retry)
    except KeyboardInterrupt:
        return 0
    except ProtocolError as exc:
        print(f'Protokollfehler: {exc}', file=sys.stderr)
        return 3
    except (OSError, ValueError) as exc:
        print(f'Fehler: {exc}', file=sys.stderr)
        return 1
    finally:
        if recorder:
            recorder.close()


if __name__ == '__main__':
    sys.exit(main())
