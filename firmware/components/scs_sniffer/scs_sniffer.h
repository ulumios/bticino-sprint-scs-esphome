#pragma once

#include "esphome/core/component.h"
#include "esphome/components/sensor/sensor.h"
#include "esphome/components/text_sensor/text_sensor.h"

#include "scs_core.h"

#include <atomic>

#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/task.h>

#include <esp_adc/adc_cali.h>
#include <esp_adc/adc_cali_scheme.h>
#include <esp_adc/adc_continuous.h>

namespace esphome {
namespace scs_sniffer {

class ScsSniffer : public Component {
 public:
  void set_channel(uint8_t channel) { this->channel_ = channel; }
  void set_divider_ratio(float ratio) { this->divider_ratio_ = ratio; }
  void set_sample_rate(uint32_t rate) { this->sample_rate_ = rate; }
  // Minimum dip depth on the bus side (volts) that counts as a data pulse. Can be changed at runtime.
  void set_threshold(float bus_volts) { this->threshold_v_ = bus_volts; }
  // Capture ~10 ms of raw samples around the next data pulse and print them to the log.
  void request_dump();

  void set_bus_voltage_sensor(sensor::Sensor *s) { this->bus_voltage_ = s; }
  void set_pulse_depth_sensor(sensor::Sensor *s) { this->pulse_depth_ = s; }
  void set_lowest_voltage_sensor(sensor::Sensor *s) { this->lowest_voltage_ = s; }
  void set_pulse_width_sensor(sensor::Sensor *s) { this->pulse_width_ = s; }
  void set_pulse_rate_sensor(sensor::Sensor *s) { this->pulse_rate_ = s; }
  void set_telegram_count_sensor(sensor::Sensor *s) { this->telegram_count_ = s; }
  void set_sample_rate_sensor(sensor::Sensor *s) { this->sample_rate_sensor_ = s; }
  void set_last_telegram_sensor(text_sensor::TextSensor *s) { this->last_telegram_ = s; }

  void setup() override;
  void loop() override;
  void dump_config() override;
  float get_setup_priority() const override { return setup_priority::DATA; }

 protected:
  struct QueuedTelegram {
    scs_core::Telegram tg;
    int64_t t_us;
  };
  struct StatsSnapshot {
    scs_core::Stats stats;
    uint32_t samples;
    uint32_t read_errors;
    uint32_t dropped_telegrams;
    int64_t duration_us;
  };
  enum DumpState : uint8_t { DUMP_IDLE = 0, DUMP_ARMED, DUMP_CAPTURING, DUMP_READY, DUMP_PRINTING };
  static constexpr size_t DUMP_PRE = 200;
  static constexpr size_t DUMP_LEN = 4200;
  static constexpr size_t RING = 256;

  static void task_trampoline_(void *arg);
  static bool on_pool_overflow_(adc_continuous_handle_t handle,
                                const adc_continuous_evt_data_t *event, void *arg);
  void task_();
  bool reset_stream_();
  void process_sample_(uint16_t x);
  void report_telegram_(const QueuedTelegram &q);
  void publish_stats_(const StatsSnapshot &snapshot);
  void print_dump_chunk_();
  int raw_to_mv_(int raw);
  float mv_per_count_(int raw);

  uint8_t channel_{6};
  float divider_ratio_{22.28f};
  uint32_t sample_rate_{400000};
  float threshold_v_{0.5f};

  adc_continuous_handle_t handle_{nullptr};
  adc_cali_handle_t cali_{nullptr};
  bool cali_ok_{false};
  TaskHandle_t task_handle_{nullptr};
  QueueHandle_t queue_{nullptr};
  QueueHandle_t stats_queue_{nullptr};
  uint8_t *adc_buf_{nullptr};
  std::atomic<bool> adc_gap_{false};
  std::atomic<bool> adc_failed_{false};

  scs_core::Detector detector_;
  // Sampling task owns these counters and the detector's Stats.
  uint32_t samples_{0};
  uint32_t read_errors_{0};
  uint32_t dropped_telegrams_{0};
  uint32_t telegram_total_{0};

  uint16_t ring_[RING]{};
  uint32_t ring_pos_{0};
  uint16_t *dump_buf_{nullptr};
  size_t dump_pos_{0};
  size_t dump_print_pos_{0};
  std::atomic<uint8_t> dump_state_{DUMP_IDLE};
  int dump_base_{0};
  int dump_thr_{0};

  float measured_rate_{0};

  sensor::Sensor *bus_voltage_{nullptr};
  sensor::Sensor *pulse_depth_{nullptr};
  sensor::Sensor *lowest_voltage_{nullptr};
  sensor::Sensor *pulse_width_{nullptr};
  sensor::Sensor *pulse_rate_{nullptr};
  sensor::Sensor *telegram_count_{nullptr};
  sensor::Sensor *sample_rate_sensor_{nullptr};
  text_sensor::TextSensor *last_telegram_{nullptr};
};

}  // namespace scs_sniffer
}  // namespace esphome
