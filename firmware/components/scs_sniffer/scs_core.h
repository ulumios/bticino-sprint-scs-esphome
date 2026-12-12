// SCS bus sniffer core: pulse detection on raw ADC samples and SCS byte/telegram decoding.
// Pure C++ (no ESP-IDF), so it can be unit-tested on a PC.
//
// SCS bit timing (from the open reverse-engineering of BTicino SCS):
//   - 9600 bit/s, one bit cell = 104 us
//   - logical 0 = "dominant" bit = voltage dip of ~35 us at the start of the cell
//   - logical 1 = "released" (no dip)
//   - UART-like frame: start bit (dip), 8 data bits LSB first, stop bit (no dip)
//   - bytes of one telegram follow each other with a short extra gap (~70 us)
//   - telegram: A8 P0 P1 P2 P3 XOR A3 (or 11 bytes extended), acknowledge = single A5
#pragma once

#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdint>

namespace scs_core {

static constexpr float CELL_US = 104.0f;
static constexpr float TOL_US = 26.0f;         // allowed timing error of a dip against its cell start
static constexpr float MSG_GAP_US = 260.0f;    // extra gap after a byte that ends a telegram
static constexpr float BURST_END_US = 1500.0f; // silence after which a burst is decoded
static constexpr float PULSE_MIN_US = 12.0f;   // plausible dip width
static constexpr float PULSE_MAX_US = 80.0f;
static constexpr float LONG_DIP_US = 2000.0f;  // longer dips re-baseline (load change, not data)
static constexpr size_t MAX_PULSES = 768;
static constexpr size_t MAX_BYTES = 16;

struct Telegram {
  uint8_t bytes[MAX_BYTES];
  uint8_t len;
  bool timing_error;  // a dip that did not fit the bit grid, or a dip in the stop bit
  bool overflow;      // byte or pulse buffer exhausted; never a valid telegram
};

enum class Check : uint8_t { OK, ACK, BAD_XOR, BAD_FORMAT, TIMING_ERROR, OVERFLOW };

inline Check check(const Telegram &t) {
  if (t.overflow)
    return Check::OVERFLOW;
  if (t.timing_error)
    return Check::TIMING_ERROR;
  if (t.len == 1 && t.bytes[0] == 0xA5)
    return Check::ACK;
  if ((t.len == 7 || t.len == 11) && t.bytes[0] == 0xA8) {
    uint8_t x = 0;
    for (int i = 1; i < t.len - 2; i++)
      x ^= t.bytes[i];
    if (x != t.bytes[t.len - 2])
      return Check::BAD_XOR;
    return t.bytes[t.len - 1] == 0xA3 ? Check::OK : Check::BAD_FORMAT;
  }
  return Check::BAD_FORMAT;
}

inline const char *check_name(Check c) {
  switch (c) {
    case Check::OK: return "OK";
    case Check::ACK: return "QUITTUNG";
    case Check::BAD_XOR: return "PRUEFSUMME FALSCH";
    case Check::TIMING_ERROR: return "TIMINGFEHLER";
    case Check::OVERFLOW: return "PUFFERUEBERLAUF";
    default: return "FORMAT?";
  }
}

// Decode one burst. t[] are the start times of plausible dips in microseconds, ascending.
// emit(const Telegram&) is called for every telegram found in the burst.
template<typename F> inline void decode_burst(const float *t, size_t n, F emit) {
  Telegram cur{};
  bool open = false;
  size_t i = 0;
  while (i < n) {
    if (!open) {
      cur = Telegram{};
      open = true;
    }
    const float t0 = t[i];  // start bit
    uint8_t value = 0;
    size_t j = i + 1;
    for (int bit = 0; bit < 8; bit++) {
      const float cs = t0 + (bit + 1) * CELL_US;
      while (j < n && t[j] < cs - TOL_US) {
        cur.timing_error = true;
        j++;
      }
      if (j < n && std::fabs(t[j] - cs) <= TOL_US) {
        j++;  // dip -> bit 0
      } else {
        value |= static_cast<uint8_t>(1u << bit);
      }
    }
    const float stop = t0 + 9 * CELL_US;
    while (j < n && t[j] < stop - TOL_US) {
      cur.timing_error = true;
      j++;
    }
    if (j < n && std::fabs(t[j] - stop) <= TOL_US) {
      cur.timing_error = true;  // stop bit must be released
      j++;
    }
    if (cur.len < MAX_BYTES) {
      cur.bytes[cur.len++] = value;
    } else {
      cur.overflow = true;
    }
    const float next = t0 + 10 * CELL_US;
    while (j < n && t[j] < next - TOL_US) {
      cur.timing_error = true;
      j++;
    }
    if (j >= n)
      break;
    if (t[j] - next > MSG_GAP_US) {
      emit(cur);
      open = false;
    }
    i = j;
  }
  if (open)
    emit(cur);
}

// Owned by the sampling task. Transfer/reset the WHOLE snapshot at a frame boundary.
struct Stats {
  uint32_t pulses{0};       // plausible data dips
  uint32_t other_dips{0};   // dips with implausible width
  uint32_t long_dips{0};    // re-baselined level changes
  uint32_t depth_sum{0};    // sum of dip depths (raw counts) of plausible dips
  uint32_t width_sum{0};    // sum of dip widths (samples) of plausible dips
  uint32_t telegrams{0};
  int32_t baseline{0};      // idle level at snapshot time
  int32_t min_seen{4095};   // deepest sample since last reset
};

class Detector {
 public:
  void set_threshold(uint16_t counts) { this->thr_.store(counts < 4 ? 4 : counts); }
  void set_us_per_sample(float us) { this->us_per_sample_.store(us); }
  float us_per_sample() const { return this->us_per_sample_.load(); }
  Stats &stats() { return this->stats_; }
  bool pulse_started() const { return this->started_; }
  uint16_t threshold() const { return this->thr_.load(); }
  // Sampling task only: no telegram may span a discontinuity in the ADC stream.
  void discard_burst() {
    this->np_ = 0;
    this->burst_overflow_ = false;
    this->in_pulse_ = this->started_ = false;
    this->base_q8_ = -1;
    this->resync_ = true;
    this->last_end_ = this->n_;
  }

