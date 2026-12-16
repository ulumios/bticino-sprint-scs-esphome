# Board, assembly and fabrication

[Project](../README.md) · [Deutsch](pcb.de.md) · [Debugging](debugging.md)

## Read before ordering

> This page describes board **v2**. The newer design with audio, self-diagnosis and protection is [Rev 4.0](pcb-rev4.md).

The files are board **v2** (silkscreen “Sprint SCS v2”), the flat variant with a soldered ESP32. It fixes the via-in-SMD-pad defect of v1 ([open item #11](debugging.md)); the basic circuit was proven on v1 on the bus (reception, door release, call detection, bus-only power).

Note: the v2 additions — switchable supply current (GPIO25) and buffer-voltage measurement (GPIO34) — are simulated but not yet measured on the bus, and are not yet active in the firmware.

**Check Z1 before ordering:** Z1 is an 18 V / 3 W Zener in an SMB package (1SMB5931BT3G, LCSC C146740). The JLC parts list wrongly states 550 mW for C146740; the manufacturer's datasheet gives 3 W. Verify this before ordering.

Revision names: the earlier board (silkscreen “Sprint SCS v1”, called **v4** in the build notes) is replaced in this repository by **v2**. Phase 2 was confirmed on the bus with v1, which worked despite its via-in-pad defect.

Checks for v2: KiCad DRC (KiCad 10) with 0 errors and 0 unconnected pads; `via_check.py` with 0 overlaps (v1: 13); `check_rotation.py` with all types OK; `simulate.py` with start after 0.34 s and no shut-downs in the load profiles. Gerber/BOM/CPL in `pcb/jlcpcb/` and the renders in `pcb/render/` were regenerated from v2 (one consistent generation).

## What is included?

| File / directory | Purpose |
|---|---|
| [sprint-scs.kicad_pro](../pcb/sprint-scs.kicad_pro), [sprint-scs.kicad_pcb](../pcb/sprint-scs.kicad_pcb) | KiCad project and routed board; no schematic was supplied |
| [gen_pcb.py](../pcb/gen_pcb.py) | Places and routes the board, fills ground zones; blocks via positions at all pads |
| [via_check.py](../pcb/via_check.py) | Via/SMD-pad overlap check; aborts `gen_pcb.py` and `export_jlc.py` on a hit |
| [export_jlc.py](../pcb/export_jlc.py) | Revision checks, zone refill, DRC, Gerbers, drill, BOM and CPL |
| [check_rotation.py](../pcb/check_rotation.py) | Fits downloaded EasyEDA pad geometry to KiCad footprints |
| [simulate.py](../pcb/simulate.py) | Behavioural RX, supply and TX calculations |
| [jlcpcb/](../pcb/jlcpcb/) | Unpacked Gerber/drill/job files, component list and placement list |
| [render/](../pcb/render/) | Existing top/bottom SVGs and three PNG views |
| [lib/Sprint.pretty/](../pcb/lib/Sprint.pretty/) | KF350 screw-terminal footprint, own drawing from the manufacturer's datasheet |
| [ausrichtung.md](../pcb/ausrichtung.md) | Orientation report, re-run for v2 (all types OK) |

The exporter can create a Gerber ZIP locally; the checked-in files are unpacked. Keep all fabrication outputs from one board generation and do not mix a new BOM with old Gerbers or placement data.

## Mechanical fit and pins

- Carrier PCB: **41 × 52 mm**, two copper layers. Antenna keep-out under the ESP module. Silkscreen note next to the ESP: “USB only without bus / or isolated”.
- Housing compartment measured in the test installation: **45 × 70 × 15 mm**. Confirm your enclosure dimensions.
- ESP32: classic Joy-IT NodeMCU ESP32 USB-C, 2 × 15 pins, 2.54 mm pitch, **25.4 mm row spacing**. Check physical fit and labelled pins; other DevKit variants can differ.
- USB-C faces the top edge; antenna faces the bottom. Tall parts are on the side strip.
- J1 is a 3.5 mm, two-pole screw terminal (pads coincide with LCSC C474892; pitch 3.5 mm, drill 1.1 mm, pad 2.2 mm) with wire entry towards the top edge. In the top view with USB up: **left BUS+ = pad 2**, **right BUS− = pad 1**. Confirm against the silkscreen and board nets before wiring.
- Supply the ESP at **3V3** and GND; **VIN remains free**. Never apply the bus voltage to an ESP pin.

On the intended ESP32, viewed from the component side with USB-C up:

| Left row, top to bottom | Right row, top to bottom |
|---|---|
| 3V3 | VIN |
| GND | GND |
| D15 | D13 |
| D2 | D12 |
| D4 | D14 |
| RX2 | **D27 (TX)** |
| TX2 | **D26 (RX)** |
| D5 | D25 (supply-current switch, v2) |
| D18 | D33 |
| D19 | D32 |
| D21 | D35 |
| RX0 | D34 (Phase 1 ADC; buffer voltage on v2) |
| TX0 | VN |
| D22 | VP |
| D23 | EN |

Use the printed GPIO names as the final check. The perfboard ADC drawing can use a different viewing direction.

## Assembly checks

The Joy-IT ESP32 module comes with pin headers already soldered on: in that case have JL/JR left unpopulated and solder the module in directly. The male 1 × 15 headers in the order files only suit a module with open solder holes. Standard 8.5 mm socket strips do not fit the documented height budget. Terminal and headers are through-hole parts; the recorded assembly process was **Standard PCBA**. R11 is an optional unpopulated parallel TX resistor; do not populate it casually. JP1 belongs to the ESP supply link; check its intended bridged state and 3V3 continuity before power-up.

Inspect all polarised parts and the U2 feedback/enable network under magnification; check the new Z1 (SMB) with its copper areas and thermal vias. Check for shorts and correct supply voltage before fitting the ESP. Never attach earthed USB equipment while the bus is connected (see the silkscreen note). Begin with transmit inhibited and observe the bus before testing TX.

## Current circuit versus the old perfboard

| Function | Current generator / supplied board values |
|---|---|
| Input protection / current | M7, LM317; R1 30 Ω + R17 15 Ω in series, Q2 (AO3400A) bridges R17; Q3 (2N7002) on GPIO25 (D25) with R21 100 kΩ pull-down. GPIO25 LOW / high-impedance (also while booting) = full ≈ 41.6 mA; HIGH = economy ≈ 27.8 mA. Simulated; not yet active in the firmware |
| Buffer / clamp | 2 × 470 µF / 35 V, Z1 18 V / 3 W Zener (SMB, C146740) with copper areas and thermal vias |
| Buffer-voltage measurement | R22 470 kΩ / R23 33 kΩ, C11 100 nF on GPIO34 (D34); divider factor 15.2424; ESPHome `attenuation: 6db`, `multiply: 15.2424`. Not yet active in the firmware |
| Buck | TPS54202DDCR, 15 µH; FB 100 kΩ / 22 kΩ ≈ 3.305 V |
| Enable network | 100 kΩ / 10 kΩ / 68 kΩ, positive feedback for start-up hysteresis |
| RX | LM393, 10 kΩ pull-up; 100 kΩ / 4.7 kΩ divider, 68 kΩ / 1 MΩ / 22 µF threshold |
| TX | BC817-40, 270 Ω / 1 W collector resistor, 330 Ω + 100 nF base drive, 10 kΩ return, 1N4148W clamp |
| Header substitution | C2932704 → C124373; verify geometry and CPL again |

The HTML perfboard guides use earlier parts such as LM317L, a 47.5 Ω setting resistor, R-78E3.3 and BC337. Keep those instructions with that build. They do not form the current PCB BOM.

## Tooling and repeatable exports

The scripts expect **KiCad 10**, its `pcbnew` Python module, standard footprint libraries and NumPy. `check_rotation.py` additionally uses `curl` to download public footprints into a local cache; no cache is distributed. `simulate.py` needs NumPy and the raw capture in `messung/`. The capture format and filename are kept unchanged for this reason.

Run the following with the Python interpreter provided by your KiCad installation, from the repository root:

```text
<KiCad-Python> pcb/gen_pcb.py
<KiCad-Python> pcb/simulate.py
<KiCad-Python> pcb/check_rotation.py
<KiCad-Python> pcb/export_jlc.py
```

`gen_pcb.py` **overwrites the board**. The exporter refills/saves it, checks expected component values and pin nets, then runs DRC before replacing `pcb/jlcpcb/`. It currently locates `kicad-cli.exe` beside Python, and the footprint scripts derive the library path from that interpreter's location. These are installation assumptions, especially on non-Windows systems. The generator was not ported or repaired for this publication.

The generator blocks via positions at all pads, and `pcb/via_check.py` aborts `gen_pcb.py` and `export_jlc.py` on any via/SMD-pad overlap. Check the manufacturer's preview (rotations, polarity) before ordering, and keep source board, BOM, CPL, Gerbers and renders on one revision.

Hardware is under [CERN-OHL-P-2.0](../pcb/LICENSE), with third-party exceptions documented in [THIRD_PARTY.md](../THIRD_PARTY.md). The Python scripts are MIT software. The KF350 terminal footprint is an own drawing from the manufacturer's datasheet.
