"""Behavioural simulation of the corrected Sprint SCS interface board.

Run with any Python that has numpy:  python pcb/simulate.py
1) RX: feeds the measured bus waveform (messung/2026-11-18-rohdaten-p1.hex) through the divider,
   threshold filter and comparator; decodes the bytes and reports the margin.
2) Supply: LM317 current source -> VBUF (C1+C2, Zener) -> TPS54202 buck -> ESP32 load profile.
   v2: current switchable (R1 30R + R17 15R, Q2 bridges R17), VBUF divider R22/R23 -> GPIO34,
   Zener 1SMB5931B 3 W.
Models are simple (ideal comparator, constant-efficiency buck, piecewise Zener); assumptions printed.
"""
import math, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ------------------------------------------------------------------ 1) RX
def rx_sim():
    h = open(os.path.join(ROOT, "messung", "2026-11-18-rohdaten-p1.hex")).read().strip()
    counts = np.array([int(h[i:i + 3], 16) for i in range(0, len(h) - 2, 3)], float)
    rate = 400198.0
    v = counts * 0.4350 * 22.28 / 1000          # bus volts (uncalibrated offset, shape is right)
    v = v - np.median(v) + 28.3                 # put idle at the multimeter value
    Ra, Rb, Rc, Rd, C = 100e3, 4.7e3, 68e3, 1e6, 22e-6
    # Coupled KCL: A=(Vbus/Ra+B/Rc)/(1/Ra+1/Rb+1/Rc),
    # C*dB/dt=(A-B)/Rc-B/Rd. Eliminate A, solve B exactly per sample.
    ga = 1 / Ra + 1 / Rb + 1 / Rc
    alpha, beta = (1 / Ra) / ga, (1 / Rc) / ga
    gb = (1 - beta) / Rc + 1 / Rd
    k = alpha / Rc / gb
    tau = C / gb
    decay = math.exp(-1 / rate / tau)
    a, b = np.empty_like(v), np.empty_like(v)
    state = float(np.median(v)) * k  # settled idle before capture
    for i, bus in enumerate(v):
        b[i] = state
        a[i] = alpha * bus + beta * state
        state = k * bus + (state - k * bus) * decay
    # Check both node equations, including the DC loading of the divider.
    assert np.max(np.abs((v - a) / Ra - a / Rb - (a - b) / Rc)) < 1e-12
    idle_a = alpha * 28.3 + beta * (k * 28.3)
    assert math.isclose((idle_a - k * 28.3) / Rc, k * 28.3 / Rd, abs_tol=1e-12)
    rx = (a > b).astype(int)                    # LM393: out high (pull-up) while A > B
    # margins on settled samples only (skip 4 samples = 10 us around every edge)
    edge = np.flatnonzero(np.diff(rx) != 0)
    settled = np.ones_like(rx, bool)
    for e in edge: settled[max(0, e - 4):e + 6] = False
    idle_margin = np.median((a - b)[(rx == 1) & settled])
    pulse_margin = np.percentile((b - a)[(rx == 0) & settled], 10)
    dip = a[rx == 0]
    # decode: falling edge = dominant bit start; bit cell 104.17 us; frame = start + 8 data (LSB first) + stop
    bit = rate / 9600.0
    pulses = np.flatnonzero((rx[1:] == 0) & (rx[:-1] == 1)) + 1
    bytes_, i = [], 0
    starts = list(pulses)
    while starts:
        s = starts.pop(0)
        val = 0
        for n in range(8):
            c0 = s + (n + 1) * bit
            hit = any(abs(p - c0) < bit * 0.35 for p in pulses)
            if hit: pass                            # dominant = 0
            else: val |= 1 << n                     # recessive = 1
        bytes_.append(val)
        end = s + 9.5 * bit
        starts = [p for p in starts if p > end]
    widths = []
    for s in pulses:
        e = s
        while e < len(rx) and rx[e] == 0: e += 1
        widths.append((e - s) / rate * 1e6)
    return dict(bytes=" ".join(f"{x:02X}" for x in bytes_), pulses=len(pulses),
                idle_margin_mV=idle_margin * 1e3, pulse_margin_mV=pulse_margin * 1e3,
                width_us=(min(widths), max(widths)) if widths else (0, 0),
                b_drift_mV=(b.max() - b.min()) * 1e3,
                idle_A=idle_a, idle_B=k * 28.3, tau_s=tau)

