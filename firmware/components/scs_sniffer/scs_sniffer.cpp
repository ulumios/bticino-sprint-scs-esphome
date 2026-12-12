#include "scs_sniffer.h"

#include "esphome/core/log.h"

#include <esp_timer.h>
#include <esp_attr.h>

#include <cinttypes>
#include <cstdio>
#include <cstdlib>
#include <string>

namespace esphome {
namespace scs_sniffer {

static const char *const TAG = "scs_sniffer";
static constexpr uint32_t FRAME_BYTES = 1024;  // one DMA frame = 512 samples

void ScsSniffer::setup() {
  this->queue_ = xQueueCreate(32, sizeof(QueuedTelegram));
  this->stats_queue_ = xQueueCreate(1, sizeof(StatsSnapshot));
  this->adc_buf_ = static_cast<uint8_t *>(malloc(FRAME_BYTES));
  this->dump_buf_ = static_cast<uint16_t *>(malloc(DUMP_LEN * sizeof(uint16_t)));
  if (this->queue_ == nullptr || this->stats_queue_ == nullptr ||
      this->adc_buf_ == nullptr || this->dump_buf_ == nullptr) {
    ESP_LOGE(TAG, "Kein Speicher");
    if (this->queue_ != nullptr) vQueueDelete(this->queue_);
    if (this->stats_queue_ != nullptr) vQueueDelete(this->stats_queue_);
    free(this->adc_buf_);
    free(this->dump_buf_);
    this->queue_ = this->stats_queue_ = nullptr;
    this->adc_buf_ = nullptr;
    this->dump_buf_ = nullptr;
    this->mark_failed();
    return;
  }

  adc_continuous_handle_cfg_t handle_cfg{};
  handle_cfg.max_store_buf_size = 16 * FRAME_BYTES;
  handle_cfg.conv_frame_size = FRAME_BYTES;
  esp_err_t err = adc_continuous_new_handle(&handle_cfg, &this->handle_);
  if (err != ESP_OK) {
    ESP_LOGE(TAG, "adc_continuous_new_handle: %s", esp_err_to_name(err));
    this->mark_failed();
    return;
  }

  adc_digi_pattern_config_t pattern{};
  pattern.atten = ADC_ATTEN_DB_6;  // ~150-1750 mV, the divider gives ~1.26 V at 28 V bus
  pattern.channel = this->channel_;
  pattern.unit = ADC_UNIT_1;
  pattern.bit_width = SOC_ADC_DIGI_MAX_BITWIDTH;

  adc_continuous_config_t cfg{};
  cfg.pattern_num = 1;
  cfg.adc_pattern = &pattern;
  cfg.sample_freq_hz = this->sample_rate_;
  cfg.conv_mode = ADC_CONV_SINGLE_UNIT_1;
  cfg.format = ADC_DIGI_OUTPUT_FORMAT_TYPE1;
  err = adc_continuous_config(this->handle_, &cfg);
  if (err != ESP_OK) {
    ESP_LOGE(TAG, "adc_continuous_config: %s", esp_err_to_name(err));
    this->mark_failed();
    return;
  }

#if ADC_CALI_SCHEME_LINE_FITTING_SUPPORTED
  adc_cali_line_fitting_config_t cali_cfg{};
  cali_cfg.unit_id = ADC_UNIT_1;
  cali_cfg.atten = ADC_ATTEN_DB_6;
  cali_cfg.bitwidth = ADC_BITWIDTH_12;
#if CONFIG_IDF_TARGET_ESP32
  cali_cfg.default_vref = 1100;
#endif
  this->cali_ok_ = adc_cali_create_scheme_line_fitting(&cali_cfg, &this->cali_) == ESP_OK;
#endif

  this->detector_.set_us_per_sample(1e6f / this->sample_rate_);
  this->detector_.set_threshold(40);

  adc_continuous_evt_cbs_t callbacks{};
  callbacks.on_pool_ovf = on_pool_overflow_;
  err = adc_continuous_register_event_callbacks(this->handle_, &callbacks, this);
  if (err != ESP_OK) {
    ESP_LOGE(TAG, "ADC callbacks: %s", esp_err_to_name(err));
    this->mark_failed();
    return;
  }

  err = adc_continuous_start(this->handle_);
  if (err != ESP_OK) {
    ESP_LOGE(TAG, "adc_continuous_start: %s", esp_err_to_name(err));
    this->mark_failed();
    return;
  }
  // Core 1: keeps the sampling away from the Wi-Fi stack on core 0.
  if (xTaskCreatePinnedToCore(task_trampoline_, "scs_adc", 6144, this, 10, &this->task_handle_, 1) != pdPASS) {
    ESP_LOGE(TAG, "ADC-Task konnte nicht gestartet werden");
    adc_continuous_stop(this->handle_);
    this->mark_failed();
  }
}

void ScsSniffer::task_trampoline_(void *arg) { static_cast<ScsSniffer *>(arg)->task_(); }

bool IRAM_ATTR ScsSniffer::on_pool_overflow_(adc_continuous_handle_t,
                                           const adc_continuous_evt_data_t *, void *arg) {
  static_cast<ScsSniffer *>(arg)->adc_gap_.store(true, std::memory_order_relaxed);
  return false;
}

bool ScsSniffer::reset_stream_() {
  this->read_errors_++;
  this->detector_.discard_burst();
  this->ring_pos_ = 0;
  for (auto &sample : this->ring_) sample = 0;
  uint8_t capturing = DUMP_CAPTURING;
  this->dump_state_.compare_exchange_strong(capturing, DUMP_IDLE);
  // Purge buffered samples: otherwise an overflow could join pre/post-gap data.
  esp_err_t err = adc_continuous_stop(this->handle_);
  if (err == ESP_OK) err = adc_continuous_flush_pool(this->handle_);
  this->adc_gap_.store(false, std::memory_order_relaxed);
  if (err == ESP_OK) err = adc_continuous_start(this->handle_);
  if (err != ESP_OK) {
    this->adc_failed_.store(true);
    return false;
  }
  return true;
}

void ScsSniffer::task_() {
  uint8_t *buf = this->adc_buf_;  // allocation checked before starting the task
  int64_t last_stats = esp_timer_get_time();
  for (;;) {
    uint32_t got = 0;
    esp_err_t err = adc_continuous_read(this->handle_, buf, FRAME_BYTES, &got, 100);
    if (err != ESP_OK || got == 0 || got % SOC_ADC_DIGI_RESULT_BYTES != 0 || this->adc_gap_.load()) {
      if (!this->reset_stream_()) break;
      vTaskDelay(1);
    } else {
      for (uint32_t i = 0; i + SOC_ADC_DIGI_RESULT_BYTES <= got; i += SOC_ADC_DIGI_RESULT_BYTES) {
        const adc_digi_output_data_t *p = reinterpret_cast<const adc_digi_output_data_t *>(&buf[i]);
        if (p->type1.channel != this->channel_ || this->adc_gap_.load()) {
          if (!this->reset_stream_()) this->adc_failed_.store(true);
          break;
        }
        this->process_sample_(p->type1.data);
        this->samples_++;
      }
      if (this->adc_failed_.load()) break;
    }
    const int64_t now = esp_timer_get_time();
    if (now - last_stats >= 2000000) {
      StatsSnapshot snapshot{this->detector_.stats(), this->samples_, this->read_errors_,
                             this->dropped_telegrams_, now - last_stats};
      if (xQueueSend(this->stats_queue_, &snapshot, 0) == pdTRUE) {
        this->detector_.stats() = scs_core::Stats{};
        this->samples_ = this->read_errors_ = this->dropped_telegrams_ = 0;
        last_stats = now;
      }
    }
  }
  vTaskDelete(nullptr);
}

void ScsSniffer::process_sample_(uint16_t x) {
  this->ring_[this->ring_pos_++ % RING] = x;
  this->detector_.feed(x, [this](const scs_core::Telegram &tg) {
    QueuedTelegram q{tg, esp_timer_get_time()};
    if (xQueueSend(this->queue_, &q, 0) != pdTRUE)
      this->dropped_telegrams_++;
  });

  const uint8_t state = this->dump_state_.load(std::memory_order_relaxed);
  if (state == DUMP_ARMED && this->detector_.pulse_started()) {
    // copy the samples just before the first dip, then keep recording
    for (size_t k = 0; k < DUMP_PRE; k++)
      this->dump_buf_[k] = this->ring_[(this->ring_pos_ - DUMP_PRE + k) % RING];
    this->dump_pos_ = DUMP_PRE;
    this->dump_base_ = this->detector_.stats().baseline;
    this->dump_thr_ = this->detector_.threshold();
    this->dump_state_.store(DUMP_CAPTURING);
  } else if (state == DUMP_CAPTURING) {
    this->dump_buf_[this->dump_pos_++] = x;
    if (this->dump_pos_ >= DUMP_LEN)
      this->dump_state_.store(DUMP_READY);
  }
}

void ScsSniffer::request_dump() {
  if (this->is_failed()) return;
  uint8_t expected = DUMP_IDLE;
  if (this->dump_state_.compare_exchange_strong(expected, DUMP_ARMED)) {
    ESP_LOGI(TAG, "Rohdaten: warte auf den naechsten Puls (z. B. jetzt P1 druecken oder klingeln)");
  } else {
    ESP_LOGW(TAG, "Rohdaten-Aufzeichnung laeuft bereits");
  }
}

void ScsSniffer::loop() {
  if (this->adc_failed_.load()) {
    ESP_LOGE(TAG, "ADC-Neustart nach Datenluecke fehlgeschlagen");
    this->mark_failed();
    return;
  }
  QueuedTelegram q;
  while (xQueueReceive(this->queue_, &q, 0) == pdTRUE)
    this->report_telegram_(q);

  StatsSnapshot snapshot;
  if (xQueueReceive(this->stats_queue_, &snapshot, 0) == pdTRUE)
    this->publish_stats_(snapshot);

  const uint8_t state = this->dump_state_.load();
  if (state == DUMP_READY) {
    this->dump_print_pos_ = 0;
    this->dump_state_.store(DUMP_PRINTING);
    ESP_LOGI(TAG, "ROHDATEN START rate=%.0f Hz ratio=%.2f base=%d thr=%d mv_per_count=%.4f n=%u pre=%u",
             (float) this->sample_rate_, this->divider_ratio_,
             this->dump_base_, this->dump_thr_, this->mv_per_count_(this->dump_base_), (unsigned) DUMP_LEN,
             (unsigned) DUMP_PRE);
  } else if (state == DUMP_PRINTING) {
    this->print_dump_chunk_();
  }
}

void ScsSniffer::print_dump_chunk_() {
  // At most two lines / 1 ms per loop; a single logger call can exceed this budget.
  const int64_t deadline = esp_timer_get_time() + 1000;
  for (int line = 0; line < 2 && this->dump_print_pos_ < DUMP_LEN && esp_timer_get_time() < deadline; line++) {
    char out[64 * 3 + 16];
    int len = snprintf(out, sizeof(out), "R%04u ", (unsigned) this->dump_print_pos_);
    for (int k = 0; k < 64 && this->dump_print_pos_ < DUMP_LEN; k++)
      len += snprintf(out + len, sizeof(out) - len, "%03X", this->dump_buf_[this->dump_print_pos_++] & 0xFFF);
    ESP_LOGI(TAG, "%s", out);
  }
  if (this->dump_print_pos_ >= DUMP_LEN) {
    ESP_LOGI(TAG, "ROHDATEN ENDE");
    this->dump_state_.store(DUMP_IDLE);
  }
}

void ScsSniffer::report_telegram_(const QueuedTelegram &q) {
  this->telegram_total_++;
  std::string hex;
  char b[4];
  for (int i = 0; i < q.tg.len; i++) {
    snprintf(b, sizeof(b), i ? " %02X" : "%02X", q.tg.bytes[i]);
    hex += b;
  }
  const scs_core::Check chk = scs_core::check(q.tg);
  const char *flags = q.tg.timing_error ? " Timing" : "";
  if (chk == scs_core::Check::OK || chk == scs_core::Check::ACK) {
    ESP_LOGI(TAG, "TG %" PRIu32 " t=%.3fs  %s  [%s]%s", this->telegram_total_, q.t_us / 1e6, hex.c_str(),
             scs_core::check_name(chk), flags);
  } else {
    ESP_LOGW(TAG, "TG %" PRIu32 " t=%.3fs  %s  [%s]%s", this->telegram_total_, q.t_us / 1e6, hex.c_str(),
             scs_core::check_name(chk), flags);
  }
  if (this->last_telegram_ != nullptr)
    this->last_telegram_->publish_state(hex + " [" + scs_core::check_name(chk) + "]");
}

int ScsSniffer::raw_to_mv_(int raw) {
  if (raw < 0)
    raw = 0;
  if (raw > 4095)
    raw = 4095;
  int mv = 0;
  if (this->cali_ok_ && adc_cali_raw_to_voltage(this->cali_, raw, &mv) == ESP_OK)
    return mv;
  return raw * 1750 / 4095;  // rough fallback for 6 dB attenuation
}

float ScsSniffer::mv_per_count_(int raw) {
  const int lo = raw > 200 ? raw - 200 : 0;
  const int d = raw - lo;
  if (d <= 0)
    return 0.43f;
  const float s = (this->raw_to_mv_(raw) - this->raw_to_mv_(lo)) / static_cast<float>(d);
  return s > 0.05f ? s : 0.43f;
}

void ScsSniffer::publish_stats_(const StatsSnapshot &snapshot) {
  const float dt = snapshot.duration_us / 1e6f;
  this->measured_rate_ = dt > 0 ? snapshot.samples / dt : 0;
  const scs_core::Stats &st = snapshot.stats;
  const int base = st.baseline;
  const uint32_t pulses = st.pulses;
  const uint32_t depth_sum = st.depth_sum;
  const uint32_t width_sum = st.width_sum;
  const uint32_t other = st.other_dips;
  const uint32_t long_dips = st.long_dips;
  const int min_seen = st.min_seen;

  // threshold in counts from the bus-side threshold
  const float mvpc = this->mv_per_count_(base);
  int thr = static_cast<int>(this->threshold_v_ * 1000.0f / this->divider_ratio_ / mvpc + 0.5f);
  if (snapshot.samples > 0)
    this->detector_.set_threshold(thr);

  const float base_v = this->raw_to_mv_(base) * this->divider_ratio_ / 1000.0f;
  const float lowest_v = this->raw_to_mv_(min_seen) * this->divider_ratio_ / 1000.0f;
  if (this->bus_voltage_ != nullptr && snapshot.samples > 0)
    this->bus_voltage_->publish_state(base_v);
  if (this->lowest_voltage_ != nullptr && snapshot.samples > 0)
    this->lowest_voltage_->publish_state(lowest_v);
  if (this->pulse_rate_ != nullptr)
    this->pulse_rate_->publish_state(dt > 0 ? pulses / dt : 0);
  if (this->telegram_count_ != nullptr)
    this->telegram_count_->publish_state(this->telegram_total_);
  if (this->sample_rate_sensor_ != nullptr)
    this->sample_rate_sensor_->publish_state(this->measured_rate_ / 1000.0f);
  if (pulses > 0) {
    const int depth_raw = static_cast<int>(depth_sum / pulses);
    const float depth_v = (this->raw_to_mv_(base) - this->raw_to_mv_(base - depth_raw)) * this->divider_ratio_ / 1000.0f;
    const float width_us = width_sum * (1e6f / this->sample_rate_) / pulses;
    if (this->pulse_depth_ != nullptr)
      this->pulse_depth_->publish_state(depth_v);
    if (this->pulse_width_ != nullptr)
      this->pulse_width_->publish_state(width_us);
    ESP_LOGD(TAG, "Pulse: %" PRIu32 " (Tiefe %.2f V, Breite %.1f us), andere Einbrueche %" PRIu32 ", lange %" PRIu32,
             pulses, depth_v, width_us, other, long_dips);
  } else if (other > 0 || long_dips > 0) {
    ESP_LOGD(TAG, "Keine Datenpulse, aber %" PRIu32 " andere / %" PRIu32 " lange Einbrueche", other, long_dips);
  }
  const uint32_t errs = snapshot.read_errors;
  const uint32_t dropped = snapshot.dropped_telegrams;
  if (errs > 0 || dropped > 0)
    ESP_LOGW(TAG, "ADC-Lesefehler %" PRIu32 ", verlorene Telegramme %" PRIu32, errs, dropped);
}

void ScsSniffer::dump_config() {
  ESP_LOGCONFIG(TAG, "SCS Sniffer (nur lesen):");
  static const uint8_t CHANNEL_TO_GPIO[8] = {36, 37, 38, 39, 32, 33, 34, 35};
  ESP_LOGCONFIG(TAG, "  ADC1 Kanal: %u (GPIO%u)", this->channel_, CHANNEL_TO_GPIO[this->channel_ & 7]);
  ESP_LOGCONFIG(TAG, "  Teiler: %.2f, Abtastrate: %" PRIu32 " Hz, Schwelle: %.2f V", this->divider_ratio_,
                this->sample_rate_, this->threshold_v_);
  ESP_LOGCONFIG(TAG, "  ADC-Kalibrierung: %s", this->cali_ok_ ? "ja" : "nein (Naeherung)");
}

}  // namespace scs_sniffer
}  // namespace esphome
