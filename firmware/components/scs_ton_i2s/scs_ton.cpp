#include "scs_ton.h"
#include "codec_core.h"
#include "esphome/core/log.h"
#include "esphome/core/hal.h"
#include <esp_timer.h>
#include <esp_system.h>
#include <esp_heap_caps.h>
#include <lwip/sockets.h>
#include <fcntl.h>
#include <cerrno>
#include <cstdio>
#include <cinttypes>
#include <cstring>
#include <algorithm>

namespace esphome { namespace scs_ton_i2s {
static const char *const TAG="scs_ton_i2s";

static bool driver_ok(esp_err_t err,const char *step) {
  if (err==ESP_OK) return true;
  ESP_LOGE(TAG,"%s: %s",step,esp_err_to_name(err));
  return false;
}

bool ScsTon::codec_init() {
  // Takt aus SCLK, 32 Bit je Slot. 64 Fs × 4 = 256 Fs intern.
  // Registerbezug und Quellen stehen in firmware/V3-AUDIO.md.
  if (!write_byte(0x00,0x1f)) return false;
  delay(20);
  const uint8_t init[][2]={{0x00,0x00},{0x01,0xbf},{0x02,0x10},{0x03,0x10},
    {0x04,0x20},{0x05,0x00},{0x06,0x03},{0x07,0x00},{0x08,0xff},
    {0x09,0x10},{0x0a,0x10},{0x0d,0x01},{0x0e,0x02},{0x12,0x02},
    {0x13,0x00},{0x14,uint8_t(0x10+int(pga_db_/3))},{0x16,0x00},
    {0x17,0xbf},{0x18,0x00},{0x1c,0x6a},{0x31,0x60},{0x32,0x80},
    {0x37,0x08},{0x00,0x80}};
  codec_ready_=false;
  for (const auto &reg:init) if (!write_byte(reg[0],reg[1])) return false;
  codec_ready_=true;
  return true;
}
bool ScsTon::set_pga_db(float v) {
  if (enabled_ || testing_ || !std::isfinite(v) || v<0 || v>30 || std::fmod(v,3.0f)!=0) return false;
  if (codec_ready_ && !write_byte(0x14,uint8_t(0x10+int(v/3)))) return false;
  pga_db_=v; return true;
}
void ScsTon::set_speaking(bool v) {
  speaking_=false;
  if (playback_q_) xQueueReset(playback_q_);
  playback_fill_=0;
  if (!codec_ready_) return;
  const bool allow=v && scs_diagnose::playback_safe(testing_,silent_blocks_,millis(),playback_block_until_,audio_ms_) &&
      playback_allowed_ && enabled_ && ready_ && client_>=0 && !fault_;
  if (allow) {
    if (!write_byte(0x12,0x00) || !write_byte(0x13,0x10) || !write_byte(0x31,0x00)) {
      fault_=true; return;
    }
    speaking_=true;
  } else {
    if (!write_byte(0x31,0x60) || !write_byte(0x12,0x02)) fault_=true;
  }
}
void ScsTon::receive_playback() {
  if (client_<0) return;
  uint8_t bytes[512];
  const int got=recv(client_,bytes,sizeof(bytes),MSG_DONTWAIT);
  if (!got || (got<0 && errno!=EAGAIN && errno!=EWOULDBLOCK)) { close_client(); return; }
  if (got<0) return;
  // Stufe 1 verwirft alle Rückdaten. Stufe 2 akzeptiert nur freigegebene PCM-Daten.
  if (!speaking_) return;
  for (int j=0;j<got;++j) {
    playback_bytes_[playback_fill_++]=bytes[j];
    if (playback_fill_==512) {
      Audio a{};
      for (size_t k=0;k<256;++k) a.data[k]=scs_codec_core::from_le(playback_bytes_[2*k],playback_bytes_[2*k+1]);
      if (xQueueSend(playback_q_,&a,0)!=pdTRUE) { fault_=true; set_speaking(false); return; }
      playback_fill_=0;
    }
  }
}

void ScsTon::setup() {
  codec_probe(); last_probe_=millis();
  audio_q_=xQueueCreate(20,sizeof(Audio));
  event_q_=xQueueCreate(64,sizeof(Event));
  rx_q_=xQueueCreate(4,sizeof(RxDone));
  playback_q_=xQueueCreate(4,sizeof(Audio));
  if (!audio_q_ || !event_q_ || !rx_q_ || !playback_q_ ||
      xTaskCreatePinnedToCore(worker_entry,"ton_i2s",12288,this,1,&task_,1)!=pdPASS) {
    ESP_LOGE(TAG,"Kein Speicher fuer Tonmessung"); fault_=true;
  }
}

void ScsTon::start() {
  if (enabled_) return;
  if (!ready_ || fault_ || testing_) return;
  xQueueReset(audio_q_); xQueueReset(event_q_); xQueueReset(playback_q_);
  session_=esp_timer_get_time(); session_nonce_=esp_random(); deadline_=session_+599000000ULL;
  ++stream_generation_; enabled_=true;
}
void ScsTon::stop() {
  set_speaking(false);
  enabled_=false; streaming_=false;
  close_client();
  if (server_>=0) { ::close(server_); server_=-1; }
}
void ScsTon::event(const char *json, uint64_t us) {
  if (!enabled_) return;
  Event e{}; e.us=us;
  if (strlen(json)>=sizeof(e.json)) { ++lost_ev_; fault_=true; return; }
  memcpy(e.json,json,strlen(json)+1);
  if (xQueueSend(event_q_,&e,0)!=pdTRUE) { ++lost_ev_; ++over_; fault_=true; }
}
void ScsTon::mark(const char *label) {
  // Nur feste, in der Firmware definierte Markierungen, kein freier Nutzertext.
  char s[120]; snprintf(s,sizeof(s),"{\"kind\":\"mark\",\"label\":\"%s\"}",label);
  event(s,esp_timer_get_time());
}
bool ScsTon::audio_overflow(i2s_chan_handle_t,i2s_event_data_t *,void *arg) {
  static_cast<ScsTon *>(arg)->adc_gap_.store(true); return false;
}
bool ScsTon::rx_done(rmt_channel_handle_t,const rmt_rx_done_event_data_t *data,void *arg) {
  auto *self=static_cast<ScsTon *>(arg);
  if (!self->monitoring_) return false;
  auto &d=self->isr_copy_;
  d.end_us=esp_timer_get_time();
  d.n=std::min(data->num_symbols,d.symbols.size());
  memcpy(d.symbols.data(),data->received_symbols,d.n*sizeof(rmt_symbol_word_t));
  bool has_low=false;
  for (size_t i=0;i<d.n;++i) {
    const auto &s=d.symbols[i];
    if ((!s.level0 && s.duration0) || (!s.level1 && s.duration1)) { has_low=true; break; }
  }
  BaseType_t wake=pdFALSE;
  if (data->num_symbols>d.symbols.size() ||
      (has_low && xQueueSendFromISR(self->rx_q_,&d,&wake)!=pdTRUE)) {
    ++self->dropped_telegrams_; ++self->lost_ev_; ++self->over_; self->fault_=true;
  }
  // Der neue IDF-RMT-Empfänger kann im Interrupt erneut gestartet werden.
  // Bei 10 ms Telegrammabstand bleiben teils nur 2 ms Pause.
  if (self->monitoring_ && !self->fault_) {
    rmt_receive_config_t rx{}; rx.signal_range_min_ns=1000; rx.signal_range_max_ns=1500000;
    if (rmt_receive(self->rmt_,self->symbols_.data(),sizeof(self->symbols_),&rx)!=ESP_OK) self->fault_=true;
  }
  return wake==pdTRUE;
}
bool ScsTon::acquire() {
  // I²S1 ist ausschließlich für diesen Codec reserviert; ADC GPIO34 bleibt frei.
  i2s_chan_config_t channel=I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_1,I2S_ROLE_MASTER);
  channel.auto_clear=true; channel.dma_desc_num=8; channel.dma_frame_num=256;
  if (!driver_ok(i2s_new_channel(&channel,&audio_tx_,&audio_rx_),"i2s_new_channel")) return false;
  i2s_std_config_t c{};
  c.clk_cfg=I2S_STD_CLK_DEFAULT_CONFIG(rate_);
  c.slot_cfg=I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT,I2S_SLOT_MODE_STEREO);
  c.gpio_cfg.mclk=I2S_GPIO_UNUSED; c.gpio_cfg.bclk=GPIO_NUM_17; c.gpio_cfg.ws=GPIO_NUM_16;
  c.gpio_cfg.dout=GPIO_NUM_21; c.gpio_cfg.din=GPIO_NUM_35;
  if (!driver_ok(i2s_channel_init_std_mode(audio_tx_,&c),"i2s_tx_init") ||
      !driver_ok(i2s_channel_init_std_mode(audio_rx_,&c),"i2s_rx_init")) return false;
  i2s_event_callbacks_t cb{}; cb.on_recv_q_ovf=audio_overflow;
  if (!driver_ok(i2s_channel_register_event_callback(audio_rx_,&cb,this),"i2s_overflow")) return false;
  if (!driver_ok(i2s_channel_enable(audio_tx_),"i2s_tx_enable")) return false;
  audio_tx_enabled_=true;
  if (!driver_ok(i2s_channel_enable(audio_rx_),"i2s_rx_enable")) return false;
  audio_rx_enabled_=true;
  rmt_rx_channel_config_t rc{};
  rc.gpio_num=GPIO_NUM_26; rc.clk_src=RMT_CLK_SRC_DEFAULT; rc.resolution_hz=1000000;
  rc.mem_block_symbols=192; rc.intr_priority=0;
  if (!driver_ok(rmt_new_rx_channel(&rc,&rmt_),"rmt_new_rx_channel")) return false;
  rmt_rx_event_callbacks_t rcb{}; rcb.on_recv_done=rx_done;
  if (!driver_ok(rmt_rx_register_event_callbacks(rmt_,&rcb,this),"rmt_rx_register_event_callbacks")) return false;
  if (!driver_ok(rmt_enable(rmt_),"rmt_enable")) return false;
  rmt_enabled_=true;
  rmt_receive_config_t rx{}; rx.signal_range_min_ns=1000; rx.signal_range_max_ns=1500000;
  if (!driver_ok(rmt_receive(rmt_,symbols_.data(),sizeof(symbols_),&rx),"rmt_receive")) return false;
  return true;
}
void ScsTon::release() {
  ready_=false;
  if (audio_rx_) {
    if (audio_rx_enabled_) i2s_channel_disable(audio_rx_);
    i2s_del_channel(audio_rx_); audio_rx_=nullptr; audio_rx_enabled_=false;
  }
  if (audio_tx_) {
    if (audio_tx_enabled_) i2s_channel_disable(audio_tx_);
    i2s_del_channel(audio_tx_); audio_tx_=nullptr; audio_tx_enabled_=false;
  }
  if (rmt_) {
    if (rmt_enabled_) rmt_disable(rmt_);
    rmt_del_channel(rmt_); rmt_=nullptr; rmt_enabled_=false;
  }

}
void ScsTon::worker_entry(void *arg) { static_cast<ScsTon *>(arg)->worker(); }
void ScsTon::worker() {
  // 256 Rahmen à zwei 32-Bit-Slots: BCLK = 64 × Fs, PCM wird auf 16 Bit gekürzt.
  std::array<int32_t,512> dma{}, tx{};
  for (;;) {
    ulTaskNotifyTake(pdTRUE,portMAX_DELAY);
    running_=true;
    if (!monitoring_ || !acquire()) { fault_=true; release(); running_=false; continue; }
    ready_=true;
    const uint64_t origin=esp_timer_get_time();
    uint64_t index=0, stream_start_index=0;
    uint32_t last_generation=0;
    scs_diagnose::Level levels;
    uint32_t window_ms=millis(), test_index=0;
    bool was_test=false;
    // DMA startet mit Nullwerten; DAC bleibt in Mess-Stufe zusätzlich stummgeschaltet.
    while (monitoring_ && !fault_) {
      RxDone rd;
      for (unsigned n=0; n<4 && xQueueReceive(rx_q_,&rd,0)==pdTRUE; ++n) decode_rx(rd);
      size_t got=0;
      const auto err=i2s_channel_read(audio_rx_,dma.data(),sizeof(dma),&got,100);
      if (err!=ESP_OK || got!=sizeof(dma) || adc_gap_) {
        ++over_;
        event("{\"kind\":\"fault\",\"reason\":\"i2s_gap\",\"lost_samples_unknown\":true}",esp_timer_get_time());
        fault_=true; break;
      }
      const uint32_t generation=stream_generation_.load();
      if (generation!=last_generation) { stream_start_index=index; last_generation=generation; }
      Audio a{}; a.sample=index-stream_start_index; a.us=origin+index*1000000ULL/rate_;
      for (size_t j=0;j<256;++j) a.data[j]=scs_codec_core::from_slot(dma[2*j]);
      index+=256;
      audio_ms_=millis();
      const bool test=testing_.load();
      if (test && !was_test) { test_index=0; tone_check_={}; }
      if (test && test_index>=4096 && test_index<20480)
        for (auto v:a.data) tone_check_.add(v);
      if (!test) {
        for (auto v:a.data) levels.add(v);
        if (millis()-window_ms>=1000) {
          peak_db_=levels.maximum(); clips_+=levels.clipped;
          if (conversation_) { conversation_db_=levels.rms(); quiet_db_=NAN; }
          else { quiet_db_=levels.rms(); conversation_db_=NAN; }
          levels={}; window_ms=millis();
        }
      } else { levels={}; window_ms=millis(); quiet_db_=peak_db_=conversation_db_=NAN; }
      was_test=test;
      if (!test && streaming_ && xQueueSend(audio_q_,&a,0)!=pdTRUE) { lost_+=256; ++over_; }
      Audio play{};
      if (speaking_) xQueueReceive(playback_q_,&play,0);
      for (size_t j=0;j<256;++j) {
        const int32_t value=test ? scs_codec_core::to_slot(scs_diagnose::tone(test_index+j)) : speaking_ ? scs_codec_core::to_slot(play.data[j]) : 0;
        tx[2*j]=tx[2*j+1]=value;
      }
      size_t sent=0;
      if (i2s_channel_write(audio_tx_,tx.data(),sizeof(tx),&sent,100)!=ESP_OK || sent!=sizeof(tx)) {
        fault_=true; break;
      }
      // Mindestens doppelte TX-DMA-Tiefe mit Nullen durchlaufen lassen, bevor
      // nach einem Test irgendeine spätere Sprechfreigabe möglich wird.
      if (!test && !speaking_) { if (silent_blocks_<1000) ++silent_blocks_; }
      else silent_blocks_=0;
      if (test) {
        test_index+=256;
        if (test_index>=20480) test_done_=true;
      }
      vTaskDelay(1);
    }
    if (monitoring_) fault_=true;
    release(); running_=false;
  }
}

