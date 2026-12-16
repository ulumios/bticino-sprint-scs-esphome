# Debugging and lessons learned

[Project](../README.md) · [Deutsch](debugging.de.md) · [PCB](pcb.md) · [Telegrams](telegrams.md)

These notes distinguish measurements on the test installation, calculations and work still pending. No new hardware qualification is implied by publishing the files.

## Vias in SMD pads: open item #11 (solved in v2)

The manufacturer reported vias in the solder pads of R12, R13, R16 and other small parts near U2. Solder wicked into the holes during reflow, leaving too little solder at the component. No cold or open joints were reported for that batch. This is a layout defect even if a particular board works: board v1 with this defect still worked on the bus (Phase 2 confirmed on 12 December 2026).

The custom A* PCB router can change layers wherever its `vblk` map permits. `blocked_map()` blocks copper belonging to other nets, while pads on the routed net are valid endpoints. Consequently the router can place a via inside a pad of its own net. Ground stitching needs the same protection.

Board v2 (silkscreen “Sprint SCS v2”) implements the fix:

1. The generator blocks via positions at **all** pads, including those of the current net. A ground pad gets a short stub to its own via, connected through the ground zones of both layers.
2. The same rule applies to stitching vias.
3. The new check `pcb/via_check.py` aborts `gen_pcb.py` and `export_jlc.py` on any via/SMD-pad overlap. v1 had 13 hits, v2 has 0.
4. KiCad DRC (KiCad 10) reports 0 errors and 0 unconnected pads; the silkscreen revision and all fabrication files were regenerated.

Filled and capped via-in-pad fabrication is not needed for this layout. If you still have v1 boards, inspect R12/R13/R16 and the surrounding 0603 parts under magnification and rework insufficient solder.

## CPL orientation and replacement parts

KiCad angles are not necessarily assembly-house angles. The historical [orientation check](../pcb/ausrichtung.md) compared actual JLC/EasyEDA pad geometry with KiCad geometry instead of trusting a generic rotation database. The recorded corrections in `export_jlc.py` are:

| Package | Correction |
|---|---|
| SOT-223 | +180° |
| TSOT-23-6 | +270° |
| SOT-23 | +180° |
| SOIC-8 | +270° |
| Electrolytic CP_Elec_10x10 | 0°, positive lead is pad 1 |
| SMA / SOD-123 diode | 0°, cathode is pad 1 |
| 1 × 15 header | +270°, and shift from pin-1 origin to component centre |
| KF350 terminal | 0° |

The 15-pin header centre is **7 × 2.54 = 17.78 mm** from pin 1. The exporter corrects this separately from rotation. A community rotation database gave wrong answers for TSOT-23, SOT-23, the electrolytic capacitor (which would have reversed polarity) and the header. Check polarity in the actual placement preview.

With USB at the top, the historical preview had U1's tab on the right, Q1's single pad on the right, D1/Z1 cathode marks on the left, D2's mark at the bottom, C1/C2 positive terminals at the bottom, and J1 wire entry towards the top edge. U2/U3 pin-1 dots must match the applicable board view. Do not treat this old preview as approval of the parts; compare with the current manufacturer's preview.

Unavailable header **C2932704** was replaced by **C124373** (Ckmtw B-2100S15P-A110). U2 changed from AP63203WU-7 / C780769 to **TPS54202DDCR / C191884**, with **15 µH / C167837** and a **100 kΩ / 22 kΩ** feedback divider. `check_rotation.py` was re-run for v2 and reports all types OK, including the new Q2, Q3, Z1 (SMB) and the KF350 terminal. Check the assembly preview before ordering. Availability has not been rechecked for this release.

## Connecting the ESP32: headers, sockets or direct soldering?

Correction: the Joy-IT ESP32 board comes with its pin headers already soldered on; earlier versions of this guide wrongly described open solder holes. The male 1 × 15 headers in the v2 order files therefore only suit a module without headers. With pins already fitted, leave JL/JR unpopulated and solder the module in directly; it is then not easily removable. Standard 8.5 mm sockets reach about 17 mm total height, exceeding the measured 45 × 70 × 15 mm compartment. Rev 4.0 therefore leaves the positions empty for low-profile 4.57 mm sockets or direct soldering. Check your exact ESP32 variant before buying or soldering.

