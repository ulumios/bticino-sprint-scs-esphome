"""v3: Metadaten, Übersteuerung und Empfang ohne Dateien."""
import contextlib
import io
import json
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ton_format import ProtocolError, bus_volts, validate_metadata
from ton_pegel import PegelMonitor, bestueckung


def metadata():
    return dict(session='v3-test', rate=16000, codec='ES8311', encoding='s16le_codec',
                calibrated=False, pga_db=0, attenuation_db=40.09)


class V3Test(unittest.TestCase):
    def test_metadata_keine_erfundene_spannung(self):
        meta = metadata()
        validate_metadata(meta)
        with self.assertRaises(ProtocolError):
            bus_volts(100, meta)
        for bad in [dict(calibrated=True), dict(pga_db=float('nan')), dict(pga_db=31), dict(rate=8000)]:
            with self.assertRaises(ProtocolError):
                validate_metadata({**meta, **bad})

    def test_clipping_ist_keine_pegelmessung(self):
        self.assertIn('erneut messen', bestueckung(-.1, 0, 40.09))
        self.assertIn('PGA=12 dB', bestueckung(-30, 0, 40.09))
        self.assertIn('R26=DNP', bestueckung(-80, 0, 40.09))

    def test_monitor_luecken_und_ruecksetzen(self):
        monitor = PegelMonitor()
        with contextlib.redirect_stdout(io.StringIO()):
            monitor.accept('H', 0, 0, 0, json.dumps(metadata()).encode())
            monitor.accept('A', 1, 1000000, 0, struct.pack('<256h', *([1000]*256)))
            self.assertEqual(monitor.count, 256)
            with self.assertRaises(ProtocolError):
                monitor.accept('A', 2, 1020000, 300, bytes(512))
            monitor.disconnect('Test')
        self.assertIsNone(monitor.meta)
        self.assertIsNone(monitor.expected_sample)


if __name__ == '__main__':
    unittest.main()
