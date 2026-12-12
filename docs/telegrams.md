# Telegrams and measurements

[Project](../README.md) · [Deutsch](telegrams.de.md) · [Raw capture](../messung/README.md)

All station addresses below are **examples from the test installation**: entrance station 21 and apartment 02. Do not send them blindly on another bus.

## Encoding

The bus carries supply and data on the same pair. A zero is a short voltage dip at the start of a bit cell; a one leaves the bus released. Nominal bit cell is 104 µs, a dip approximately 35 µs followed by a released interval. Each byte has a dominant start bit, eight data bits LSB first and a released stop bit, with about 70 µs extra gap between bytes.

```text
Standard: A8 P0 P1 P2 P3 XOR A3          (7 bytes)
Extended: A8 P0 P1 P2 P3 P4 P5 P6 P7 XOR A3  (11 bytes)
Ack:      A5
```

XOR is computed over payload bytes only. For opening station 21:

```text
0x96 ^ 0xA1 = 0x37
0x37 ^ 0x6F = 0x58
0x58 ^ 0xA4 = 0xFC
Full frame: A8 96 A1 6F A4 FC A3
```

The core supports extended frames and standalone A5, but the supplied measurements demonstrate short frames only, with **no A5 observed**. This observation is specific to the capture. The XOR detects some transmission errors; it is not authentication.

## Captured events

| Event | Full frame | Interpretation / limitation |
|---|---|---|
| P1 pressed | `A8 96 A1 6F A4 FC A3` | Open station 21 |
| Automatic release, about 5 s later | `A8 96 A1 6F A0 F8 A3` | Origin not established; not tied to button release |
| Entrance call begins | `A8 B0 A1 6F 08 76 A3` | Followed by addressed apartment call |
| Apartment call | `A8 91 02 60 08 FB A3` | Apartment 02 |
| Status | `A8 B2 A1 6F 08 74 A3` | Observed during / after calling |
| Status | `A8 B5 A1 6F 18 63 A3` | Observed during / after calling |
| Floor call | `A8 B5 02 60 08 DF A3` | Indoor station sends on the bus |
| Handset lifted / replaced without a call | — | No bus frame observed |

Each observed message was repeated three times, approximately 10 ms apart. The application log sometimes batches output, so its timestamps can coincide or show wider gaps. Use waveform timing for precise bit measurements. P2–P5 have no characterised result; a generic log marker is not evidence that all buttons were tested.

Earlier reverse-engineering notes give station 20 as `96 A0 6F A4`, station 21 as `96 A1 6F A4`, station 22 as `96 A2 6F A4`, and apartment calls as `91 aa 60 08`. Address normalisation beyond the measured example was not established here.

## Electrical observations

| Quantity | Recorded value |
|---|---|
| Idle voltage, multimeter | 28.3 V |
| Typical pulse depth | 3.9–4.3 V, about 4.0 V mean |
| Typical pulse width | 30–35 µs |
| Measured bit cell | About 104.9 µs |
| Configured ADC / capture readout rate | 400000 / 400198 samples/s |
| Practical sample resolution | Roughly 5 µs because values were often duplicated |

The log also contains outliers. Dips had steep edges and a roughly rectangular shape. No oscilloscope or bus-impedance measurement was available. Pulse amplitude under the final module's supply load and the 270 Ω TX resistor still require verification. The proposed extra 2 kΩ load was not applied.

## Using the captures

The `.hex` file contains concatenated **three-hex-digit, 12-bit ADC counts**, not a byte-oriented network dump. Metadata is in the accompanying log and [capture notes](../messung/README.md). `pcb/simulate.py` reads these counts, converts using the original 22.28 factor and aligns the idle level to 28.3 V. The YAML's later calibration is 21.93; do not silently relabel the old raw values.

For a Home Assistant call automation, inspect the external component's received “Telegram” entity on your device. The source notes used a match containing `91.02.60.08`. Confirm the actual entity and formatting, and deduplicate the three copies to avoid multiple notifications. This repository does not include that automation, and the receive entity comes from the external component rather than a local text-sensor definition in the Phase 2 YAML.

Protocol background: [r0bb10/ESPHome-SCS-Bridge](https://github.com/r0bb10/ESPHome-SCS-Bridge), with dependency/licensing limits in [THIRD_PARTY.md](../THIRD_PARTY.md). The measurements here are specific observations rather than a complete SCS specification.