  // Feed one raw ADC sample. emit(const Telegram&) is called for decoded telegrams.
  template<typename F> void feed(uint16_t x, F emit) {
    this->started_ = false;
    const int32_t xi = x;
    if (this->base_q8_ < 0)
      this->base_q8_ = xi << 8;
    const int32_t base = this->base_q8_ >> 8;
    const int32_t thr = this->thr_.load(std::memory_order_relaxed);
    // Latch once for the whole burst, never derive timing from DMA drain throughput.
    if (this->np_ == 0 && !this->in_pulse_)
      this->burst_us_ = this->us_per_sample_.load(std::memory_order_relaxed);
    const float us = this->burst_us_;

    if (xi < this->stats_.min_seen)
      this->stats_.min_seen = xi;

    if (!this->in_pulse_) {
      if (xi < base - thr) {
        this->in_pulse_ = true;
        this->started_ = true;
        this->pulse_start_ = this->n_;
        this->pulse_min_ = xi;
      } else {
        // slow baseline tracking (time constant ~ 4096 samples)
        this->base_q8_ += ((xi << 8) - this->base_q8_) >> 12;
      }
    } else {
      if (xi < this->pulse_min_)
        this->pulse_min_ = xi;
      const uint64_t len = this->n_ - this->pulse_start_;
      if (xi > base - thr / 2) {
        this->in_pulse_ = false;
        this->end_pulse_(len, base, us);
      } else if (len * us > LONG_DIP_US) {
        // level changed for a long time: follow it, this is not data
        this->in_pulse_ = false;
        this->base_q8_ = xi << 8;
        this->stats_.long_dips++;
        this->discard_burst();
      }
    }

    if (this->resync_ && !this->in_pulse_ && (this->n_ - this->last_end_) * us > BURST_END_US)
      this->resync_ = false;
    if (this->np_ > 0 && !this->in_pulse_ && (this->n_ - this->last_end_) * us > BURST_END_US) {
      decode_burst(this->pulses_, this->np_, [&](const Telegram &tg) {
        this->stats_.telegrams++;
        Telegram checked = tg;
        checked.overflow |= this->burst_overflow_;
        emit(checked);
      });
      this->np_ = 0;
      this->burst_overflow_ = false;
    }
    this->stats_.baseline = this->base_q8_ < 0 ? xi : this->base_q8_ >> 8;
    this->n_++;
  }

 protected:
  void end_pulse_(uint64_t len, int32_t base, float us) {
    this->last_end_ = this->n_;
    const float width_us = len * us;
    if (width_us < PULSE_MIN_US || width_us > PULSE_MAX_US) {
      this->stats_.other_dips++;
      return;
    }
    this->stats_.pulses++;
    this->stats_.depth_sum += static_cast<uint32_t>(base - this->pulse_min_);
    this->stats_.width_sum += static_cast<uint32_t>(len);
    if (this->resync_) return;  // discard the tail too; resume only after burst silence
    if (this->np_ == 0)
      this->burst_start_ = this->pulse_start_;
    if (this->np_ < MAX_PULSES)
      this->pulses_[this->np_++] = (this->pulse_start_ - this->burst_start_) * us;
    else
      this->burst_overflow_ = true;
  }

  std::atomic<uint16_t> thr_{40};
  std::atomic<float> us_per_sample_{2.5f};
  Stats stats_;
  int32_t base_q8_{-1};
  bool in_pulse_{false};
  bool started_{false};
  uint64_t n_{0};
  uint64_t pulse_start_{0};
  int32_t pulse_min_{4095};
  uint64_t last_end_{0};
  uint64_t burst_start_{0};
  float pulses_[MAX_PULSES];
  size_t np_{0};
  bool burst_overflow_{false};
  bool resync_{false};
  float burst_us_{2.5f};
};

}  // namespace scs_core
