"""SCT1 wire format and ADC conversion (Python standard library only)."""
import json
import math
import struct

HEADER = struct.Struct('<4scBHIIQQ')
MAX_PAYLOAD = 16384


class ProtocolError(ValueError):
    pass


def pack_frame(kind, payload, seq=0, us=0, sample=0):
    return HEADER.pack(b'SCT1', kind.encode('ascii'), 1, 0, len(payload), seq, us, sample) + payload


def parse_header(data):
    magic, kind, version, flags, size, seq, us, sample = HEADER.unpack(data)
    if magic != b'SCT1' or version != 1 or flags or kind not in (b'H', b'A', b'E') or size > MAX_PAYLOAD:
        raise ProtocolError('Ungültiger SCT1-Kopf')
    if kind == b'A' and (not size or size % 2):
        raise ProtocolError('Ungültige Audio-Länge')
    return kind.decode('ascii'), size, seq, us, sample


def validate_metadata(meta):
    if meta.get('encoding') == 's16le_codec':
        try:
            valid = (isinstance(meta['session'], str) and 1 <= len(meta['session']) <= 80
                     and meta['rate'] == 16000 and meta['codec'] == 'ES8311'
                     and type(meta['calibrated']) is bool and not meta['calibrated']
                     and math.isfinite(meta['pga_db']) and 0 <= meta['pga_db'] <= 30
                     and meta['pga_db'] % 3 == 0
                     and math.isfinite(meta['attenuation_db']) and 0 <= meta['attenuation_db'] <= 60)
        except (KeyError, TypeError, ValueError):
            valid = False
        if not valid:
            raise ProtocolError('Unvollständige Codec-Metadaten')
        return meta
    try:
        lut = meta['adc_lut_uv']
        valid = (isinstance(meta['session'], str) and 1 <= len(meta['session']) <= 80
                 and meta['rate'] in (8000, 16000) and meta['encoding'] == 's16le_adc_q3'
                 and isinstance(meta['divider_ratio'], (int, float))
                 and 1 <= meta['divider_ratio'] <= 100
                 and meta['adc_lut_step'] == 64 and len(lut) == 65
                 and all(isinstance(v, (int, float)) and math.isfinite(v) and 0 <= v <= 4000000 for v in lut)
                 and all(a <= b for a, b in zip(lut, lut[1:])))
    except (KeyError, TypeError, ValueError):
        valid = False
    if not valid:
        raise ProtocolError('Unvollständige oder unplausible ADC-Metadaten')
    return meta


def bus_volts(q3, meta):
    if meta.get('encoding') == 's16le_codec':
        raise ProtocolError('Codec nicht kalibriert: dBFS ist keine Busspannung')
    raw = max(0.0, min(4095.0, q3 / 8.0))
    i = min(63, int(raw // 64))
    lo = i * 64
    hi = min(4095, lo + 64)
    lut = meta['adc_lut_uv']
    uv = lut[i] + (lut[i + 1] - lut[i]) * (raw - lo) / (hi - lo)
    return uv * 1e-6 * meta['divider_ratio']


def json_payload(data):
    try:
        obj = json.loads(data)
    except (ValueError, UnicodeError) as exc:
        raise ProtocolError('Ungültiges JSON') from exc
    if not isinstance(obj, dict):
        raise ProtocolError('JSON-Objekt erwartet')
    return obj
