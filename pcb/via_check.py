"""Pruefung "Via ueberlappt Pad" (task #11) fuer gen_pcb.py und export_jlc.py.

Jede Via muss zu jeder Pad-Flaeche (Bounding-Box des Pads, also konservativ) mindestens
MIN_GAP Abstand halten - fuer SMD-Pads aller Netze, auch des eigenen. THT-Pads werden genauso
geprueft (Bohrung im Pad ist nie gewollt). Rueckgabe: Liste lesbarer Fehlermeldungen.
"""
import math
import pcbnew

MIN_GAP = 0.1   # mm Kupferabstand Via-Rand -> Pad-Rand


def via_pad_conflicts(board, min_gap=MIN_GAP):
    pads = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            x1, y1 = pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY())
            pads.append((fp.GetReference(), p.GetNumber(), p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD,
                         x1, y1, x1 + pcbnew.ToMM(bb.GetWidth()), y1 + pcbnew.ToMM(bb.GetHeight())))
    errors = []
    for t in board.GetTracks():
        if t.GetClass() != "PCB_VIA":
            continue
        q = t.GetPosition(); vx, vy = pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)
        r = pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2
        for ref, num, smd, x1, y1, x2, y2 in pads:
            dx = max(x1 - vx, 0.0, vx - x2); dy = max(y1 - vy, 0.0, vy - y2)
            gap = math.hypot(dx, dy) - r
            if gap < min_gap - 1e-6:
                errors.append(f"Via {t.GetNetname()} bei ({vx:.2f}/{vy:.2f}) mm: {gap:.2f} mm zu "
                              f"{'SMD' if smd else 'THT'}-Pad {ref}.{num} (min. {min_gap} mm)")
    return errors
