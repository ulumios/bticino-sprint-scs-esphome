#pragma once
#include "ton_core.h"
#include "diagnose_core.h"
#include "esphome/core/component.h"
#include "esphome/components/sensor/sensor.h"
#include "esphome/components/switch/switch.h"
#include <atomic>
#include <array>
#include <string>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <freertos/queue.h>
#include "esphome/components/i2c/i2c.h"
#include <driver/i2s_std.h>
#include <driver/rmt_rx.h>

#if !defined(CONFIG_IDF_TARGET_ESP32) || !CONFIG_IDF_TARGET_ESP32
#error "scs_ton ist ausschliesslich fuer den klassischen ESP32 auf Platine v3"
#endif

namespace esphome { namespace scs_ton_i2s {
class ScsTon : public Component, public i2c::I2CDevice {
 public:
  void setup() override;
  void loop() override;
  void on_shutdown() override { stop(); monitoring_=false; }
  void start();
  bool codec_probe();
  bool codec_ok() const { return codec_ok_; }
  void selftest();
  const std::string &selftest_result() const { return selftest_result_; }
  bool selftest_active() const { return testing_; }
  void set_conversation(bool v) { conversation_=v; }
  scs_diagnose::Health health() const;
  float noise_dbfs() const { return quiet_db_.load(); }
  float peak_dbfs() const { return peak_db_.load(); }
  float conversation_dbfs() const { return conversation_ ? conversation_db_.load() : NAN; }
  uint32_t clips() const { return clips_.load(); }
  uint32_t telegrams() const { return telegrams_.load(); }
  uint32_t bad_telegrams() const { return bad_telegrams_.load(); }
  uint32_t dropped_telegrams() const { return dropped_telegrams_.load(); }
  float bus_age() const;
  const char *reset_reason() const;

  void stop();
  void mark(const char *label);
  void set_port(uint16_t v) { port_=v; }
  void set_sample_rate(uint32_t v) { rate_=v; }
  void set_attenuation_db(float v) { attenuation_db_=v; }
  bool set_pga_db(float v);
  float get_pga_db() const { return pga_db_; }
  bool is_enabled() const { return enabled_; }
  void set_playback_allowed(bool v) { playback_allowed_=v; }
  void set_speaking(bool v);
  bool is_speaking() const { return speaking_; }
  float get_setup_priority() const override { return setup_priority::DATA; }
  void set_enable_switch(switch_::Switch *s) { enable_switch_=s; }
#define TON_SENSOR(n) void set_##n(sensor::Sensor *s) { n##_=s; }
  TON_SENSOR(lost_samples) TON_SENSOR(overflows) TON_SENSOR(clients)
  TON_SENSOR(free_heap) TON_SENSOR(lost_events)
#undef TON_SENSOR
 private:
  bool monitoring_started_{false}, codec_ok_{false}, selftest_failed_{false}, selftest_passed_{false};
  uint32_t last_probe_{0}, test_started_{0}, playback_block_until_{0}, recent_time_{0}, old_bad_{0}, old_dropped_{0}, old_clips_{0};
  uint32_t recent_bad_{0}, recent_clips_{0};
  std::atomic<bool> monitoring_{false}, conversation_{false}, testing_{false}, test_done_{false};
  std::atomic<uint32_t> stream_generation_{0}, silent_blocks_{0}, telegrams_{0}, bad_telegrams_{0}, dropped_telegrams_{0}, clips_{0};
  std::atomic<uint32_t> last_valid_ms_{0}, audio_ms_{0};
  std::atomic<bool> have_valid_{false};
  std::atomic<float> quiet_db_{NAN}, peak_db_{NAN}, conversation_db_{NAN};
  scs_diagnose::ToneCheck tone_check_{}; // worker writes; loop reads only after test_done acquire
  std::string selftest_result_{"Noch nicht ausgefuehrt"};
  struct Audio { uint64_t us, sample; int16_t data[256]; };
  struct Event { uint64_t us; char json[480]; };
  struct RxDone { size_t n; int64_t end_us; std::array<rmt_symbol_word_t,256> symbols; };
  static void worker_entry(void *arg);
  void worker();
  bool acquire();
  void release();
  void decode_rx(const RxDone &rx);
  static bool rx_done(rmt_channel_handle_t, const rmt_rx_done_event_data_t *, void *);
  static bool audio_overflow(i2s_chan_handle_t, i2s_event_data_t *, void *);
  bool codec_init();
  bool codec_ready_{false};
  bool playback_allowed_{false};
  std::atomic<bool> speaking_{false};
  float pga_db_{0}, attenuation_db_{40};
  QueueHandle_t playback_q_{nullptr};
  std::array<uint8_t,512> playback_bytes_{};
  size_t playback_fill_{0};
  void receive_playback();
  void event(const char *json, uint64_t us);
  void close_client();
  void frame(char type, const void *payload, size_t len, uint64_t us, uint64_t sample=0);
  void make_header();
  std::atomic<bool> enabled_{false}, running_{false}, fault_{false}, ready_{false}, streaming_{false}, adc_gap_{false};
  std::atomic<uint32_t> lost_{0}, over_{0}, lost_ev_{0};
  uint16_t port_{7070};
  uint32_t rate_{16000};
  uint64_t deadline_{0}, session_{0};
  uint32_t session_nonce_{0}, seq_{0}, last_diag_{0};
  QueueHandle_t audio_q_{nullptr}, event_q_{nullptr}, rx_q_{nullptr};
  TaskHandle_t task_{nullptr};
  i2s_chan_handle_t audio_rx_{nullptr}, audio_tx_{nullptr};
  bool audio_rx_enabled_{false}, audio_tx_enabled_{false}, rmt_enabled_{false};
  rmt_channel_handle_t rmt_{nullptr};
  std::array<rmt_symbol_word_t,256> symbols_{};
  RxDone isr_copy_{};  // Interrupt-Arbeitspuffer statt 1-kB-Objekt auf dem Interrupt-Stack
  int server_{-1}, client_{-1};
  std::array<uint8_t,2048> pending_{};
  size_t pending_len_{0}, pending_pos_{0};
  uint64_t pending_since_{0};
  switch_::Switch *enable_switch_{nullptr};
  sensor::Sensor *lost_samples_{nullptr}, *overflows_{nullptr}, *clients_{nullptr},
                 *free_heap_{nullptr}, *lost_events_{nullptr};
};
}}
