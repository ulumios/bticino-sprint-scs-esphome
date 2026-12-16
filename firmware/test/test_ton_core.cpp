#include "../components/scs_ton_i2s/ton_core.h"
#include <cassert>
#include <cstring>
#include <iostream>
#include <vector>
using namespace scs_ton_core;

static double level(unsigned rate,double hz) {
  Decimator d; d.configure(rate);
  double sum=0; size_t n=0;
  for (unsigned i=0;i<64000;++i) {
    int16_t out;
    const uint16_t x=std::lround(1600+200*std::sin(2*3.141592653589793*hz*i/64000));
    if (d.feed(x,out) && i>32000) { sum+=std::pow(out/8.0-1600,2); ++n; }
  }
  return std::sqrt(sum/n);
}
static void message(EdgeDecoder &d,const std::vector<uint8_t> &bytes,uint32_t offset,
                    std::vector<Telegram> &found) {
  auto emit=[&](const Telegram &t,uint32_t,uint32_t) { found.push_back(t); };
  for (size_t j=0;j<bytes.size();++j) {
    uint32_t t=offset+j*1110;
    d.pulse(t,35,emit);
    for (unsigned bit=0;bit<8;++bit) if (!(bytes[j]&(1<<bit))) d.pulse(t+(bit+1)*104,35,emit);
  }
}
int main(int argc,char **) {
  // Shared golden frame for Python wire-format test.
  uint8_t h[HEADER_SIZE]; header(h,'A',4,0x12345678,0x0102030405060708ULL,0x1122334455667788ULL);
  assert(std::memcmp(h,"SCT1A\1\0\0",8)==0);
  assert(h[8]==4 && h[12]==0x78 && h[19]==5 && h[24]==0x88);
  if (argc>1) { std::cout.write(reinterpret_cast<char *>(h),sizeof(h)); return 0; }
  for (unsigned rate : {8000u,16000u}) {
    Decimator d; d.configure(rate);
    size_t n=0;
    for (unsigned i=0;i<64000;++i) { int16_t x; if(d.feed(1729,x)) { assert(x==1729*8); ++n; } }
    assert(n==rate-((255-1)/(64000/rate)));
    assert(std::abs(level(rate,1000)-200/std::sqrt(2))<1.0);
    // Above Nyquist would alias; FIR must suppress it below 1% of passband.
    assert(level(rate,rate*0.75)<level(rate,1000)*0.01);
    d.reset();
    int16_t x; assert(!d.feed(4095,x));
  }
  const std::vector<uint8_t> bytes={0xA8,0x91,0x02,0x60,0x08,0xFB,0xA3};
  std::vector<Telegram> found;
  EdgeDecoder d;
  message(d,bytes,0,found);
  message(d,bytes,10000,found); // repeats are not collapsed
  d.finish([&](const Telegram&t,uint32_t,uint32_t){found.push_back(t);});
  assert(found.size()==2 && std::strcmp(found[0].check(),"ok")==0);
  assert(found[0].size==7 && found[0].bytes[1]==0x91);
  found.clear(); d=EdgeDecoder{};
  auto bad=bytes; bad[5]^=1;
  message(d,bad,0,found); d.finish([&](const Telegram&t,uint32_t,uint32_t){found.push_back(t);});
  assert(std::strcmp(found[0].check(),"bad_xor")==0);
  found.clear(); d=EdgeDecoder{};
  message(d,{0xA5},0,found); d.finish([&](const Telegram&t,uint32_t,uint32_t){found.push_back(t);});
  assert(std::strcmp(found[0].check(),"ack")==0);
  d=EdgeDecoder{};
  auto ignore=[](const Telegram&,uint32_t,uint32_t){};
  d.pulse(0,5,ignore); d.pulse(9*104,35,ignore); d.finish_byte();
  assert(std::strcmp(d.result.check(),"timing_error")==0);
  found.clear(); d=EdgeDecoder{};
  message(d,std::vector<uint8_t>(20,0),0,found); d.finish_byte();
  assert(std::strcmp(d.result.check(),"overflow")==0);
  // Extended telegram and zero checksum are handled independently of payload text formatting.
  found.clear(); d=EdgeDecoder{};
  message(d,{0xA8,1,2,3,4,5,6,7,8,8,0xA3},0,found);
  d.finish([&](const Telegram&t,uint32_t,uint32_t){found.push_back(t);});
  assert(std::strcmp(found[0].check(),"ok")==0);
  std::cout << "OK: DC, FIR passband/alias rejection at 8/16k, frame, RX repeats/XOR/ACK/timing/overflow/extended\n";
}
