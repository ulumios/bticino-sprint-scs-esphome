"""Tonmessung v3: ES8311 statt ADC GPIO34; kein Speicher für Aufnahmen."""
import importlib
from pathlib import Path
import re

import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.components import esp32, i2c, sensor, switch
from esphome.core import CORE
from esphome.const import CONF_ID, ENTITY_CATEGORY_DIAGNOSTIC

DEPENDENCIES = ["esp32", "i2c", "scs_bticino"]
AUTO_LOAD = ["sensor", "switch"]
ns = cg.esphome_ns.namespace("scs_ton_i2s")
ScsTon = ns.class_("ScsTon", cg.Component, i2c.I2CDevice)
CONFIG_SCHEMA = cv.All(cv.Schema({
    cv.GenerateID(): cv.declare_id(ScsTon),
    cv.Required("enable_switch"): cv.use_id(switch.Switch),
    cv.Optional("port", default=7070): cv.port,
    # 16 kHz: analoge Grenzfrequenz ca. 5 kHz; digitale Codec-Filter vor Nyquist.
    cv.Optional("sample_rate", default=16000): cv.one_of(16000, int=True),
    cv.Optional("attenuation_db", default=40.09): cv.float_range(min=0, max=60),
    cv.Optional("playback_allowed", default=False): cv.boolean,
    **{cv.Optional(k): sensor.sensor_schema(accuracy_decimals=0,
        entity_category=ENTITY_CATEGORY_DIAGNOSTIC) for k in
       ("lost_samples", "overflows", "clients", "free_heap", "lost_events")},
}).extend(cv.COMPONENT_SCHEMA).extend(i2c.i2c_device_schema(0x18)), cv.only_on_esp32)


async def to_code(config):
    if CORE.using_arduino:
        raise cv.Invalid("scs_ton_i2s benötigt ESP-IDF")
    module = importlib.import_module("esphome.components.scs_bticino")
    root = Path(module.__file__).parent
    for source in list(root.rglob("*.h")) + list(root.rglob("*.cpp")):
        if re.search(r'driver/rmt\.h|\brmt_driver_install\s*\(', source.read_text(encoding="utf-8")):
            raise cv.Invalid("scs_bticino mit Legacy-RMT: parallele Messung gesperrt")
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    await i2c.register_i2c_device(var, config)
    esp32.include_builtin_idf_component("esp_driver_i2s")
    esp32.include_builtin_idf_component("esp_driver_rmt")
    cg.add(var.set_enable_switch(await cg.get_variable(config["enable_switch"])))
    for key in ("port", "sample_rate", "attenuation_db", "playback_allowed"):
        cg.add(getattr(var, "set_" + key)(config[key]))
    for key in ("lost_samples", "overflows", "clients", "free_heap", "lost_events"):
        if key in config:
            cg.add(getattr(var, "set_" + key)(await sensor.new_sensor(config[key])))
