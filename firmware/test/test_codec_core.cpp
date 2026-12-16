#include "../components/scs_ton_i2s/codec_core.h"
#include <cassert>
#include <cstdint>
#include <iostream>

int main() {
  using namespace scs_codec_core;
  // Vollständiger 16-Bit-Wertebereich, einschließlich negativer Vollaussteuerung.
  for (int32_t x = -32768; x <= 32767; ++x) {
    const auto sample = int16_t(x);
    assert(from_slot(to_slot(sample)) == sample);
    assert(from_le(uint8_t(x), uint8_t(uint32_t(x) >> 8)) == sample);
  }
  assert(from_slot(INT32_MAX) == 32767);
  assert(from_slot(INT32_MIN) == -32768);
  assert(from_slot(65535) == 0);
  std::cout << "Codec-PCM: alle 65536 Werte korrekt\n";
}
