# Board, assembly and fabrication

[Project](../README.md) · [Deutsch](pcb.de.md) · [Debugging](debugging.md)

## Read before ordering

This is a **reference snapshot**, with an unresolved via-in-SMD-pad defect. Do not send it straight to production on the assumption that publication is a hardware approval. The next revision must implement the fixes described under [open item #11](debugging.md).

The source notes use several revision names: the supplied board's silkscreen says **“Sprint SCS v1”**, the build notes call the ordered design **v4**, and the next revision is called **v2** in the task list. These labels do not denote three independently validated public releases.

Some historical notes say that the TPS54202 replacement had not yet been generated. The supplied files disagree: both `sprint-scs.kicad_pcb` and `jlcpcb/sprint-scs-bom.csv` already contain TPS54202, the 15 µH inductor and the 22 kΩ feedback resistor; the BOM also lists C124373 headers. This establishes their contents, **not** a fresh DRC, correct routing, matching Gerbers, component rotation approval or a successful hardware test. No such checks were rerun in this publication environment.

## What is included?

| File / directory | Purpose |
|---|---|
| [sprint-scs.kicad_pro](../pcb/sprint-scs.kicad_pro), [sprint-scs.kicad_pcb](../pcb/sprint-scs.kicad_pcb) | KiCad project and routed board; no schematic was supplied |
| [gen_pcb.py](../pcb/gen_pcb.py) | Places and routes the board, fills ground zones |
| [export_jlc.py](../pcb/export_jlc.py) | Revision checks, zone refill, DRC, Gerbers, drill, BOM and CPL |
| [check_rotation.py](../pcb/check_rotation.py) | Fits downloaded EasyEDA pad geometry to KiCad footprints |
| [simulate.py](../pcb/simulate.py) | Behavioural RX, supply and TX calculations |
| [jlcpcb/](../pcb/jlcpcb/) | Unpacked Gerber/drill/job files, component list and placement list |
| [render/](../pcb/render/) | Existing top/bottom SVGs and three PNG views |
| [lib/Sprint.pretty/](../pcb/lib/Sprint.pretty/) | Local KF350 screw-terminal footprint |
| [ausrichtung.md](../pcb/ausrichtung.md) | Historical orientation report, before replacement-part approval |

The exporter can create a Gerber ZIP locally. The checked-in reference is unpacked, so it remains inspectable. Do not mix a newly generated BOM with old Gerbers or placement data. Keep all fabrication outputs from one reviewed board generation.

## Mechanical fit and pins

- Carrier PCB: **41 × 52 mm**, two copper layers. Antenna keep-out under the ESP module.
- Housing compartment measured in the test installation: **45 × 70 × 15 mm**. Confirm your enclosure dimensions.
- ESP32: classic Joy-IT NodeMCU ESP32 USB-C, 2 × 15 pins, 2.54 mm pitch, **25.4 mm row spacing**. Check physical fit and labelled pins; other DevKit variants can differ.
- USB-C faces the top edge; antenna faces the bottom. Tall parts are on the side strip.
- J1 is a 3.5 mm, two-pole screw terminal with wire entry towards the top edge. In the top view with USB up: **left BUS+ = pad 2**, **right BUS− = pad 1**. Confirm against the silkscreen and board nets before wiring.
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
| D5 | D25 |
| D18 | D33 |
| D19 | D32 |
| D21 | D35 |
| RX0 | D34 (Phase 1 ADC) |
| TX0 | VN |
| D22 | VP |
| D23 | EN |

Use the printed GPIO names as the final check. The perfboard ADC drawing can use a different viewing direction.

## Assembly checks

Use male 1 × 15 headers on the carrier and solder the ESP32's open holes over them. Socket strips do not fit the documented height budget. Terminal and headers are through-hole parts; the recorded assembly process was **Standard PCBA**. R11 is an optional unpopulated parallel TX resistor; do not populate it casually. JP1 belongs to the ESP supply link; check its intended bridged state and 3V3 continuity before power-up.

Inspect all polarised parts, the U2 feedback/enable network and solder around pad vias under magnification. Check for shorts and correct supply voltage before fitting the ESP. Never attach earthed USB equipment while the bus is connected. Begin with transmit inhibited and observe the bus before testing TX.

## Current circuit versus the old perfboard

| Function | Current generator / supplied board values |
|---|---|
| Input protection / current | M7, LM317, R1 30 Ω ≈ 41.7 mA |
| Buffer / clamp | 2 × 470 µF / 35 V, 18 V / 1 W Zener |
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

Complete the via exclusion and overlap check before generating a new production revision. Inspect DRC, analog layout, all CPL rotations/centres and the manufacturer's preview; regeneration alone does not establish safety. Record one consistent revision for source board, BOM, CPL, Gerbers and renders.

Hardware is under [CERN-OHL-P-2.0](../pcb/LICENSE), with third-party exceptions documented in [THIRD_PARTY.md](../THIRD_PARTY.md). The Python scripts are MIT software. The EasyEDA-derived terminal footprint's redistribution rights still need clarification before publication.