void ScsTon::decode_rx(const RxDone &rx) {
  scs_ton_core::EdgeDecoder d;
  uint32_t total=0;
  for (size_t i=0;i<rx.n;++i) total+=rx.symbols[i].duration0+rx.symbols[i].duration1;
  const uint64_t base=rx.end_us>total ? rx.end_us-total : 0;
  const bool truncated=rx.n>=192;
  auto emit=[&](scs_ton_core::Telegram tg,uint32_t first,uint32_t end) {
    if (truncated) tg.overflow=true;
    ++telegrams_;
    if ((std::strcmp(tg.check(),"ok")==0 || std::strcmp(tg.check(),"ack")==0)) { last_valid_ms_=millis(); have_valid_=true; }
    else ++bad_telegrams_;
    if (!enabled_) return;
    std::string hex;
    char b[4];
    for (size_t i=0;i<tg.size;++i) { snprintf(b,sizeof(b),"%02X",tg.bytes[i]); if(i) hex+=' '; hex+=b; }
    char json[480];
    snprintf(json,sizeof(json),"{\"kind\":\"telegram\",\"raw\":\"%s\",\"check\":\"%s\",\"end_us\":%llu,\"time_quality\":\"rmt_isr_estimate\"}",
             hex.c_str(),tg.check(),static_cast<unsigned long long>(base+end));
    event(json,base+first);
  };
  uint32_t t=0, low_start=0; bool low=false;
  for (size_t i=0;i<rx.n;++i) {
    const auto &s=rx.symbols[i];
    const uint32_t duration[2]={s.duration0,s.duration1};
    const bool level[2]={bool(s.level0),bool(s.level1)};
    for (int k=0;k<2;++k) {
      if (!duration[k]) continue;
      if (!level[k] && !low) { low_start=t; low=true; }
      if (level[k] && low) { d.pulse(low_start,t-low_start,emit); low=false; }
      t+=duration[k];
    }
  }
  if (low) d.result.timing_error=true;
  d.finish(emit);
  if (truncated) { ++dropped_telegrams_; ++over_; ++lost_ev_; fault_=true; }
}
void ScsTon::close_client() {
  set_speaking(false);
  streaming_=false;
  if (client_>=0) { ::close(client_); client_=-1; }
  pending_len_=pending_pos_=0;
}
void ScsTon::frame(char type,const void *payload,size_t len,uint64_t us,uint64_t sample) {
  if (len+32>pending_.size()) { fault_=true; return; }
  scs_ton_core::header(pending_.data(),type,len,seq_++,us,sample);
  memcpy(pending_.data()+32,payload,len); pending_len_=32+len; pending_pos_=0;
  pending_since_=esp_timer_get_time();
}
void ScsTon::make_header() {
  char json[1000];
  snprintf(json,sizeof(json),"{\"kind\":\"header\",\"session\":\"%08" PRIX32 "-%llu\",\"rate\":%" PRIu32 ",\"input_rate\":%" PRIu32 ",\"encoding\":\"s16le_codec\",\"codec\":\"ES8311\",\"pga_db\":%.0f,\"attenuation_db\":%.3f,\"calibrated\":false,\"clock\":\"i2s1_64fs_origin_estimate\",\"playback\":%s,\"limit_s\":599}",
           session_nonce_,static_cast<unsigned long long>(session_),rate_,rate_,pga_db_,attenuation_db_,playback_allowed_ ? "true":"false");
  frame('H',json,strlen(json),esp_timer_get_time());
}

