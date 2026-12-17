# Board Rev 4.0: audio, self-diagnosis and protection

[Project](../README.md) · [Deutsch](pcb-rev4.de.md) · [Board v2](pcb.md)

![Board Rev 4.0](../pcb-rev4/04_Documentation/3D_schraeg.png)

> **Status: 16 December 2026 – designed and checked on the PC, not yet manufactured or tested on hardware.** The basic receive/transmit circuit was proven on the bus with board v1. Everything that is new in Rev 4.0 (protection, higher supply current, audio) has only been calculated.

## What is new compared with v2

| Area | v2 | Rev 4.0 |
|---|---|---|
| Layers | 2 | 4 (signal / GND / 3.3 V / signal), same 41 × 52 mm outline and pinout |
| Protection | series diode, Zener clamp | additionally fuse F1 and protection diodes D3–D5 against short circuit, overvoltage and swapped bus wires |
| Audio receive | – | ES8311 codec with a DC-blocked bus tap |
| Audio transmit | – | fitted, but **disconnected ex works** (solder jumper JP_TX open) |
| Self-diagnosis | buffer voltage (GPIO34) | additionally the 3.3 V rail (GPIO32) and a codec self-test |
| Supply current (GPIO25) | ≈ 41.6 / 27.8 mA | **≈ 50.0 / 31.3 mA** full / economy |
| ESP32 | soldered in | plugged into **low-profile sockets fitted by JLCPCB** |

The full schematic is included: [Schaltplan.pdf](../pcb-rev4/04_Documentation/Schaltplan.pdf).

## Check before ordering

- **JLCPCB fits every part, including the ESP32 sockets.** Nothing has to be ordered separately. A low-profile 15-pin socket is not available there, so each row consists of two pieces (Hong Cheng HC-PM254-5.0H, 5.0 mm high, 7 + 7 and 7 + 6 pins). D5, D33 and VIN, which the board does not use, have no contact.
- **Work left to do by hand:** pull the plastic spacer off the module, shorten its pins step by step until it rests on the sockets, and shorten the three unused pins so that they do not touch the board. The socket data sheet does not state the insertion depth.
- **Installation depth.** Calculated total height including about 1 mm of solder protrusion: about 13 mm with the module's plastic spacer removed, a little over 15 mm with it. The compartment of the test installation is **15 mm** deep. Not yet measured on real parts.
- **Codec U4** (QFN-20, 0.4 mm pitch) and the 0402 parts sit exactly at the limit of JLCPCB's Economic assembly. Whether it is accepted only shows in the order preview.
- All settings, the preview checklist and a cost estimate are in [Order_Settings.md](../pcb-rev4/06_Order_Ready/Order_Settings.md) (German). Order files: `Gerber.zip`, `BOM.csv` and `CPL.csv` in [pcb-rev4/06_Order_Ready](../pcb-rev4/06_Order_Ready/).

## Pins

| GPIO | Function |
|---|---|
| 26 / 27 | SCS receive / transmit |
| 25 | supply current, HIGH = economy |
| 34 | buffer voltage, factor 15.242 |
| 32 | 3.3 V rail, factor 2.4242 |
| 18 / 19 | codec I²C SCL / SDA |
| 17 / 16 | I²S BCLK / LRCK |
| 35 / 21 | audio from / to the codec |

## Firmware

| File | Use |
|---|---|
| [sprint-scs.yaml](../firmware/sprint-scs.yaml) | door release and bus monitoring without audio |
| [sprint-scs-v3-messung.yaml](../firmware/sprint-scs-v3-messung.yaml) | **start here for Rev 4.0:** additionally diagnosis and audio level measurement, no audio injection |
| [sprint-scs-v3-sprechen.yaml](../firmware/sprint-scs-v3-sprechen.yaml) | prepared talk path; only after measuring the bus level and closing JP_TX |

Details, TCP format and limits: [V3-AUDIO.md](../firmware/V3-AUDIO.md) (German). Answering or ending a call on the bus is **not** implemented, because no telegram for it has been confirmed. Nothing is recorded or stored. The audio port has no authentication or encryption: use it only in a trusted network. Recording other people's conversations is a criminal offence in many countries (in Germany § 201 StGB).

## Checks performed

| Check | Result |
|---|---|
| ERC / DRC including schematic parity (KiCad 10.0.8) | 0 / 0, no open connections |
| Netlist against the target circuit | 54 nets, 243 connections identical |
| Polarity and rotation of 86 parts; the four ESP32 sockets are covered by the order file check | 0 deviations |
| Finished order files, all four layers | 30 of 30 checks passed |
| Fault injection against that check | 14 of 14 planted faults detected |
| Supply, transmit, reverse polarity and audio model | passed |

**Not checked:** real hardware, heating, emissions, pulse depth and audio level on the bus, talk path, the JLCPCB preview, and an ESPHome build with exactly this snapshot. Remaining risks are listed in the [electrical analysis](../pcb-rev4/04_Documentation/Analyse_Elektrik.md) (German), for example about 1–1.3 W of continuous heat and a permanent 50 mA load on the bus supply.

## Regenerating

`tools/design.py` is the single source for parts and nets. Run with KiCad's Python in `pcb-rev4/01_Final_Project`:

```text
<KiCad-Python> tools/gen_sch.py          creates the project library and schematic, checks the netlist
<KiCad-Python> tools/gen_pcb.py          overwrites the board
<KiCad-Python> tools/check_rotation.py   downloads public EasyEDA footprints into a local cache
<KiCad-Python> tools/simulate.py
<KiCad-Python> tools/export.py
<KiCad-Python> tools/verify_output.py    needs the cache from check_rotation.py
```

Standard KiCad footprints are not redistributed here. Run `gen_sch.py` once after cloning; until then KiCad reports missing library footprints, although the board itself is complete.

Hardware: [CERN-OHL-P-2.0](../pcb/LICENSE). Python scripts: [MIT](../LICENSE).
