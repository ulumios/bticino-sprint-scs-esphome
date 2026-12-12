# Phase 1 captures

[Project](../README.md) · [Deutsch](README.de.md) · [Protocol](../docs/telegrams.md)

Captured on **18 November 2026** using the classic ESP32 ADC sniffer and a 100 kΩ / 4.7 kΩ divider. Station 21 and apartment 02 are **examples from the test installation**; no physical location is specified.

| File | Contents |
|---|---|
| [2026-11-18-phase1-log.txt](2026-11-18-phase1-log.txt) | Measurement markers, decoded telegrams, pulse summaries and raw dump; unrelated boot/preferences/Wi-Fi-roaming messages removed |
| [2026-11-18-rohdaten-p1.hex](2026-11-18-rohdaten-p1.hex) | Unmodified numeric ADC samples for a P1 press; input to `pcb/simulate.py` |

The raw format is a stream of three-digit hexadecimal **12-bit sample values**, without offsets or separators. The log's dump lines add `R` plus a sample offset; remove that prefix when reconstructing the sample stream. Capture metadata records `rate=400198 Hz`, `ratio=22.28`, `base=2748`, `thr=52`. The configured sampling clock was 400000 samples/s; the logged rate measures readout throughput. Later YAML calibration changed the divider ratio to 21.93; the raw data is not recalibrated.

Application timestamps are elapsed time, not absolute event dates or precision inter-frame timing. ADC samples show duplicated values; practical resolution is about 5 µs. No bus-impedance or added-load test was performed. These files are a limited experiment, not a complete bus inventory or a universal command catalogue. Numeric raw data and measurement lines were preserved after privacy checks; do not infer participant identities from the example addresses.
