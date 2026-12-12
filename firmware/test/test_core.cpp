// Host test for scs_core.h: g++ -std=c++17 -O2 -I../components/scs_sniffer test_core.cpp -o t && ./t
#include "scs_core.h"

#include <cstdio>
#include <algorithm>
#include <random>
#include <string>
#include <vector>

using namespace scs_core;

// Build the dip start times (us) for a byte sequence, like the bus would send it.
static void encode(const std::vector<uint8_t> &bytes, float t, std::vector<float> &dips, float jitter,
                   std::mt19937 &rng) {
  std::uniform_real_distribution<float> j(-jitter, jitter);
  for (size_t b = 0; b < bytes.size(); b++) {
    dips.push_back(t + j(rng));  // start bit
    for (int bit = 0; bit < 8; bit++)
      if (!(bytes[b] >> bit & 1))
        dips.push_back(t + (bit + 1) * CELL_US + j(rng));
    t += 10 * CELL_US + 70.0f;  // stop bit + inter-byte gap
  }
}

static std::string hex(const Telegram &t) {
  std::string s;
  char buf[4];
  for (int i = 0; i < t.len; i++) {
    snprintf(buf, sizeof(buf), "%02X ", t.bytes[i]);
    s += buf;
  }
  return s;
}

static bool equals(const Telegram &t, const std::vector<uint8_t> &expected) {
  return t.len == expected.size() && std::equal(expected.begin(), expected.end(), t.bytes);
}

static std::vector<Telegram> decode(const std::vector<uint8_t> &bytes, std::mt19937 &rng,
                                    bool bad_timing = false) {
  std::vector<float> dips;
  encode(bytes, 0, dips, 0, rng);
  if (bad_timing) {
    dips.push_back(9 * CELL_US);  // forbidden dominant stop bit; payload stays unchanged
    std::sort(dips.begin(), dips.end());
  }
  std::vector<Telegram> out;
  decode_burst(dips.data(), dips.size(), [&](const Telegram &tg) { out.push_back(tg); });
  return out;
}

static std::vector<Telegram> feed_wave(Detector &d, const std::vector<float> &dips,
                                      float gap_at = -1, bool change_clock = false) {
  const float us = 2.5f;
  std::vector<Telegram> out;
  size_t di = 0;
  bool changed = false, discarded = false;
  for (size_t n = 0; n * us < dips.back() + 3000; n++) {
    const float t = n * us;
    if (gap_at >= 0 && t >= gap_at && !discarded) {
      d.discard_burst();
      discarded = true;
    }
    if (change_clock && t > dips.front() + 500 && !changed) {
      d.set_us_per_sample(1.0f);  // must not affect a burst already being captured
      changed = true;
    }
    while (di < dips.size() && t >= dips[di] + 35) di++;
    const bool low = di < dips.size() && t >= dips[di] && t < dips[di] + 35;
    d.feed(low ? 1440 : 1560, [&](const Telegram &tg) { out.push_back(tg); });
  }
  return out;
}