void ScsTon::loop() {
  const uint64_t now=esp_timer_get_time();
  if (!monitoring_started_) {
    monitoring_started_=true;
    if (task_ && codec_ok_ && codec_init()) { monitoring_=true; xTaskNotifyGive(task_); }
    else fault_=true;
  }
  if (millis()-last_probe_>=300000) { codec_probe(); last_probe_=millis(); }
  if (millis()-recent_time_>=60000) {
    recent_time_=millis();
    const uint32_t bad=bad_telegrams_, dropped=dropped_telegrams_, clips=clips_;
    recent_bad_=bad-old_bad_+dropped-old_dropped_; recent_clips_=clips-old_clips_;
    old_bad_=bad; old_dropped_=dropped; old_clips_=clips;
  }
  if (testing_ && (test_done_ || fault_ || !ready_ || millis()-test_started_>3000)) {
    const bool passed=test_done_ && !fault_ && tone_check_.ok();
    // Analogausgang bleibt ausgeschaltet. Erst normale Routingregister wiederherstellen.
    bool restored=write_byte(0x31,0x60);
    restored=write_byte(0x12,0x02) && restored;
    restored=write_byte(0x44,0x00) && restored;
    restored=write_byte(0x32,0x80) && restored;
    if (!restored) fault_=true;
    char result[180];
    if (passed && restored) snprintf(result,sizeof(result),"OK: digital intern %.1f dBFS, %.0f Hz; Analogweg ungeprueft",tone_check_.level.rms(),tone_check_.frequency());
    else snprintf(result,sizeof(result),"Fehler: digitale Rueckfuehrung oder Wiederherstellung; Analogausgang gesperrt");
    selftest_result_=result; selftest_failed_=!passed || !restored; selftest_passed_=passed && restored;
    playback_block_until_=millis()+1000;
    testing_=false; test_done_=false;
  }
  if ((enabled_ && now>=deadline_) || (fault_ && enable_switch_->state)) {
    ESP_LOGW(TAG,"Tonmessung beendet (Zeitgrenze oder Messfehler); Verlustzaehler pruefen");
    enable_switch_->turn_off();
  }
  if (millis()-last_diag_>=5000) {
    last_diag_=millis();
#define PUB(s,v) if(s) s->publish_state(v)
    PUB(lost_samples_,lost_.load()); PUB(overflows_,over_.load());
    PUB(lost_events_,lost_ev_.load()); PUB(clients_,client_>=0 ? 1:0);
    PUB(free_heap_,esp_get_free_heap_size());
#undef PUB
    char s[200]; snprintf(s,sizeof(s),"{\"kind\":\"health\",\"lost_samples\":%" PRIu32 ",\"overflows\":%" PRIu32 ",\"lost_events\":%" PRIu32 ",\"heap\":%" PRIu32 "}",
      lost_.load(),over_.load(),lost_ev_.load(),esp_get_free_heap_size());
    if (streaming_) event(s,now);
  }
  if (!enabled_) return;
  if (fault_) { set_speaking(false); return; }
  receive_playback();
  if (ready_ && server_<0 && !fault_) {
    server_=socket(AF_INET,SOCK_STREAM,IPPROTO_TCP);
    if (server_<0) { fault_=true; return; }
    int yes=1; setsockopt(server_,SOL_SOCKET,SO_REUSEADDR,&yes,sizeof(yes));
    if (fcntl(server_,F_SETFL,O_NONBLOCK)<0) { fault_=true; return; }
    sockaddr_in a{}; a.sin_family=AF_INET; a.sin_port=htons(port_); a.sin_addr.s_addr=INADDR_ANY;
    if (bind(server_,reinterpret_cast<sockaddr *>(&a),sizeof(a)) || listen(server_,1)) { fault_=true; return; }
  }
  if (server_>=0) {
    int fd=accept(server_,nullptr,nullptr);
    if (fd>=0) {
      if (client_>=0) ::close(fd);
      else {
        if (fcntl(fd,F_SETFL,O_NONBLOCK)<0) { ::close(fd); fault_=true; return; }
        client_=fd; seq_=0;
        xQueueReset(audio_q_); make_header(); streaming_=true;
      }
    }
  }
  if (client_>=0) {
    // Höchstens vier Rahmen und 1 ms Rechenzeit; Netzwerkzugriffe blockieren nicht.
    const uint64_t budget_start=esp_timer_get_time();
    for (unsigned attempt=0; attempt<4 && client_>=0 && esp_timer_get_time()-budget_start<1000; ++attempt) {
      if (!pending_len_) {
        Event e; Audio a;
        if (xQueueReceive(event_q_,&e,0)==pdTRUE) frame('E',e.json,strlen(e.json),e.us);
        else if (xQueueReceive(audio_q_,&a,0)==pdTRUE) {
          uint8_t data[512];
          for (size_t i=0;i<256;++i) scs_ton_core::le(data+2*i,uint16_t(a.data[i]),2);
          frame('A',data,sizeof(data),a.us,a.sample);
        }
      }
      if (pending_len_) {
        const int n=send(client_,pending_.data()+pending_pos_,pending_len_-pending_pos_,MSG_DONTWAIT);
        if (n>0) {
          pending_pos_+=n;
          if (pending_pos_==pending_len_) pending_len_=pending_pos_=0;
        } else if (n==0 || (errno!=EAGAIN && errno!=EWOULDBLOCK) || now-pending_since_>2000000) close_client();
      }
    }
  }

}

