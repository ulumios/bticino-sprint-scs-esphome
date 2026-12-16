#pragma once
#include <cstdint>

namespace scs_codec_core {
// Zwei 32-Bit-I²S-Slots, nutzbares PCM im höchstwertigen Teil des linken Slots.
inline int16_t from_slot(int32_t value) {
  return static_cast<int16_t>(static_cast<uint32_t>(value) >> 16);
}
inline int32_t to_slot(int16_t value) { return int32_t(value) * 65536; }
inline int16_t from_le(uint8_t low, uint8_t high) {
  return static_cast<int16_t>(uint16_t(low) | (uint16_t(high) << 8));
}
}
