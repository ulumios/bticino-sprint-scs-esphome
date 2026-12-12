# Bauteil-Ausrichtung für JLCPCB (geprüft 2026-11-18, Platine v2 erneut 2026-12-12)

Erzeugt mit `pcb/check_rotation.py`: Pad-Geometrie der echten JLC/EasyEDA-Footprints der bestellten LCSC-Teile gegen die KiCad-Footprints gelegt; nötige Drehkorrektur mit `ROT_FIX` in `export_jlc.py` verglichen. Stand v2: alle Typen OK (Exit 0), `ROT_FIX` unverändert.

```
OK   C1,C2        C3350     CP_Elec_10x10                          JLC 'CAP-SMD_BD10.0-L10.3-W10.3-FD': noetig   0, CPL   0, Passfehler 0.50 mm
OK   C3           C13585    C_1206_3216Metric                      JLC 'C1206': noetig   0, CPL   0, Passfehler 0.12 mm
OK   C4,C6,C5,C10,C11 C14663    C_0603_1608Metric                      JLC 'C0603': noetig   0, CPL   0, Passfehler 0.07 mm
OK   C7,C8,C9     C45783    C_0805_2012Metric                      JLC 'C0805': noetig   0, CPL   0, Passfehler 0.05 mm
OK   D1           C95872    D_SMA                                  JLC 'SMA_L4.3-W2.6-LS5.2-RD': noetig   0, CPL   0, Passfehler 0.20 mm
OK   D2           C81598    D_SOD-123                              JLC 'SOD-123F_L2.7-W1.6-LS3.8-RD': noetig   0, CPL   0, Passfehler 0.08 mm
OK   J1           C474892   KF350-3.5-2P                           JLC 'CONN-TH_P3.50_KF350-3.5-2P': noetig   0, CPL   0, Passfehler 0.00 mm
OK   JL,JR        C124373   PinHeader_1x15_P2.54mm_Vertical        JLC 'HDR-TH_15P-P2.54-V-M': noetig 270, CPL 270, Passfehler 0.00 mm
OK   L1           C167837   L_Changjiang_FNR4020S                  JLC 'IND-SMD_L4.0-W4.0_FNR40XXS': noetig   0, CPL   0, Passfehler 0.00 mm
OK   Q1           C52801    SOT-23                                 JLC 'SOT-23-3_L2.9-W1.6-P1.90-LS2.8-BR': noetig 180, CPL 180, Passfehler 0.40 mm
OK   Q2           C20917    SOT-23                                 JLC 'SOT-23-3_L2.9-W1.3-P1.90-LS2.4-BR': noetig 180, CPL 180, Passfehler 0.08 mm
OK   Q3           C8545     SOT-23                                 JLC 'SOT-23-3_L2.9-W1.3-P1.90-LS2.4-BR': noetig 180, CPL 180, Passfehler 0.08 mm
OK   R1           C25373    R_1206_3216Metric                      JLC 'R1206': noetig   0, CPL   0, Passfehler 0.02 mm
OK   R10          C25477    R_2512_6332Metric                      JLC 'R2512': noetig   0, CPL   0, Passfehler 0.10 mm
OK   R12,R15,R3,R21 C25803    R_0603_1608Metric                      JLC 'R0603': noetig   0, CPL   0, Passfehler 0.07 mm
OK   R13,R2,R8    C25804    R_0603_1608Metric                      JLC 'R0603': noetig   0, CPL   0, Passfehler 0.07 mm
OK   R14,R5       C23231    R_0603_1608Metric                      JLC 'R0603': noetig   0, CPL   0, Passfehler 0.07 mm
OK   R16          C31850    R_0603_1608Metric                      JLC 'R0603': noetig   0, CPL   0, Passfehler 0.07 mm
OK   R17          C22810    R_0603_1608Metric                      JLC 'R0603': noetig   0, CPL   0, Passfehler 0.07 mm
OK   R19,R22      C23178    R_0603_1608Metric                      JLC 'R0603': noetig   0, CPL   0, Passfehler 0.07 mm
OK   R20          C23137    R_0603_1608Metric                      JLC 'R0603': noetig   0, CPL   0, Passfehler 0.07 mm
OK   R23          C4216     R_0603_1608Metric                      JLC 'R0603': noetig   0, CPL   0, Passfehler 0.07 mm
OK   R4           C23162    R_0603_1608Metric                      JLC 'R0603': noetig   0, CPL   0, Passfehler 0.07 mm
OK   R6,R18       C22935    R_0603_1608Metric                      JLC 'R0603': noetig   0, CPL   0, Passfehler 0.07 mm
OK   R7           C23138    R_0603_1608Metric                      JLC 'R0603': noetig   0, CPL   0, Passfehler 0.07 mm
OK   U1           C3014305  SOT-223-3_TabPin2                      JLC 'SOT-223-3_L6.5-W3.4-P2.30-LS7.0-BR': noetig 180, CPL 180, Passfehler 2.10 mm
OK   U2           C191884   TSOT-23-6                              JLC 'SOT-23-6_L2.9-W1.6-P0.95-LS2.8-BL': noetig 270, CPL 270, Passfehler 0.01 mm
OK   U3           C7955     SOIC-8_3.9x4.9mm_P1.27mm               JLC 'SOIC-8_L5.0-W4.0-P1.27-LS6.0-BL': noetig 270, CPL 270, Passfehler 0.23 mm
OK   Z1           C146740   D_SMB                                  JLC 'SMB_L4.6-W3.6-LS5.3-RD': noetig   0, CPL   0, Passfehler 0.21 mm
```

Soll-Lage in der JLC-Vorschau (Draufsicht, USB oben): U1 Kühlfahne rechts; U2/U3 Pin-1-Punkt wie im KiCad-Render; Q1 einzelner Pin rechts; Q2 einzelner Pin (Drain) unten, Q3 einzelner Pin (Drain) oben; D1, Z1 Ring links; D2 Ring unten; C1/C2 Plus unten; J1 Kabeleinführung zur oberen Kante.
J1 (v2): eigener Footprint nach Datenblatt, Pads an denselben Stellen wie beim JLC-Footprint (Passfehler 0,00 mm), Bohrung 1,1 mm.
