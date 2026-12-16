#pragma once
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <algorithm>

namespace scs_diagnose {
struct Limits {
  float v3_min=3.10f, v3_max=3.50f, input_min=16, input_max=20;
  float temperature=75, rssi=-75, heap=30000, bus_age=600, noise=-40, peak=-1;
};
struct Health {
  float v3=NAN, input=NAN, temperature=NAN, rssi=NAN, heap=NAN;
  float bus_age=NAN, noise=NAN, peak=NAN;
  bool codec=false, monitor=false, audio_fresh=false, selftest_failed=false, selftest_passed=false, testing=false;
  uint32_t bad_recent=0, clips_recent=0;
};
// Fehler vor Warnungen; innerhalb einer Stufe feste Reihenfolge. Keine NaN-Werte als OK.
inline const char *state(const Health &s, const Limits &l) {
  if (!(l.v3_min<l.v3_max && l.input_min<l.input_max)) return "Fehler: Grenzwerte ungueltig";
  if (!std::isfinite(s.v3) || !std::isfinite(s.input)) return "Fehler: Spannungsmessung fehlt";
  if (s.v3<3.0f || s.v3>3.6f) return "Fehler: 3V3 ausserhalb Betriebsbereich";
  if (s.input<10 || s.input>22) return "Fehler: Versorgungspuffer kritisch";
  if (!s.codec) return "Fehler: Codec nicht erreichbar oder falsche Chip-ID";
  if (!s.monitor || !s.audio_fresh) return "Fehler: Ton-/Busdiagnose ausgefallen";
  if (s.selftest_failed) return "Fehler: interner Selbsttest fehlgeschlagen";
  if (std::isfinite(s.temperature) && s.temperature>=l.temperature+15) return "Fehler: ESP zu heiss";
  if (std::isfinite(s.heap) && s.heap<16000) return "Fehler: Speicher knapp";
  if (s.v3<l.v3_min || s.v3>l.v3_max) return "Warnung: 3V3 am Grenzwert";
  if (s.input<l.input_min || s.input>l.input_max) return "Warnung: Versorgungspuffer am Grenzwert";
  if (!std::isfinite(s.temperature) || !std::isfinite(s.rssi) || !std::isfinite(s.heap)) return "Warnung: Systemmesswert fehlt";
  if (s.temperature>=l.temperature) return "Warnung: ESP warm";
  if (s.heap<l.heap) return "Warnung: wenig freier Speicher";
  if (s.rssi<l.rssi) return "Warnung: WLAN schwach";
  if (!std::isfinite(s.bus_age) || s.bus_age>l.bus_age) return "Warnung: kein aktuelles gueltiges Telegramm";
  if (s.bad_recent) return "Warnung: Busfehler kuerzlich";
  if (s.clips_recent || (std::isfinite(s.peak) && s.peak>=l.peak)) return "Warnung: Audio uebersteuert oder wenig Reserve";
  if (std::isfinite(s.noise) && s.noise>l.noise) return "Warnung: Ruhepegel hoch";
  if (s.testing) return "Warnung: Selbsttest laeuft";
  if (!s.selftest_passed) return "Warnung: Selbsttest noch offen";
  return "OK";
}
// 8 TX-DMA-Blöcke: 16 geschriebene Nullblöcke und eine Sekunde Abstand
// verhindern, dass ein Testton beim späteren Einschalten im DMA übrig bleibt.
inline bool playback_safe(bool testing, uint32_t silent_blocks, uint32_t now,
                          uint32_t blocked_until, uint32_t audio_ms) {
  return !testing && silent_blocks>=16 && int32_t(now-blocked_until)>=0 &&
         uint32_t(now-audio_ms)<100;
}
inline float dbfs(double linear) { return float(20*std::log10(std::max(linear,1.0/32768))); }
// Nur Summen und Extrema. Kein Verlauf, keine Aufnahme; Fenster wird im RAM verworfen.
struct Level {
  double square=0; uint32_t count=0, clipped=0; int peak=0;
  void add(int16_t v) {
    const int a=std::abs(int(v)); peak=std::max(peak,a);
    square+=double(v)*v; ++count; if (a>=32760) ++clipped;
  }
  float rms() const { return count ? dbfs(std::sqrt(square/count)/32768):NAN; }
  float maximum() const { return count ? dbfs(peak/32768.0):NAN; }
};
// 1 kHz bei 16 kHz, -18.06 dBFS Spitze / -21.07 dBFS RMS.
inline int16_t tone(uint32_t index) {
  constexpr double pi=3.14159265358979323846;
  return int16_t(std::lround(4096*std::sin(2*pi*(index%16)/16)));
}
struct ToneCheck {
  Level level; uint32_t crossings=0, samples=0; int last=0;
  void add(int16_t v) {
    level.add(v); if (samples && last<=0 && v>0) ++crossings;
    last=v; ++samples;
  }
  float frequency() const { return samples ? crossings*16000.0f/samples:NAN; }
  bool ok() const { return samples>=8000 && level.rms()>-23 && level.rms()<-19 &&
                          frequency()>970 && frequency()<1030 && !level.clipped; }
};
}