# ------------------------------------------------------------------ 2) supply
def esp_load(t, profile):
    """ESP32 current at 3.3 V (A) over time; profile: dict of phase settings."""
    boot_end, conn_end = profile["boot"], profile["boot"] + profile["connect"]
    if t < boot_end:
        return 0.060
    if t < conn_end:                             # Wi-Fi scan/associate/DHCP/API
        base = profile["conn_avg"]
        burst = profile["tx_peak"] if (t * 1000) % 20 < 2 else base     # 2 ms TX every 20 ms
        return burst if burst > base else base * 0.95
    base = profile["run_avg"]
    return profile["tx_peak"] if (t * 1000) % 300 < 3 else base         # beacon/API traffic

R12, R13, R14 = 100e3, 10e3, 68e3
R15, R16 = 100e3, 22e3
VREF = 0.596
VOUT = VREF * (R15 / R16 + 1)
# TPS54202 SLVSD26C values supplied in the change request (typical unless noted).
EN_RISE, EN_FALL, EN_RISE_MAX = 1.21, 1.19, 1.28
EN_IP, EN_IH = 0.7e-6, 1.55e-6
UVLO_ON, UVLO_OFF = 4.2, 3.7


def en_current(active):
    return EN_IP + (EN_IH if active else 0.0)


def en_voltage(vbuf, v3v3, active):
    # Both internal currents source into EN; Ih is present only while enabled.
    return (vbuf / R12 + v3v3 / R14 + en_current(active)) / (1 / R12 + 1 / R13 + 1 / R14)


def en_vbuf(threshold, v3v3, active):
    return R12 * (threshold * (1 / R12 + 1 / R13 + 1 / R14) - v3v3 / R14 - en_current(active))


# v2 current source: R1 30R in series with R17 15R; Q2 (AO3400A) bridges R17 while its gate is pulled
# up from BUS+ (R18 1M / R19 470k gate-source). GPIO25 HIGH -> Q3 (2N7002) pulls the gate via R20 330k.
R1A, R17_, RDS_ON = 30.0, 15.0, 0.05
I_ADJ = 50e-6                                    # LM317 ADJ current (typ.), flows into VBUF too
R18_, R19_, R20_ = 1e6, 470e3, 330e3
VGS_MAX, VTH_MAX = 12.0, 1.45                    # AO3400A abs. max / Vth max (datasheet)
R22_, R23_ = 470e3, 33e3                         # VBUF divider -> GPIO34
ADC_FACTOR = (R22_ + R23_) / R23_


def i_source(save):
    return 1.25 / (R1A + (R17_ if save else RDS_ON)) + I_ADJ


def q2_vgs(vbus, vbuf, gpio_high):
    """Gate-source voltage of Q2 (source = VBUF). Driver off: divider R18/R19 between BUS+ and VBUF.
    Driver on: Thevenin of R18||R19 against R20 to GND (Q3 R_on neglected)."""
    if not gpio_high:
        return (vbus - vbuf) * R19_ / (R18_ + R19_)
    vth = (vbuf * R18_ + vbus * R19_) / (R18_ + R19_)
    rth = R18_ * R19_ / (R18_ + R19_)
    return vth * R20_ / (R20_ + rth) - vbuf