bool ScsTon::codec_probe() {
  uint8_t high=0, low=0;
  codec_ok_=read_byte(0xfd,&high) && read_byte(0xfe,&low) && high==0x83 && low==0x11;
  return codec_ok_;
}
float ScsTon::bus_age() const {
  return have_valid_ ? uint32_t(millis()-last_valid_ms_.load())/1000.0f : NAN;
}
scs_diagnose::Health ScsTon::health() const {
  scs_diagnose::Health s;
  s.codec=codec_ok_; s.monitor=ready_ && !fault_;
  s.audio_fresh=audio_ms_ && uint32_t(millis()-audio_ms_.load())<5000;
  s.heap=esp_get_free_heap_size(); s.bus_age=bus_age();
  s.noise=noise_dbfs(); s.peak=peak_dbfs(); s.selftest_failed=selftest_failed_; s.selftest_passed=selftest_passed_; s.testing=testing_;
  s.bad_recent=recent_bad_+uint32_t(bad_telegrams_.load()-old_bad_)+uint32_t(dropped_telegrams_.load()-old_dropped_);
  s.clips_recent=recent_clips_+uint32_t(clips_.load()-old_clips_);
  return s;
}
void ScsTon::selftest() {
  if (testing_ || enabled_ || speaking_ || conversation_ || !ready_ || fault_) {
    selftest_result_="Nicht gestartet: Messung/Gespraech aktiv oder Diagnose nicht bereit"; return;
  }
  // 0x44=0x40: DACL auf ASDOUT links. DAC-Analogversorgung bleibt AUS (0x12=2),
  // HP-Modus AUS (0x13=0), DSM stumm (0x31=0x60). Kein Bus-Testton.
  uint8_t power=0, driver=0, mute=0, route=0;
  if (!codec_probe() || !write_byte(0x12,0x02) || !write_byte(0x13,0x00) ||
      !write_byte(0x31,0x60) || !read_byte(0x12,&power) || power!=0x02 ||
      !read_byte(0x13,&driver) || driver!=0 || !read_byte(0x31,&mute) || mute!=0x60 ||
      !write_byte(0x32,0xbf) || !write_byte(0x44,0x40) || !read_byte(0x44,&route) || route!=0x40) {
    selftest_result_="Fehler: sichere Testsperre nicht bestaetigt";
    selftest_failed_=true; fault_=true; return;
  }
  selftest_result_="Laeuft: interne digitale Rueckfuehrung, Analogausgang AUS";
  silent_blocks_=0; test_started_=millis(); test_done_=false; testing_=true;
}
const char *ScsTon::reset_reason() const {
  switch (esp_reset_reason()) {
    case ESP_RST_POWERON: return "Einschalten";
    case ESP_RST_SW: return "Software-Neustart";
    case ESP_RST_PANIC: return "Programmfehler";
    case ESP_RST_INT_WDT: case ESP_RST_TASK_WDT: case ESP_RST_WDT: return "Wachhund";
    case ESP_RST_BROWNOUT: return "Unterspannung";
    case ESP_RST_DEEPSLEEP: return "Tiefschlaf";
    case ESP_RST_EXT: return "Reset-Pin";
    default: return "Unbekannt";
  }
}
}}
