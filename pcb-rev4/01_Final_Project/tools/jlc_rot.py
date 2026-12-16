"""Drehkorrektur KiCad -> JLCPCB-CPL, geprueft mit check_rotation.py (Footprint-Praefix -> Grad)."""
ROT_FIX = [("SOT-223", 180), ("TSOT-23", 270), ("SOT-23", 180), ("SOIC-", 270), ("TSSOP-", 270), ("QFN-20", 270), ("PinSocket_1x15", 270)]
def rot_fix(pkg):
    for pre, d in ROT_FIX:
        if pkg.startswith(pre): return d
    return 0
