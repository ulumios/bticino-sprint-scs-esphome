# Bauteilverfuegbarkeit Rev 4.0

Live abgefragt bei der JLCPCB-Teilesuche am **16.12.2026 23:38 +0100** (`tools/availability.py 5`). Bestand und Preis aendern sich laufend; vor der Bestellung erneut ausfuehren oder im JLC-Warenkorb ansehen.

- Teilearten: 47, davon 15 gebuehrenpflichtige Extended-Teile
- Bauteilkosten fuer 5 Platinen nach Staffelpreis: **23.21 $** (einschliesslich Verschnitt und Mindestmenge laut JLC-Datensatz)
- Lebenszyklus: Die JLC-Abfrage liefert keinen Abkuendigungsstatus. Er ist **nicht verifiziert**; als Anzeichen dient nur der aktuelle Bestand.
- Temperaturangaben laut JLC-Datensatz (Tj = Sperrschicht, Ta = Umgebung).

| Ref | Wert | MPN (JLC) | Hersteller | LCSC | Gehaeuse JLC | Footprint | Temperatur | Typ | Bestand | Bedarf 5 Pl. | berechnet inkl. Verschnitt | Stueckpreis $ | Alternative / Hinweis |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| J1 | KF350-3.5-2P | KF350-3.5-2P | Cixi Kefa Elec | C474892 | Plugin,P=3.5mm | KF350-3.5-2P | -40℃~+105℃ | Extended | 5847 | 5 | 6 | 0.1188 | kein passgleicher Ersatz gefunden; ersatzweise unbestueckt lassen und Klemme RM 3,5 mm selbst loeten |
| F1 | PTC 0.2A 33V | BSMD1206-020-33V | BHFUSE | C2977523 | 1206 | Fuse_1206_3216Metric | -40℃~+85℃ | Extended | 33299 | 5 | 9 | 0.0535 | C22446878 LUTE 1206L020/48NR (Bestand 34704) |
| D3 | SMF33CA | SMF33CA | hongjiacheng | C19077520 | SOD-123FL | D_SMF | -55℃~+150℃ | Preferred Extended | 223201 | 5 | 15 | 0.0295 | C523841 MDD(Microdiode Semiconductor) SMF33CA (Bestand 29344) |
| D1 | M7 | M7 | MDD(Microdiode Semiconductor) | C95872 | SMA(DO-214AC) | D_SMA | -55℃~+150℃ | Basic | 4332223 | 5 | 15 | 0.0101 | Normwert, viele gleichwertige Teile |
| U1 | LM317DCYR | LM317DCYR | UMW(Youtai Semiconductor Co., Ltd.) | C3014305 | SOT-223 | SOT-223-3_TabPin2 | 0℃~+125℃@(Tj) | Extended | 7366 | 5 | 5 | 0.1462 | C84244 Jiangsu Changjing Electronics Technology Co., Ltd. LM317 (Bestand 9247) |
| R1 | 10R | 0603WAF100JT5E | UNI-ROYAL(Uniroyal Elec) | C22859 | 0603 | R_0603_1608Metric | -55℃~+155℃ | Basic | 4803211 | 5 | 20 | 0.0013 | Normwert, viele gleichwertige Teile |
| R9,R17 | 15R | 0603WAF150JT5E | UNI-ROYAL(Uniroyal Elec) | C22810 | 0603 | R_0603_1608Metric | -55℃~+155℃ | Preferred Extended | 320652 | 10 | 20 | 0.0016 | Normwert, viele gleichwertige Teile |
| Q2 | AO3400A | AO3400A | Alpha & Omega Semicon | C20917 | SOT-23 | SOT-23 | -55℃~+150℃ | Basic | 1385464 | 5 | 9 | 0.0781 | C347475 UMW(Youtai Semiconductor Co., Ltd.) AO3400A (Bestand 718980) |
| R18 | 1M | 0603WAF1004T5E | UNI-ROYAL(Uniroyal Elec) | C22935 | 0603 | R_0603_1608Metric | -55℃~+155℃ | Basic | 5507578 | 5 | 20 | 0.0015 | Normwert, viele gleichwertige Teile |
| R19,R20,R22,R38 | 470k | 0402WGF4703TCE | UNI-ROYAL(Uniroyal Elec) | C25790 | 0402 | R_0402_1005Metric | -55℃~+155℃ | Preferred Extended | 829392 | 20 | 30 | 0.0012 | Normwert, viele gleichwertige Teile |
| Q3 | 2N7002 | 2N7002 | Jiangsu Changjing Electronics Technology Co., Ltd. | C8545 | SOT-23 | SOT-23 | nicht angegeben | Basic | 4845181 | 5 | 13 | 0.0151 | Normwert, viele gleichwertige Teile |
| R21,R12,R15,R34 | 100k | 0402WGF1003TCE | UNI-ROYAL(Uniroyal Elec) | C25741 | 0402 | R_0402_1005Metric | -55℃~+155℃ | Basic | 13504476 | 20 | 32 | 0.0009 | Normwert, viele gleichwertige Teile |
| Z1 | 1SMB5931BT3G | 1SMB5931BT3G | onsemi | C146740 | SMB | D_SMB | -65℃~+150℃ | Extended | 26065 | 5 | 5 | 0.3806 | C22387585 BORN 1SMB5931B (Bestand 6491) |
| C1,C2 | 470uF 35V | RVT1V471M1010 | Honor Elec | C3350 | SMD,D10xL10.2mm | CP_Elec_10x10 | -55℃~+105℃ | Extended | 111269 | 10 | 11 | 0.1141 | C2836436 KNSCHA RVT470UF35V67RV0056 (Bestand 97274) |
| R23 | 33k | 0402WGF3302TCE | UNI-ROYAL(Uniroyal Elec) | C25779 | 0402 | R_0402_1005Metric | -55℃~+155℃ | Basic | 1689981 | 5 | 20 | 0.0031 | Normwert, viele gleichwertige Teile |
| C11,C5,C10,C29,C14 | 100nF 16V | CL05B104KO5NNNC | Samsung Electro-Mechanics | C1525 | 0402 | C_0402_1005Metric | nicht angegeben | Basic | 31625527 | 25 | 40 | 0.0021 | Normwert, viele gleichwertige Teile |
| C3 | 10uF 50V | CL31A106KBHNNNE | Samsung Electro-Mechanics | C13585 | 1206 | C_1206_3216Metric | nicht angegeben | Basic | 3579289 | 5 | 9 | 0.0634 | Normwert, viele gleichwertige Teile |
| C4,C6,C30 | 100nF 50V | CC0603KRX7R9BB104 | YAGEO | C14663 | 0603 | C_0603_1608Metric | nicht angegeben | Basic | 32712301 | 15 | 30 | 0.0044 | Normwert, viele gleichwertige Teile |
| U2 | TPS54202DDCR | TPS54202DDCR | Texas Instruments | C191884 | SOT-23-6 | TSOT-23-6 | -40℃~+125℃@(TJ) | Extended | 116794 | 5 | 6 | 0.1692 | C2070672 Texas Instruments TPS54202DDCT (Bestand 126); Ersatz elektrisch gleich, andere Verpackungsgroesse |
| R13,R2,R8,R28,R29,R35,R36 | 10k | 0402WGF1002TCE | UNI-ROYAL(Uniroyal Elec) | C25744 | 0402 | R_0402_1005Metric | -55℃~+155℃ | Basic | 32308015 | 35 | 50 | 0.0009 | Normwert, viele gleichwertige Teile |
| R14,R5 | 68k | 0402WGF6802TCE | UNI-ROYAL(Uniroyal Elec) | C36871 | 0402 | R_0402_1005Metric | -55℃~+155℃ | Preferred Extended | 853771 | 10 | 20 | 0.0012 | Normwert, viele gleichwertige Teile |
| L1 | 15uH | FNR4020S150MT | cjiang (Changjiang Microelectronics Tech) | C167837 | SMD,4x4mm | L_Changjiang_FNR4020S | nicht angegeben | Extended | 2508 | 5 | 9 | 0.0545 | C36407 Sunlord SWPA4020S150MT (Bestand 3872) |
| R16 | 22k | 0402WGF2202TCE | UNI-ROYAL(Uniroyal Elec) | C25768 | 0402 | R_0402_1005Metric | -55℃~+155℃ | Basic | 1914080 | 5 | 20 | 0.0010 | Normwert, viele gleichwertige Teile |
| C12 | 56pF 50V | CL10C560JB8NNNC | Samsung Electro-Mechanics | C39148 | 0603 | C_0603_1608Metric | nicht angegeben | Preferred Extended | 28677 | 5 | 20 | 0.0255 | Normwert, viele gleichwertige Teile |
| C7,C8,C9,C26 | 22uF 25V | CL21A226MAQNNNE | Samsung Electro-Mechanics | C45783 | 0805 | C_0805_2012Metric | nicht angegeben | Basic | 3746828 | 20 | 24 | 0.0738 | Normwert, viele gleichwertige Teile |
| U3 | LM393DR2G | LM393DR2G | onsemi | C7955 | SOIC-8 | SOIC-8_3.9x4.9mm_P1.27mm | 0℃~+70℃ | Basic | 200022 | 5 | 6 | 0.0571 | C67470 Texas Instruments LM393DR (Bestand 203456) |
| R3 | 100k | 0603WAF1003T5E | UNI-ROYAL(Uniroyal Elec) | C25803 | 0603 | R_0603_1608Metric | -55℃~+155℃ | Basic | 17576703 | 5 | 20 | 0.0020 | Normwert, viele gleichwertige Teile |
| R4,R30,R31 | 4.7k | 0402WGF4701TCE | UNI-ROYAL(Uniroyal Elec) | C25900 | 0402 | R_0402_1005Metric | -55℃~+155℃ | Basic | 16032060 | 15 | 25 | 0.0012 | Normwert, viele gleichwertige Teile |
| R6,R25 | 1M | 0402WGF1004TCE | UNI-ROYAL(Uniroyal Elec) | C26083 | 0402 | R_0402_1005Metric | -55℃~+155℃ | Basic | 2931537 | 10 | 25 | 0.0010 | Normwert, viele gleichwertige Teile |
| R7 | 330R | 0402WGF3300TCE | UNI-ROYAL(Uniroyal Elec) | C25104 | 0402 | R_0402_1005Metric | -55℃~+155℃ | Basic | 2365300 | 5 | 20 | 0.0010 | Normwert, viele gleichwertige Teile |
| D2,D4,D5 | 1N4148W | 1N4148W | ST(Semtech) | C81598 | SOD-123 | D_SOD-123 | nicht angegeben | Basic | 3051945 | 15 | 29 | 0.0123 | Normwert, viele gleichwertige Teile |
| Q1 | BC817-40 | BC817-40,215 | Nexperia | C52801 | SOT-23 | SOT-23 | -65℃~+150℃ | Extended | 299191 | 5 | 15 | 0.0149 | C20069155 hongjiacheng BC817-40 (Bestand 231577) |
| R10 | 270R 1W | 25121WJ0271T4E | UNI-ROYAL(Uniroyal Elec) | C25477 | 2512 | R_2512_6332Metric | -55℃~+155℃ | Extended | 6804 | 5 | 13 | 0.0287 | C3000712 FOJAN FRC2512J271TS (Bestand 52642) |
| R39 | 330k | 0402WGF3303TCE | UNI-ROYAL(Uniroyal Elec) | C25778 | 0402 | R_0402_1005Metric | -55℃~+155℃ | Preferred Extended | 559461 | 5 | 20 | 0.0013 | Normwert, viele gleichwertige Teile |
| R24 | 47k | 0603WAF4702T5E | UNI-ROYAL(Uniroyal Elec) | C25819 | 0603 | R_0603_1608Metric | -55℃~+155℃ | Basic | 3651280 | 5 | 20 | 0.0033 | Normwert, viele gleichwertige Teile |
| R26 | 470R | 0402WGF4700TCE | UNI-ROYAL(Uniroyal Elec) | C25117 | 0402 | R_0402_1005Metric | -55℃~+155℃ | Basic | 2154461 | 5 | 20 | 0.0009 | Normwert, viele gleichwertige Teile |
| D6,D7 | BAT54S | BAT54SLT1G | onsemi | C19726 | SOT-23 | SOT-23 | -55℃~+150℃ | Extended | 154507 | 10 | 15 | 0.0156 | C47546 Nexperia BAT54S,215 (Bestand 452620) |
| U5 | MCP6004T-I/ST | MCP6004T-I/ST | Microchip Tech | C50282 | TSSOP-14 | TSSOP-14_4.4x5mm_P0.65mm | -40℃~+125℃ | Extended | 4121 | 5 | 5 | 0.5490 | C2058050 Texas Instruments TLV9004IPWR (Bestand 5157); Ersatz TLV9004IPWR: gleiche Pinbelegung laut Bauform TSSOP-14, vor Einsatz Datenblatt pruefen |
| C13,C16,C17,C18,C19,C20,C23,C24,C25,C27 | 1uF 25V | CL05A105KA5NQNC | Samsung Electro-Mechanics | C52923 | 0402 | C_0402_1005Metric | nicht angegeben | Basic | 11401237 | 50 | 62 | 0.0047 | Normwert, viele gleichwertige Teile |
| R27 | 2.2k | 0402WGF2201TCE | UNI-ROYAL(Uniroyal Elec) | C25879 | 0402 | R_0402_1005Metric | -55℃~+155℃ | Basic | 4393238 | 5 | 20 | 0.0010 | Normwert, viele gleichwertige Teile |
| C15 | 10nF 50V | CL05B103KB5NNNC | Samsung Electro-Mechanics | C15195 | 0402 | C_0402_1005Metric | nicht angegeben | Basic | 5153468 | 5 | 20 | 0.0032 | Normwert, viele gleichwertige Teile |
| U4 | ES8311 | ES8311 | Everest-semi(Everest Semiconductor) | C962342 | QFN-20-EP(3x3) | QFN-20-1EP_3x3mm_P0.4mm_EP1.65x1.65mm | -40℃~+105℃ | Extended | 78646 | 5 | 5 | 0.5523 | kein pingleicher Ersatz bekannt; Codec und Firmware gehoeren zusammen |
| R37 | 10R | 0402WGF100JTCE | UNI-ROYAL(Uniroyal Elec) | C25077 | 0402 | R_0402_1005Metric | -55℃~+155℃ | Basic | 1963048 | 5 | 20 | 0.0009 | Normwert, viele gleichwertige Teile |
| C21,C22 | 1uF 100V | CC1206KKX7R0BB105 | YAGEO | C70463 | 1206 | C_1206_3216Metric | nicht angegeben | Extended | 132237 | 10 | 14 | 0.0810 | C282823 CCTC TCC1206X7R105K101HT (Bestand 61129) |
| R32,R33 | 4.7k | 0603WAF4701T5E | UNI-ROYAL(Uniroyal Elec) | C23162 | 0603 | R_0603_1608Metric | -55℃~+155℃ | Basic | 17034445 | 10 | 20 | 0.0016 | Normwert, viele gleichwertige Teile |
| JL1,JL2,JR1 | 1x7 2.54mm H5.0 | HC-PM254-5.0H-1x7PZ | Hong Cheng | C27985232 | Plugin,P=2.54mm | PinSocket_1x07_P2.54mm_Vertical | -40℃~+105℃ | Extended | 13521 | 15 | 15 | 0.1507 | C56272282 FG FG-PM2.54-1-7P-H5.0 (Bestand 698); unbestueckt lassen, wenn das ESP-Modul direkt eingeloetet wird |
| JR2 | 1x6 2.54mm H5.0 | HC-PM254-5.0H-1x6PZ | Hong Cheng | C27985231 | Plugin,P=2.54mm | PinSocket_1x06_P2.54mm_Vertical | -40℃~+105℃ | Extended | 14400 | 5 | 5 | 0.1346 | C56272281 FG FG-PM2.54-1-6P-H5.0 (Bestand 76); wie C27985232 |