## Five-second door-release sequence: open item #12 (implemented)

After `96 A1 6F A4`, the capture shows `96 A1 6F A0` about five seconds later, independently of when the button was released. The capture cannot tell whether the indoor or outdoor station sent it.

`sprint-scs.yaml` now sends A0 itself five seconds after A4 (script `tuer_oeffnen`, mode `single`). Further presses during these five seconds are ignored. The tested ESPHome version is 2026.11.3. A duplicate release is expected to be harmless according to the source notes. The transmit-enable switch does not manage a timed release.

## Internal temperature and supply

The internal ESP32 sensor read **61–68 °C** in the housing. The source notes estimate readings 20–30 K above ambient. Do not subtract a fixed offset and call that a calibrated room temperature. The source considered these readings acceptable, but no independent thermal qualification is included. Check the regulator, Zener, enclosure and supply under sustained Wi-Fi use.

The historical perfboard supply used a 47.5 Ω LM317 setting resistor (about 26 mA). Board v1 used **30 Ω** (about **41.7 mA**). Board v2 has R1 30 Ω + R17 15 Ω in series, with Q2 (AO3400A) bridging R17 and Q3 (2N7002) on GPIO25 (D25): GPIO25 LOW or high-impedance (also while booting, R21 100 kΩ pull-down) gives full current ≈ **41.6 mA**, GPIO25 HIGH gives economy current ≈ **27.8 mA**. Two 470 µF capacitors and an 18 V clamp remain. These are different builds: do not mix the perfboard drawings and PCB BOM.

The TPS54202 behavioural model predicts start at about **15.0 V**, stop at about **9.8 V**; a high rising EN threshold gives about **15.9 V** start. The 100 kΩ / 22 kΩ feedback divider predicts **3.305 V**. These are calculations with component assumptions, not measured turn-on thresholds or loop-stability validation. The supply simulator is not a switching-regulator model.

On board v1 the Zener calculation without ESP load was about **0.76 W** in a 1 W part. Board v2 therefore has Z1 as an 18 V / **3 W** Zener in an SMB package (1SMB5931BT3G, LCSC C146740) with copper areas and thermal vias. Calculated Zener dissipation: full current with ESP 0.33–0.60 W, economy 0.07–0.35 W; ESP disconnected 0.75 W at full and 0.49 W at economy current. **The JLC parts list wrongly gives 550 mW for C146740; the manufacturer's datasheet says 3 W.**

Boot/Wi-Fi peaks can drain the buffer: check voltages and enable hysteresis if the ESP resets. `power_save_mode: light` is already set in Phase 2. Board v1 ran for one hour from the bus alone without a restart (12 December 2026). On v2, the buffer voltage can be measured via R22 470 kΩ / R23 33 kΩ and C11 100 nF on GPIO34 (D34; factor 15.2424, ESPHome `attenuation: 6db`, `multiply: 15.2424`). The plan is economy current after the Wi-Fi connection and a return to full current below about 16 V buffer voltage. Both are simulated, not yet measured on the bus, and not yet active in the firmware. `simulate.py` shows start after 0.34 s and no shut-downs in the load profiles.

## RX/TX signal checks

- **RX:** GPIO26 needs HIGH at rest and LOW during a dip. The LM393 output is open collector and uses a 10 kΩ pull-up. The current PCB uses R3/R4 = 100 kΩ/4.7 kΩ and a coupled threshold network R5/R6/C9 = 68 kΩ/1 MΩ/22 µF. The model gave about 82 mV margins at rest and during pulses; these are simulated comparator-input margins, not bus pulse depths.
- **TX:** GPIO27 → 330 Ω → 100 nF → BC817, with 10 kΩ base return and a 1N4148W clamp. AC coupling lets a stuck HIGH stop driving after roughly 130 µs in the model. Nine consecutive zero bits still gave at least about 1.85 mA base drive in the model. This does not guard against every firmware or transistor failure.
- **Bus loading:** The measured dip is about 4 V, but the bus impedance was never determined. The proposed extra 2 kΩ load test was not performed. The 270 Ω transmitter resistor and pulse depth with the complete supply attached remain to be checked, starting with passive listening and only then individual test transmissions.
- **Fallback:** A PhotoMOS AQY212 across the indoor station's P1 button was noted as an alternative: input through 330 Ω from a GPIO, approximately 800 ms activation. This requires a different physical connection and is not the shipped bus interface or included firmware.