def supply_sim(Cbuf=940e-6, Vz=18.0, profile=None, T=8.0, dt=20e-6, save_after=None):
    """3V3 is assumed clamped to 0 V when off, and regulated to VOUT when on.
    save_after: seconds after buck start when the firmware sets GPIO25 HIGH (economy); None = never.
    The GPIO is high-Z (full current) whenever the buck is off."""
    eta = 0.82; Vout = VOUT
    v, on, resets, t_first_on = 0.0, False, 0, None
    vmin_run = 99.0; n = int(T / dt)
    tt = np.arange(n) * dt; vv = np.empty(n); oo = np.empty(n, bool); pz = np.empty(n)
    t_on = 0.0
    for k in range(n):
        t = tt[k]
        save = on and save_after is not None and (t - t_on) >= save_after
        I_src = i_source(save)
        ven = en_voltage(v, Vout if on else 0.0, on)
        if not on and v >= UVLO_ON and ven >= EN_RISE:
            on = True; t_on = t
            if t_first_on is None: t_first_on = t
        elif on and (v <= UVLO_OFF or ven <= EN_FALL):
            on = False; resets += 1
        i_load = 0.0
        if on:
            i_esp = esp_load(t - t_on, profile)
            i_load = i_esp * Vout / (eta * max(v, 0.5)) + 0.0005
        i_z = max(0.0, (v - Vz) / 8.0)            # Zener ~8 ohm dynamic resistance above Vz
        pz[k] = i_z * v
        i_adc = v / (R22_ + R23_)
        ven = en_voltage(v, Vout if on else 0.0, on)
        i_div = (v - ven) / R12
        if on:
            # Both the EN feedback and FB divider load the regulated rail.
            i_load += ((Vout - ven) / R14 + Vout / (R15 + R16)) * Vout / (eta * max(v, 0.5))
        v += (I_src - i_load - i_z - i_div - i_adc - en_current(on)) * dt / Cbuf
        v = max(v, 0.0)
        vv[k] = v; oo[k] = on
        if on and (t - t_on) > profile["boot"]:
            vmin_run = min(vmin_run, v)
    tail = tt > T - 2.0
    return dict(I_src_mA=i_source(False) * 1e3, t_first_on=t_first_on, resets=resets, vmin_after_boot=vmin_run,
                v_end=vv[-1], on_end=oo[-1], t=tt, v=vv, on=oo, pz_avg=float(pz[tail].mean()),
                v_tail_min=float(vv[tail].min()))


def zener_idle(v3v3, save=False):
    """ESP disconnected; 0.5 mA estimated buck input quiescent load when enabled."""
    v = 18.0
    for _ in range(60):
        ven = en_voltage(v, v3v3, bool(v3v3))
        i_buck = 0.0005 if v3v3 else 0.0
        if v3v3:
            i_buck += ((v3v3 - ven) / R14 + v3v3 / (R15 + R16)) * v3v3 / (0.82 * v)
        iz = max(0.0, i_source(save) - (v - ven) / R12 - v / (R22_ + R23_) - i_buck - en_current(bool(v3v3)))
        v = 18 + iz * 8
    return v, iz, v * iz


R7_TX, R8_TX, C10_TX = 330.0, 10e3, 100e-9      # board values (gen_pcb.py); D2 1N4148W clamps the base at -0.6 V

def tx_train(n_bits=9, stuck=False, dt=0.05e-6):
    """Base drive through C10 with clamp diode D2. n_bits consecutive dominant bits (35 us HIGH per 104.17 us),
    or a stuck HIGH for 2 ms. Ideal Vbe = 0.7 V while conducting, no storage time.
    Returns base current at the end of each HIGH phase and, for stuck HIGH, the time until Ib < 0.1 mA."""
    vc, t, t_off, ib_end = 0.0, 0.0, None, []
    T = 1 / 9600
    seq = [(2e-3, 3.3)] if stuck else [p for _ in range(n_bits) for p in ((35e-6, 3.3), (T - 35e-6, 0.0))]
    for dur, g in seq:
        ib = 0.0
        for _ in range(int(dur / dt)):
            if g > 0:
                i = max(0.0, (g - 0.7 - vc) / R7_TX); ib = i - 0.7 / R8_TX
                if stuck and ib < 0.1e-3 and t_off is None: t_off = t
            else:
                vb = -vc * R8_TX / (R7_TX + R8_TX)
                i = -(-0.6 + vc) / R7_TX if vb < -0.6 else -vc / (R7_TX + R8_TX)
            vc += i * dt / C10_TX; t += dt
        if g > 0: ib_end.append(ib)
    return ib_end, t_off

