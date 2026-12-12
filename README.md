**English** · [Deutsch](README.de.md)

# Sprint SCS

An ESP32 interface for the **BTicino Sprint two-wire SCS intercom**, connected to its two BUS terminals. It measures and decodes bus traffic and provides a door-release button through ESPHome and Home Assistant. The final interface board takes power from the bus; the earlier receive-only setup uses an isolated USB supply. This repository contains firmware, measurements, board sources and illustrated build guides.

![Sprint SCS interface PCB, without the ESP32 fitted](pcb/render/3d-iso.png)

*Render of board v2 (silkscreen “Sprint SCS v2”). See the [board notes](docs/pcb.md).*

> **Status: 12 December 2026.** Phase 1 (measurement and listening) is complete on the test installation. Phase 2 is confirmed on the bus (12 December 2026): telegrams are received, the door-release button opens the door, calls are detected, and bus-only power ran for one hour without a restart. The firmware sends the release (`96 A1 6F A0`) itself five seconds after the open command. Board v2 is the recommended revision: no vias in SMD pads, DRC 0 errors, via check 0 hits, rotation check OK, simulation OK.
>
> Note: the v2 additions — switchable supply current (GPIO25) and buffer-voltage measurement (GPIO34) — are simulated but not yet measured on the bus, and are not yet active in the firmware.

## Features

- Receive-only ADC sniffer: bus voltage, pulse depth/width, decoded frames, checksum checks and raw captures.
- ESPHome API integration with Home Assistant, encrypted API access, authenticated web interface and OTA updates using local secrets.
- Door release with automatic release after five seconds (further presses are ignored meanwhile) and a persistent **“Senden freigegeben”** transmit-enable switch.
- Phase 2 monitoring: received telegrams via the external component, Wi-Fi signal, internal ESP temperature and uptime.
- Measured entrance-call and floor-call patterns for building your own Home Assistant automations. These automations are not included.
- KiCad project, board generator, manufacturing files, renders and host-side decoder tests.

## Hardware at a glance

```text
SCS BUS+ (~28 V) ──┬── protection / LM317 current source
                  │       └── buffer + 18 V clamp ── buck 3.3 V ── ESP32
                  ├── divider + LM393 comparator ─────────────── GPIO26 RX
                  └── 270 Ω ── BC817 collector
                                  ↑
ESP32 GPIO27 TX ── 330 Ω ── 100 nF ─┘  (AC-coupled drive)
SCS BUS− ─────────────────────────────────────────────────────── GND

Phase 1 only: BUS+ ── 100 kΩ ── GPIO34 ── 4.7 kΩ ── BUS−
ESP32 ── Wi-Fi / ESPHome API ── Home Assistant
```

| Connection | Purpose |
|---|---|
| GPIO34 / ADC1 | Phase 1 analogue measurement through the divider; on PCB v2 (D34) the buffer-voltage divider instead (not yet configured in firmware) |
| GPIO26 | Phase 2 RX from LM393; idle HIGH, pulse LOW |
| GPIO27 | Phase 2 TX; HIGH drives a pulse through the coupling network |
| GPIO25 | PCB v2 only: supply-current switch (LOW / high-impedance = full ≈ 41.6 mA, HIGH = economy ≈ 27.8 mA); not yet configured in firmware |
| 3V3, GND | Board supply; GND is connected to BUS− |
| VIN | Leave unconnected when powering the ESP32 through 3V3 |

Use the classic **ESP32 WROOM-32 / Joy-IT NodeMCU ESP32 USB-C** with 2 × 15 open solder holes, 2.54 mm pitch and 25.4 mm between rows. The PCB is 41 × 52 mm. [Board details and assembly](docs/pcb.md).

## SCS bus basics

The same two wires carry approximately **28 V DC** and data. A dominant zero is a short voltage dip; a one leaves the bus released. Nominal bit time is about 104 µs (9600 bit/s), with eight data bits sent least significant bit first, a start bit and a stop bit.

Standard frame: `A8 <four payload bytes> <payload XOR> A3`.

```text
A8 96 A1 6F A4 FC A3
   96 XOR A1 = 37
   37 XOR 6F = 58
   58 XOR A4 = FC
```

The checksum excludes `A8` and `A3`. On the test installation each frame was received **three times, roughly 10 ms apart**. No `A5` acknowledgement was observed; this does not establish that acknowledgements never occur. Extended frames and `A5` are recognised by the sniffer core. [Protocol and measurement notes](docs/telegrams.md).

## Measured telegrams

**Examples from the test installation:** entrance station **21**, apartment **02**. These are example addresses, not universal defaults. Capture your own traffic before transmitting.

| Event | Four payload bytes | XOR | Observation |
|---|---|---|---|
| P1 / door release | `96 A1 6F A4` | `FC` | Open entrance station 21 |
| About 5 s later | `96 A1 6F A0` | `F8` | Release; in the capture the sender is unknown, the firmware now sends it itself |
| Entrance call, first frame | `B0 A1 6F 08` | `76` | Followed by apartment call |
| Call to apartment 02 | `91 02 60 08` | `FB` | Candidate for a doorbell automation |
| During / after call | `B2 A1 6F 08` | `74` | Entrance-station status |
| During / after call | `B5 A1 6F 18` | `63` | Entrance-station status |
| Floor call | `B5 02 60 08` | `DF` | Sent by the indoor station |
| Handset lifted / replaced without a call | — | — | No frame observed |

P2–P5 were not characterised. See [measurements](messung/README.md) for capture provenance and limits.

## Quick start