## ADC measurements and decoder behaviour

Use the classic ESP32 and **ADC1 GPIO34**. ADC2 conflicts with Wi-Fi; C3/S3 ADC behaviour differs, so they are not drop-in substitutes for this capture configuration. A 100 kΩ / 4.7 kΩ divider draws about 0.27 mA and gives approximately 1.26 V from a 28 V bus. Do not add a capacitor to the measurement node: it would smear the short dips. The ADC configuration uses 6 dB attenuation.

The original divider factor **22.28** displayed 28.75 V while the multimeter read 28.3 V. The YAML therefore uses **21.93**: `new factor = old factor × multimeter / displayed voltage`. This is a test-installation calibration example, not a universal precision value. The raw capture retains the original factor in its metadata.

At a configured 400 kS/s, sample spacing is 2.5 µs, but duplicate values in the capture reduced effective resolution to roughly **5 µs**. Measured bit cell was about **104.9 µs**, dips about **3.9–4.3 V**, widths about **30–35 µs**, with exceptions in the log. Three repetitions had roughly 10 ms gaps; log delivery jitter means the printed timestamps are not a precision timing reference.

| Symptom | Check |
|---|---|
| No pulses on activity | Wiring, GPIO34, then lower the pulse threshold from 0.5 V to 0.3 / 0.2 V |
| Constant false pulses / format errors | Raise threshold towards 0.8 / 1.0 V; check supply and wiring |
| Wrong idle voltage | Ground, divider, calibration and selected pin |
| Bad XOR, timing error or overflow | Treat the frame as invalid; record the raw waveform |
| ADC read error / data gap | The incomplete burst and dump are discarded; decoding resynchronises after a quiet interval |
| Reset or failed sampling task | Inspect the logged allocation/task error and supply; do not interpret stale readings as a valid capture |

The detector handles baseline movement and long dips separately. Pulse and dump time use the **configured ADC clock**; the displayed sample rate is readout throughput. Statistics transfer as one snapshot. Raw dumps are spread across loop iterations (at most two lines and a 1 ms budget, though an individual logging call can take longer). Checksum, timing and overflow errors must never be treated as valid frames.

Host tests cover opening/release, entrance and floor calls, acknowledgements, jitter, invalid checksums/timing, buffer limits, gaps and burst time bases. They do not test the actual ESP ADC, Wi-Fi transport or bus hardware.

## Build and router pitfalls

An ESP-IDF build failed in a Windows path containing non-ASCII characters and under the Git Bash/MSYS shell. A clean ASCII-only working directory and PowerShell worked in the recorded build. Do not copy `.esphome/` build caches between those paths. The original Flash/RAM figures were approximately 46%/27% in Phase 1 and 49%/31% in Phase 2; they depend on the toolchain.

`pcb/gen_pcb.py` needs **KiCad 10's Python bindings and NumPy**. A generic Python installation cannot import `pcbnew`. The current footprint lookup assumes the KiCad Python executable is in the installation's `bin` directory; adapt the environment if your installation differs. The exporter currently looks for `kicad-cli.exe` beside Python. See [PCB tooling](pcb.md) before running it. Routing completion is not DRC, solderability or an analogue design review. The SW node must stay out of the sensitive feedback area, and a previous DRC result does not validate changed parts or geometry.

`tools/route.py` is a **different router**: it rewrites the historical perfboard drawing in `aufbau.html` in place. Its orthogonal wires can cross without connection; only marked junctions connect. Keep crossing wires insulated, and check the underside / top-side viewpoint. Its grid assumes the ESP is glued above the board with short pin stubs, leaving holes free below it; this does not describe the male-header carrier PCB. Save a copy before regenerating a drawing.