int main() {
  std::mt19937 rng(42);
  int fails = 0;
  const std::vector<uint8_t> open_door = {0xA8, 0x96, 0xA1, 0x6F, 0xA4, 0xFC, 0xA3};
  const std::vector<uint8_t> release = {0xA8, 0x96, 0xA1, 0x6F, 0xA0, 0xF8, 0xA3};
  const std::vector<uint8_t> ring = {0xA8, 0x91, 0x02, 0x60, 0x08, 0xFB, 0xA3};
  const std::vector<uint8_t> floor = {0xA8, 0xB5, 0x02, 0x60, 0x08, 0xDF, 0xA3};

  // 1) decoder on ideal + jittered dip times, three copies separated by 2 ms
  {
    std::vector<float> dips;
    float t = 0;
    for (int k = 0; k < 3; k++) {
      encode(open_door, t, dips, 8.0f, rng);
      t += 7 * 1110 + 2000;
    }
    std::vector<Telegram> out;
    decode_burst(dips.data(), dips.size(), [&](const Telegram &tg) { out.push_back(tg); });
    printf("decoder: %zu telegrams\n", out.size());
    for (auto &tg : out)
      printf("  %s[%s]%s\n", hex(tg).c_str(), check_name(check(tg)), tg.timing_error ? " timing" : "");
    if (out.size() != 3)
      fails++;
    for (auto &tg : out)
      if (check(tg) != Check::OK || !equals(tg, open_door))
        fails++;
  }

  // 2) full pipeline on synthetic ADC samples: 400 kS/s, idle ~1560 counts, dips of 120 counts, noise
  {
    const float fs = 400000.0f, us = 1e6f / fs;
    std::normal_distribution<float> noise(0.0f, 6.0f);
    std::vector<float> dips;
    encode(open_door, 3000.0f, dips, 3.0f, rng);
    encode(release, 3000.0f + 7 * 1110 + 5000, dips, 3.0f, rng);
    const size_t total = static_cast<size_t>((dips.back() + 6000.0f) / us);
    Detector d;
    d.set_us_per_sample(us);
    d.set_threshold(45);
    std::vector<Telegram> out;
    size_t di = 0;
    for (size_t n = 0; n < total; n++) {
      const float t = n * us;
      while (di < dips.size() && t > dips[di] + 35.0f)
        di++;
      bool low = di < dips.size() && t >= dips[di] && t < dips[di] + 35.0f;
      float v = 1560.0f + noise(rng) - (low ? 120.0f : 0.0f);
      d.feed(static_cast<uint16_t>(v), [&](const Telegram &tg) { out.push_back(tg); });
    }
    auto &s = d.stats();
    printf("pipeline: %zu telegrams, pulses=%u other=%u depth=%.1f width=%.1fus base=%d\n", out.size(),
           s.pulses, s.other_dips, s.depth_sum / (float) s.pulses,
           s.width_sum * us / s.pulses, s.baseline);
    for (auto &tg : out)
      printf("  %s[%s]%s\n", hex(tg).c_str(), check_name(check(tg)), tg.timing_error ? " timing" : "");
    if (out.size() != 2 || check(out[0]) != Check::OK || check(out[1]) != Check::OK)
      fails++;
    if (out.size() == 2 && (!equals(out[0], open_door) || !equals(out[1], release)))
      fails++;
  }

  // 3) acknowledge byte alone
  {
    std::vector<float> dips;
    encode({0xA5}, 0, dips, 0, rng);
    std::vector<Telegram> out;
    decode_burst(dips.data(), dips.size(), [&](const Telegram &tg) { out.push_back(tg); });
    printf("ack: %s[%s]\n", out.empty() ? "-" : hex(out[0]).c_str(), out.empty() ? "" : check_name(check(out[0])));
    if (out.size() != 1 || check(out[0]) != Check::ACK)
      fails++;
  }

  // Complete reference frames, through both the decoder and the ADC detector.
  for (const auto &expected : {open_door, release, ring, floor}) {
    const auto out = decode(expected, rng);
    if (out.size() != 1 || !equals(out[0], expected) || check(out[0]) != Check::OK) fails++;
    Detector d;
    std::vector<float> dips;
    encode(expected, 3000, dips, 0, rng);
    const auto sampled = feed_wave(d, dips);
    if (sampled.size() != 1 || !equals(sampled[0], expected) || check(sampled[0]) != Check::OK) fails++;
  }

  // XOR and both framing bytes, plus timing even when bytes and XOR are valid.
  for (size_t index : {size_t(0), size_t(5), size_t(6)}) {
    auto bad = open_door;
    bad[index] ^= 1;
    const auto out = decode(bad, rng);
    const Check expected = index == 5 ? Check::BAD_XOR : Check::BAD_FORMAT;
    if (out.size() != 1 || check(out[0]) != expected) fails++;
  }
  {
    const auto out = decode(open_door, rng, true);
    if (out.size() != 1 || !equals(out[0], open_door) || check(out[0]) != Check::TIMING_ERROR) fails++;
    Telegram ack{};
    ack.len = 1; ack.bytes[0] = 0xA5; ack.timing_error = true;
    if (check(ack) != Check::TIMING_ERROR) fails++;
    ack.overflow = true;
    if (check(ack) != Check::OVERFLOW) fails++;
  }

  // Byte boundary: MAX_BYTES fits, one more is explicitly invalid.
  for (size_t count : {MAX_BYTES, MAX_BYTES + 1}) {
    const auto out = decode(std::vector<uint8_t>(count, 0xFF), rng);
    if (out.size() != 1 || out[0].len != MAX_BYTES || out[0].overflow != (count > MAX_BYTES)) fails++;
    if (!out.empty() && count > MAX_BYTES && check(out[0]) != Check::OVERFLOW) fails++;
  }

  // Pulse boundary: separate short telegrams avoid confusing pulse and byte overflow.
  for (size_t count : {MAX_PULSES, MAX_PULSES + 1}) {
    Detector d;
    std::vector<float> dips;
    for (float t = 3000; dips.size() < count; t += 1400) encode({0xA5}, t, dips, 0, rng);
    dips.resize(count);
    const auto out = feed_wave(d, dips);
    if (out.empty()) fails++;
    for (const auto &tg : out)
      if (tg.overflow != (count > MAX_PULSES) ||
          (count > MAX_PULSES && check(tg) != Check::OVERFLOW)) fails++;
    if (d.stats().pulses != count) fails++;
  }

  // ADC gap discards the partial frame; the next full frame must recover.
  {
    Detector d;
    std::vector<float> dips;
    encode(open_door, 3000, dips, 0, rng);
    encode(release, 16000, dips, 0, rng);
    const auto out = feed_wave(d, dips, 6500);
    size_t valid = 0;
    for (const auto &tg : out) {
      if (check(tg) == Check::OK) {
        valid++;
        if (!equals(tg, release)) fails++;
      }
    }
    if (valid != 1) fails++;
  }
  {
    Detector d;
    std::vector<float> dips;
    encode(open_door, 3000, dips, 0, rng);
    const auto out = feed_wave(d, dips, -1, true);
    if (out.size() != 1 || !equals(out[0], open_door) || check(out[0]) != Check::OK) fails++;
    const Stats snapshot = d.stats();
    d.stats() = Stats{};
    if (snapshot.pulses != dips.size() || snapshot.width_sum != 14 * snapshot.pulses ||
        d.stats().pulses != 0 || d.stats().width_sum != 0 || d.stats().min_seen != 4095) fails++;
  }

  printf(fails ? "FAILED (%d)\n" : "ALL OK\n", fails);
  return fails ? 1 : 0;
}