if __name__ == "__main__":
    r = rx_sim()
    print("== RX mit gemessenen Busdaten ==")
    print(f"  Bytes: {r['bytes']}")
    print(f"  Pulse: {r['pulses']}, Breite am RX-Pin {r['width_us'][0]:.1f}-{r['width_us'][1]:.1f} us")
    print(f"  Abstand Ruhe A-B (Median) {r['idle_margin_mV']:.0f} mV, im Puls B-A (10-%-Wert) {r['pulse_margin_mV']:.0f} mV")
    print(f"  Schwelle B wandert waehrend des Telegramms um {r['b_drift_mV']:.1f} mV")
    print(f"  Gekoppelte DC-Knoten: A={r['idle_A']:.4f} V, B={r['idle_B']:.4f} V; tau={r['tau_s']:.3f} s")
    assert r['bytes'] == "A8 96 A1 6F A4 FC A3", r['bytes']
    assert r['idle_margin_mV'] > 0 and r['pulse_margin_mV'] > 0
    print()
    profiles = {
        "sparsam (output_power 10 dBm, power_save light)": dict(boot=0.4, connect=2.0, conn_avg=0.095, run_avg=0.035, tx_peak=0.190),
        "typisch (Standardeinstellungen)": dict(boot=0.4, connect=2.5, conn_avg=0.130, run_avg=0.075, tx_peak=0.300),
        "ungünstig (schlechter Empfang, langer Connect)": dict(boot=0.4, connect=4.0, conn_avg=0.160, run_avg=0.100, tx_peak=0.380),
    }
    print("== Versorgung aus dem Bus ==")
    print("  Annahmen: Bus 28 V, Wirkungsgrad Buck 82 %, Zener 18 V, ESP-Stromprofile geschaetzt")
    print(f"  TPS54202: VREF={VREF:.3f} V, R15/R16=100k/22k -> Ausgang {VOUT:.4f} V")
    start, stop = en_vbuf(EN_RISE, 0.0, False), en_vbuf(EN_FALL, VOUT, True)
    print(f"  EN: steigend {EN_RISE:.2f} V / fallend {EN_FALL:.2f} V; Ip=0.7 uA immer, Ih=1.55 uA wenn aktiv")
    print(f"  Modellannahme: 3V3 aus=0 V, an={VOUT:.4f} V; Buck-UVLO {UVLO_ON:.1f}/{UVLO_OFF:.1f} V typ.")
    print(f"  R12/R13/R14=100k/10k/68k: Start {start:.3f} V, Stopp {stop:.3f} V")
    start_max = en_vbuf(EN_RISE_MAX, 0.0, False)
    print(f"  Bei EN steigend max. {EN_RISE_MAX:.2f} V: Start {start_max:.3f} V (sonst Nominalwerte)")
    print(f"  EN bei VBUF=18.4 V, Buck an: {en_voltage(18.4, VOUT, True):.3f} V")
    assert 14.5 < start < 15.5 and 9.0 < stop < 10.5
    assert math.isclose(en_voltage(start, 0.0, False), EN_RISE)
    assert math.isclose(en_voltage(stop, VOUT, True), EN_FALL)
    print(f"  v2 Stromquelle: voll (Q2 an) {i_source(False)*1e3:.1f} mA, sparsam (Q2 aus) {i_source(True)*1e3:.1f} mA"
          f" (1,25 V / R + I_ADJ {I_ADJ*1e6:.0f} uA)")
    for pname, p in profiles.items():
        for mode, sa in (("voll", None), ("sparsam ab Connect-Ende", p["boot"] + p["connect"] + 0.5)):
            s = supply_sim(profile=p, save_after=sa)
            ok = "OK im Modell" if s["resets"] == 0 and s["on_end"] else "NEUSTARTS (Lastprofil nicht tragbar)"
            first = "nie" if s['t_first_on'] is None else f"{s['t_first_on']:.2f} s"
            print(f"  {pname} [{mode}]: Start {first}, Vmin nach Boot {s['vmin_after_boot']:.1f} V, "
                  f"VBUF min (letzte 2 s) {s['v_tail_min']:.1f} V, Z1 {s['pz_avg']:.3f} W, "
                  f"Abschaltungen {s['resets']} -> {ok}")
            assert s["t_first_on"] is not None, "Buck startet nicht"
            if mode == "voll" or not pname.startswith("ung"):
                assert s["resets"] == 0 and s["on_end"], (pname, mode)
    for label, rail, sv in (("ESP aus, Buck aus (erzwungen), voll", 0.0, False),
                            ("ESP abgetrennt, Buck an, voll", VOUT, False),
                            ("ESP abgetrennt, Buck an, sparsam", VOUT, True)):
        vz, iz, pz = zener_idle(rail, sv)
        print(f"  {label}: Zener {vz:.2f} V, {iz*1e3:.2f} mA, {pz:.3f} W (Z1 1SMB5931B, 3 W Nennwert)")
        assert pz < 1.0
    print("== v2 Umschaltung Q2 (AO3400A), Gate aus BUS+ ==")
    worst_on, worst_off, worst_abs = 99.0, -99.0, 0.0
    for vbus in (26.0, 28.3, 30.0):
        for vbuf in np.linspace(0.0, 20.0, 41):
            on_ = q2_vgs(vbus, vbuf, False)
            worst_abs = max(worst_abs, abs(on_))
            if vbuf <= 19.0:
                worst_on = min(worst_on, on_)
            if vbuf >= 9.7:                     # GPIO can only be HIGH while the buck runs (stop ~9.8 V)
                off = q2_vgs(vbus, vbuf, True)
                worst_off = max(worst_off, off); worst_abs = max(worst_abs, abs(off))
    print(f"  GPIO25 hochohmig/LOW (ESP aus, Boot): Vgs >= {worst_on:.2f} V (Bus 26-30 V, VBUF <= 19 V) -> Q2 an -> voll")
    print(f"  GPIO25 HIGH: Vgs <= {worst_off:.2f} V (VBUF 9,7-20 V) -> Q2 aus -> sparsam")
    print(f"  |Vgs| max {worst_abs:.2f} V (AO3400A max {VGS_MAX:.0f} V); bei Bus 28,3 V/VBUF 18,4 V an "
          f"{q2_vgs(28.3, 18.4, False):.2f} V, aus {q2_vgs(28.3, 18.4, True):.2f} V")
    assert worst_on > VTH_MAX + 0.7 and worst_off < 0.0 and worst_abs < VGS_MAX
    print("== v2 Pufferspannung an GPIO34 ==")
    print(f"  R22/R23 = 470k/33k, Faktor {ADC_FACTOR:.4f} (VBUF = U_ADC * {ADC_FACTOR:.4f}); C11 100 nF, "
          f"tau {R22_*R23_/(R22_+R23_)*100e-9*1e3:.1f} ms")
    for vb in (9.8, 15.0, 18.4, 20.0):
        print(f"  VBUF {vb:4.1f} V -> ADC {vb/ADC_FACTOR:.3f} V, Last {vb/(R22_+R23_)*1e6:.1f} uA")
    assert 20.0 / ADC_FACTOR < 1.75 and 20.0 / (R22_ + R23_) < 50e-6
    print(f"== TX mit C10={C10_TX*1e9:.0f} nF, R7={R7_TX:.0f} Ohm, R8={R8_TX/1e3:.0f} k, Klemmdiode D2 ==")
    print("  Annahmen: GPIO 3.3 V ideal, Vbe=0.7 V, Diode -0.6 V; keine Transistor-Speicherzeit")
    ib, _ = tx_train(9)
    print("  9 dominante Bits hintereinander (Byte 0x00): Ib am Pulsende [mA]: " + " ".join(f"{x*1e3:.2f}" for x in ib))
    _, toff = tx_train(stuck=True)
    print(f"  Dauer-HIGH an GPIO27: Basisstrom < 0,1 mA nach {toff*1e6:.0f} us -> Q1 sperrt, R10 nicht dauerbelastet")
    assert min(ib) > 1.5e-3 and toff < 1e-3
    print("  Keine Zusage zur Kollektor-Pulstiefe: Busimpedanz und R_TX (270 Ohm) erst am Bus messen.")
    print("  Kein Schaltmodell: L1=15 uH, 500 kHz, Stabilitaet/Ripple und Bauteiltoleranzen nicht simuliert.")
    print("  Simulation ersetzt keine Hardwaremessung; insbesondere EN- und Zener-Temperaturgrenzen offen.")