1. **Order board v2.** Read the [revision and fabrication notes](docs/pcb.md): v2 passed the KiCad DRC (0 errors), the rotation check and the via check. Check the Zener power rating of Z1 (see notes) and the manufacturer's preview before ordering.
2. **Assemble and fit the ESP32.** Inspect the small parts around U2 for sufficient solder. The board uses **male headers**: the ESP32's open holes slide over them and are soldered. Socket strips would add about 8.5 mm, reaching roughly 17 mm overall in a compartment only 15 mm deep. Check polarity, pin labels and clearances before applying power.
3. **Prepare secrets and flash with the bus disconnected.** Copy [firmware/secrets.yaml.example](firmware/secrets.yaml.example) to `firmware/secrets.yaml` and replace every placeholder. Use [scs-sniffer.yaml](firmware/scs-sniffer.yaml) for ADC measurements or [sprint-scs.yaml](firmware/sprint-scs.yaml) for the comparator/TX board. Both target ESP-IDF. The tested ESPHome version is 2026.11.3. See the [firmware guide](firmware/ANLEITUNG.md) for commands and wiring distinctions.
4. **Configure Wi-Fi and Home Assistant.** Join the protected `SCS-Sniffer` or `Sprint-SCS` fallback access point, enter your own Wi-Fi details, then add the discovered ESPHome device using your API encryption key. Phase 2 also supports serial Improv. Keep the web login and OTA password private.
5. **Listen first.** Phase 2 currently defaults to transmitting enabled; turn **“Senden freigegeben” OFF** before tests and verify its state after boot. Confirm local addresses and signal quality before any door-release test. The switch is a software inhibit, not a physical emergency disconnect.

German illustrated guides: [Phase 1](anleitung-phase1.html), [perfboard pin layout](anleitung-platine.html), [overview and wiring](aufbau.html), [soldering sequence](loetfolge.html). Open the HTML files locally in a browser; the last three describe the earlier perfboard design, whose supply and component values differ from the PCB.

## Project status and roadmap

| Area | State / next step |
|---|---|
| Phase 1 | Measurements and receive-only decoding completed on the test installation |
| Phase 2 | Confirmed on the bus with board v1 (12 December 2026): telegram reception, door release, call detection, one hour of bus-only power without a restart |
| Open item #11: PCB v2 | Done in the files: no vias in SMD pads, generator blocks via positions at all pads, `via_check.py` aborts on overlap (v1: 13 hits, v2: 0), DRC clean, silkscreen and manufacturing files regenerated. Recommended revision |
| Open item #12: release | Done: the firmware sends `96 A1 6F A0` five seconds after `96 A1 6F A4` (script `tuer_oeffnen`, mode `single`) |
| Supply current and buffer voltage (v2) | Hardware present (GPIO25 switch, GPIO34 divider), simulated; firmware configuration pending. Planned: economy current after Wi-Fi connects, back to full below about 16 V buffer voltage |
| Further work | Confirm bus impedance / 270 Ω TX resistor, loaded pulse depth, thermal behaviour (Zener, regulator) and call automations |

The item numbers refer to the source project's task list, not issues already created in this public repository.

## Lessons learned and troubleshooting

The [debugging guide](docs/debugging.md) covers the full set of recorded findings: vias stealing solder, CPL rotations and part-centre offsets, header replacement **C2932704 → C124373**, low-profile male headers, internal-temperature readings, the five-second release, ADC calibration and gaps, Windows build paths, power buffering and pitfalls in both routers.

Internal ESP readings of about **61–68 °C** were recorded in the housing. The source notes estimate a 20–30 K difference from ambient; this is not a calibrated ambient measurement or proof of component safety. Check the regulator and Zener temperatures separately.

Run the decoder tests from the repository root:

```sh
g++ -std=c++17 -O2 -Ifirmware/components/scs_sniffer firmware/test/test_core.cpp -o /tmp/sprint-scs-test
/tmp/sprint-scs-test
```

## Safety

Work on an intercom at your own risk and only with permission to access the installation. A short circuit or an incorrect transmitter can disrupt the shared system. Leave station configurators and the existing S1 switch unchanged. Flash by USB with the bus disconnected; on the bus use an isolated supply and never connect an earthed PC or dock. The interface itself is not galvanically isolated.

Use **“Senden freigegeben”** as the software emergency-stop switch and keep a way to physically disconnect your module. Do not expose the door-release control, ESPHome API or web interface publicly. Web authentication does not encrypt HTTP traffic. AC coupling limits a stuck TX level, but does not replace safe installation or a physical disconnect.

## Acknowledgements and licensing

Thanks to [r0bb10/ESPHome-SCS-Bridge](https://github.com/r0bb10/ESPHome-SCS-Bridge) for SCS reverse engineering and the external Phase 2 component, [krahabb/esphome](https://github.com/krahabb/esphome/wiki/scs_bridge) for earlier SCS bridge work, and [Mat931/esp32-doorbell-bus-interface](https://github.com/Mat931/esp32-doorbell-bus-interface) for interface inspiration on a different bus. ESPHome and KiCad make the firmware and board workflows possible. See [third-party notices](THIRD_PARTY.md) for exact scope and unresolved rights.

Original software, firmware and documentation: [MIT](LICENSE). Original hardware design and fabrication outputs: [CERN-OHL-P-2.0](pcb/LICENSE). Python tools in `pcb/` remain MIT software. Third-party material retains its own terms. The terminal footprint is now drawn from the manufacturer's datasheet dimensions. **The external transmit component's licence at the pinned revision remains unverified**; it is granted no MIT/CERN rights by this repository.
