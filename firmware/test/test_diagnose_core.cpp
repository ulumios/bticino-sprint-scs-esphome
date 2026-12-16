#include "../components/scs_ton_i2s/diagnose_core.h"
#include <cassert>
#include <cstring>
#include <iostream>
using namespace scs_diagnose;
static bool prefix(const char *text, const char *want) { return std::strncmp(text,want,std::strlen(want))==0; }
int main() {
  Limits l;
  Health s; s.v3=3.3; s.input=18.4; s.temperature=50; s.rssi=-57;
  s.heap=70000; s.bus_age=1; s.noise=-70; s.peak=-18;
  s.codec=s.monitor=s.audio_fresh=s.selftest_passed=true;
  assert(std::strcmp(state(s,l),"OK")==0);
  const Health normal=s;
  s.selftest_passed=false; assert(prefix(state(s,l),"Warnung: Selbsttest"));
  s=normal; s.testing=true; assert(prefix(state(s,l),"Warnung: Selbsttest laeuft"));
  s=normal;
  for (float v : {2.9f,3.7f,NAN}) { s=normal; s.v3=v; assert(prefix(state(s,l),"Fehler:")); }
  for (float v : {3.05f,3.55f}) { s=normal; s.v3=v; assert(prefix(state(s,l),"Warnung:")); }
  for (float v : {3.1f,3.5f}) { s=normal; s.v3=v; assert(std::strcmp(state(s,l),"OK")==0); }
  for (float v : {9.9f,22.1f,NAN}) { s=normal; s.input=v; assert(prefix(state(s,l),"Fehler:")); }
  for (float v : {15.9f,20.1f}) { s=normal; s.input=v; assert(prefix(state(s,l),"Warnung:")); }
  s=normal; s.codec=false; s.rssi=-90; assert(prefix(state(s,l),"Fehler: Codec"));
  s=normal; s.monitor=false; assert(prefix(state(s,l),"Fehler:"));
  s=normal; s.audio_fresh=false; assert(prefix(state(s,l),"Fehler:"));
  s=normal; s.selftest_failed=true; assert(prefix(state(s,l),"Fehler:"));
  s=normal; s.temperature=75; assert(prefix(state(s,l),"Warnung:"));
  s.temperature=90; assert(prefix(state(s,l),"Fehler:"));
  s=normal; s.temperature=NAN; assert(prefix(state(s,l),"Warnung:"));
  s=normal; s.rssi=-76; assert(prefix(state(s,l),"Warnung:"));
  s=normal; s.heap=29999; assert(prefix(state(s,l),"Warnung:"));
  s.heap=15999; assert(prefix(state(s,l),"Fehler:"));
  s=normal; s.bus_age=NAN; assert(prefix(state(s,l),"Warnung:"));
  s.bus_age=601; assert(prefix(state(s,l),"Warnung:"));
  s=normal; s.bad_recent=1; assert(prefix(state(s,l),"Warnung:"));
  s=normal; s.clips_recent=1; assert(prefix(state(s,l),"Warnung:"));
  s=normal; s.peak=-1; assert(prefix(state(s,l),"Warnung:"));
  s=normal; s.noise=-39; assert(prefix(state(s,l),"Warnung:"));
  l.v3_min=l.v3_max; assert(prefix(state(normal,l),"Fehler: Grenzwerte"));
  l={}; l.bus_age=1000; s=normal; s.bus_age=900; assert(std::strcmp(state(s,l),"OK")==0);
  assert(playback_safe(false,16,2000,1999,1990));
  assert(!playback_safe(true,100,2000,0,1990));
  assert(!playback_safe(false,15,2000,0,1990));
  assert(!playback_safe(false,100,2000,2001,1990));
  assert(!playback_safe(false,100,2000,0,1900));
  assert(playback_safe(false,16,20,10,0xfffffff0)); // millis wrap
  Level clip; clip.add(-32768); clip.add(32767); assert(clip.clipped==2 && clip.maximum()>-0.01);
  Level silence; for(int j=0;j<16000;++j) silence.add(0); assert(std::isfinite(silence.rms()) && silence.rms()<-90);
  ToneCheck valid, wrong_frequency, wrong_level, muted;
  for (uint32_t j=0;j<16384;++j) {
    valid.add(tone(j)); wrong_frequency.add(tone(j*2)); wrong_level.add(tone(j)/4); muted.add(0);
  }
  assert(valid.ok()); assert(!wrong_frequency.ok()); assert(!wrong_level.ok()); assert(!muted.ok());
  assert(!ToneCheck{}.ok());
  std::cout << "Diagnose: Grenzwerte, Prioritaet, fehlende Werte, Clipping und Testton OK\n";
}
