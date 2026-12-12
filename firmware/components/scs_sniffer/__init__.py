"""SCS bus sniffer for BTicino 2-wire intercoms (phase 1: listen only).

Samples the bus voltage through a resistor divider with the ESP32 ADC in
continuous (DMA) mode, measures the data pulses and decodes SCS telegrams.
It never drives the bus.
"""

import esphome.codegen as cg
from esphome.components import esp32, sensor, text_sensor
import esphome.config_validation as cv
from esphome.const import (
    CONF_ID,
    DEVICE_CLASS_VOLTAGE,
    ENTITY_CATEGORY_DIAGNOSTIC,
    STATE_CLASS_MEASUREMENT,
    UNIT_VOLT,
)

CODEOWNERS = []
DEPENDENCIES = ["esp32"]
AUTO_LOAD = ["sensor", "text_sensor"]

scs_ns = cg.esphome_ns.namespace("scs_sniffer")
ScsSniffer = scs_ns.class_("ScsSniffer", cg.Component)

# ADC1 only: ADC2 does not work while Wi-Fi is active.
ADC1_PIN_TO_CHANNEL = {36: 0, 37: 1, 38: 2, 39: 3, 32: 4, 33: 5, 34: 6, 35: 7}

CONF_PIN = "pin"
CONF_DIVIDER_RATIO = "divider_ratio"
CONF_SAMPLE_RATE = "sample_rate"
CONF_THRESHOLD = "threshold"
CONF_BUS_VOLTAGE = "bus_voltage"
CONF_PULSE_DEPTH = "pulse_depth"
CONF_PULSE_WIDTH = "pulse_width"
CONF_PULSE_RATE = "pulse_rate"
CONF_LOWEST_VOLTAGE = "lowest_voltage"
CONF_TELEGRAM_COUNT = "telegram_count"
CONF_MEASURED_SAMPLE_RATE = "measured_sample_rate"
CONF_LAST_TELEGRAM = "last_telegram"


def _adc1_pin(value):
    if isinstance(value, str) and value.upper().startswith("GPIO"):
        value = value[4:]
    value = cv.int_(value)
    if value not in ADC1_PIN_TO_CHANNEL:
        raise cv.Invalid("Pin muss ein ADC1-Pin sein: GPIO32-39 (empfohlen GPIO34)")
    return value


CONFIG_SCHEMA = cv.All(
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(ScsSniffer),
            cv.Optional(CONF_PIN, default=34): _adc1_pin,
            cv.Optional(CONF_DIVIDER_RATIO, default=22.28): cv.float_range(min=1.0, max=100.0),
            cv.Optional(CONF_SAMPLE_RATE, default=400000): cv.int_range(min=100000, max=1000000),
            cv.Optional(CONF_THRESHOLD, default=0.5): cv.float_range(min=0.05, max=10.0),
            cv.Optional(CONF_BUS_VOLTAGE): sensor.sensor_schema(
                unit_of_measurement=UNIT_VOLT,
                accuracy_decimals=2,
                device_class=DEVICE_CLASS_VOLTAGE,
                state_class=STATE_CLASS_MEASUREMENT,
            ),
            cv.Optional(CONF_PULSE_DEPTH): sensor.sensor_schema(
                unit_of_measurement=UNIT_VOLT,
                accuracy_decimals=2,
                device_class=DEVICE_CLASS_VOLTAGE,
                state_class=STATE_CLASS_MEASUREMENT,
            ),
            cv.Optional(CONF_LOWEST_VOLTAGE): sensor.sensor_schema(
                unit_of_measurement=UNIT_VOLT,
                accuracy_decimals=2,
                device_class=DEVICE_CLASS_VOLTAGE,
                state_class=STATE_CLASS_MEASUREMENT,
            ),
            cv.Optional(CONF_PULSE_WIDTH): sensor.sensor_schema(
                unit_of_measurement="µs",
                accuracy_decimals=1,
                state_class=STATE_CLASS_MEASUREMENT,
            ),
            cv.Optional(CONF_PULSE_RATE): sensor.sensor_schema(
                unit_of_measurement="1/s",
                accuracy_decimals=0,
                state_class=STATE_CLASS_MEASUREMENT,
            ),
            cv.Optional(CONF_TELEGRAM_COUNT): sensor.sensor_schema(
                accuracy_decimals=0,
                state_class=STATE_CLASS_MEASUREMENT,
            ),
            cv.Optional(CONF_MEASURED_SAMPLE_RATE): sensor.sensor_schema(
                unit_of_measurement="kS/s",
                accuracy_decimals=1,
                state_class=STATE_CLASS_MEASUREMENT,
                entity_category=ENTITY_CATEGORY_DIAGNOSTIC,
            ),
            cv.Optional(CONF_LAST_TELEGRAM): text_sensor.text_sensor_schema(),
        }
    ).extend(cv.COMPONENT_SCHEMA),
    cv.only_on_esp32,
)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)

    # The ADC driver is excluded from ESP-IDF builds unless a component asks for it.
    esp32.include_builtin_idf_component("esp_adc")

    cg.add(var.set_channel(ADC1_PIN_TO_CHANNEL[config[CONF_PIN]]))
    cg.add(var.set_divider_ratio(config[CONF_DIVIDER_RATIO]))
    cg.add(var.set_sample_rate(config[CONF_SAMPLE_RATE]))
    cg.add(var.set_threshold(config[CONF_THRESHOLD]))

    for key, setter in (
        (CONF_BUS_VOLTAGE, "set_bus_voltage_sensor"),
        (CONF_PULSE_DEPTH, "set_pulse_depth_sensor"),
        (CONF_LOWEST_VOLTAGE, "set_lowest_voltage_sensor"),
        (CONF_PULSE_WIDTH, "set_pulse_width_sensor"),
        (CONF_PULSE_RATE, "set_pulse_rate_sensor"),
        (CONF_TELEGRAM_COUNT, "set_telegram_count_sensor"),
        (CONF_MEASURED_SAMPLE_RATE, "set_sample_rate_sensor"),
    ):
        if key in config:
            sens = await sensor.new_sensor(config[key])
            cg.add(getattr(var, setter)(sens))

    if CONF_LAST_TELEGRAM in config:
        ts = await text_sensor.new_text_sensor(config[CONF_LAST_TELEGRAM])
        cg.add(var.set_last_telegram_sensor(ts))
