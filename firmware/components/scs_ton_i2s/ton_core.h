#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstddef>

namespace scs_ton_core {
constexpr size_t HEADER_SIZE = 32;
// Explizites Little-Endian-Format; niemals eine C++-Struktur direkt übertragen.
inline void le(uint8_t *p, uint64_t v, size_t n) {
  for (size_t i = 0; i < n; ++i) { p[i] = v & 255; v >>= 8; }
}
inline void header(uint8_t *p, char type, uint32_t len, uint32_t seq,
                   uint64_t us, uint64_t sample) {
  p[0]='S'; p[1]='C'; p[2]='T'; p[3]='1'; p[4]=type; p[5]=1;
  le(p+6, 0, 2); le(p+8, len, 4); le(p+12, seq, 4);
  le(p+16, us, 8); le(p+24, sample, 8);
}

// Übernommener v4-Filterkern: 64 kS/s → 8/16 kS/s, 255 Koeffizienten, DC-Verstärkung 1.
// Ausgabe dieses ungenutzten Altfilters: ADC-Zählwerte ×8 (Q3), ohne DC-Abzug.
// Faltung nur zu Ausgabezeitpunkten; etwa 2/4 Millionen Multiplikationen pro Sekunde.
class Decimator {
 public:
  static constexpr size_t N = 255;
  void configure(unsigned rate) {
    step_ = 64000 / rate;
    const double fc = 0.42 * rate / 64000.0;
    std::array<double, N> h{};
    double sum = 0;
    for (size_t i=0; i<N; ++i) {
      const double x = static_cast<double>(i) - (N-1)/2;
      const double sinc = x == 0 ? 2*fc : std::sin(2*PI*fc*x)/(PI*x);
      h[i] = sinc * (0.42 - 0.5*std::cos(2*PI*i/(N-1)) + 0.08*std::cos(4*PI*i/(N-1)));
      sum += h[i];
    }
    int32_t total=0;
    for (size_t i=0; i<N; ++i) { coeff_[i]=std::lround(h[i]/sum*(1<<20)); total+=coeff_[i]; }
    coeff_[N/2] += (1<<20)-total;
    reset();
  }
  void reset() { ring_.fill(0); pos_=count_=0; }
  bool feed(uint16_t raw, int16_t &out) {
    ring_[pos_]=raw; pos_=(pos_+1)%N; ++count_;
    // Einschwingdaten verwerfen, damit keine künstliche DC-Flanke entsteht.
    if (count_<N || count_%step_) return false;
    int64_t acc=0;
    for (size_t i=0,j=pos_; i<N; ++i,j=(j+1)%N) acc+=int64_t(ring_[j])*coeff_[i];
    out=static_cast<int16_t>(std::max<int64_t>(0,std::min<int64_t>(32760,(acc*8+(1<<19))>>20)));
    return true;
  }
  uint64_t input_count() const { return count_; }
 private:
  static constexpr double PI=3.14159265358979323846;
  std::array<int32_t,N> coeff_{};
  std::array<uint16_t,N> ring_{};
  size_t pos_{0};
  uint64_t count_{0};
  unsigned step_{8};
};
}  // namespace scs_ton_core

namespace scs_ton_core {
struct Telegram {
  std::array<uint8_t,16> bytes{};
  size_t size{0};
  bool timing_error{false}, overflow{false};
  const char *check() const {
    if (overflow) return "overflow";
    if (timing_error) return "timing_error";
    if (size==1 && bytes[0]==0xA5) return "ack";
    if ((size!=7 && size!=11) || bytes[0]!=0xA8 || bytes[size-1]!=0xA3) return "bad_format";
    uint8_t x=0;
    for (size_t i=1;i<size-2;++i) x^=bytes[i];
    return x==bytes[size-2] ? "ok" : "bad_xor";
  }
};
// Ein RMT-Empfang endet nach 1500 µs ohne Flanke. Wiederholungen nicht entfernen.
class EdgeDecoder {
 public:
  template<class F> void pulse(uint32_t us, uint32_t width, F emit) {
    if (!open_ || us-start_>=1014) {
      const bool boundary=open_ && us-start_>1300;
      finish_byte();
      if (boundary) { emit(result,first_,start_+1040); result=Telegram{}; }
      if (!result.size) first_=us;
      open_=true; start_=us; value_=255; seen_=0;
      if (width<12 || width>80) result.timing_error=true;
      return;
    }
    if (width<12 || width>80) result.timing_error=true;
    const uint32_t d=us-start_, slot=(d+52)/104;
    if (slot<1 || slot>8 || std::abs(int(d)-int(slot*104))>26 || (seen_&(1u<<slot))) {
      result.timing_error=true; return;
    }
    seen_|=1u<<slot; value_ &= ~(1u<<(slot-1));
  }
  void finish_byte() {
    if (!open_) return;
    if (result.size<result.bytes.size()) result.bytes[result.size++]=value_;
    else result.overflow=true;
    open_=false;
  }
  template<class F> void finish(F emit) {
    finish_byte();
    if (result.size) emit(result,first_,start_+1040);
  }
  Telegram result{};
 private:
  bool open_{false};
  uint32_t start_{0}, first_{0}, seen_{0};
  uint8_t value_{255};
};
}
