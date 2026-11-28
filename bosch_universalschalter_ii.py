"""Bosch Universal Switch II (BHI-US) — ZHA custom quirk v1.0.0.
Protocol reference: zigbee-herdsman-converters src/devices/bosch.ts (BHI-US).
Install as the only matching custom quirk. For an already commissioned switch, do not reconfigure.
"""
import asyncio
import logging
import time
import zigpy.types as t
from zigpy.quirks import CustomCluster, CustomDevice
from zigpy.zcl import foundation
from zhaquirks.const import (MODELS_INFO, ENDPOINTS, PROFILE_ID, DEVICE_TYPE,
                             INPUT_CLUSTERS, OUTPUT_CLUSTERS, SKIP_CONFIGURATION)

_LOGGER = logging.getLogger("bosch_switch_ii")
__version__ = "1.0.0"
MANUFACTURER = 0x1209

class PairingPayload(t.Struct):
    value: t.uint8_t

class BoschSwitchCluster(CustomCluster):
    cluster_id = 0xFCA1
    # Keep the existing endpoint attribute for compatibility.
    ep_attribute = "bosch_switch_phase4"
    name = "Bosch Universal Switch II"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._held = {}
        self._last_frame = {}

    def deserialize(self, data):
        # Let zigpy decode the frame before processing the Bosch button payload.
        result = super().deserialize(data)
        raw = bytes(data)
        if len(raw) != 8 or raw[:3] != bytes.fromhex("0d0912") or raw[4] > 3:
            _LOGGER.debug("FCA1 other ieee=%s raw=%s", self.endpoint.device.ieee, raw.hex())
            return result
        button = raw[4] + 1
        kind = raw[5]
        value = int.from_bytes(raw[6:8], "little")
        now = time.monotonic()
        previous = self._last_frame.get(button)
        if previous and previous[0] == raw and now - previous[1] < 2:
            _LOGGER.debug("Duplicate button=%s raw=%s", button, raw.hex())
            return result
        self._last_frame[button] = (raw, now)
        if kind == 0:
            self._held.pop(button, None)
            action = "short"
        elif kind == 1 and value == 0:
            self._held.pop(button, None)
            action = "release"
        elif kind == 1:
            last = self._held.get(button)
            action = "long" if last is None or now - last > 3 else "repeat"
            self._held[button] = now
        else:
            _LOGGER.debug("Unknown button=%s raw=%s", button, raw.hex())
            return result
        command = f"button_{button}_{action}"
        params = {"button": button, "action": action, "value": value,
                  "tsn": raw[3], "raw": raw.hex()}
        _LOGGER.debug("RX ieee=%s %s value=%s tsn=%s raw=%s",
                      self.endpoint.device.ieee, command, value, raw[3], raw.hex())
        if action == "short" and value <= 5:
            _LOGGER.debug("Very short press retained: button=%s value=%s", button, value)
        self.listener_event("zha_send_event", command, params)
        return result


class BoschUniversalSwitchII(CustomDevice):
    device_automation_triggers = {
        (press, f"button_{button}"): {
            "command": f"button_{button}_{action}", "cluster_id": 0xFCA1, "endpoint_id": 1
        }
        for button in range(1, 5)
        for press, action in (("remote_button_short_press", "short"),
                              ("remote_button_long_press", "long"),
                              ("remote_button_long_release", "release"),
                              ("remote_button_long_repeat", "repeat"))
    }
    signature = {MODELS_INFO: [("Bosch", "RBSH-US4BTN-ZB-EU")],
                 ENDPOINTS: {1: {PROFILE_ID: 0x0104, DEVICE_TYPE: 0x0000,
                     INPUT_CLUSTERS: [0x0000, 0x0001, 0x0003, 0x0020, 0x0B05, 0xFCA1],
                     OUTPUT_CLUSTERS: [0x0003, 0x0019]}}}
    replacement = {SKIP_CONFIGURATION: False,
                   ENDPOINTS: {1: {PROFILE_ID: 0x0104, DEVICE_TYPE: 0x0000,
                       INPUT_CLUSTERS: [0x0000, 0x0001, 0x0003, 0x0020, 0x0B05, BoschSwitchCluster],
                       OUTPUT_CLUSTERS: [0x0003, 0x0019]}}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._configuration_lock = asyncio.Lock()
        _LOGGER.info("BOSCH v1.0.0 ACTIVE ieee=%s", self.ieee)

    async def apply_custom_configuration(self):
        if self._configuration_lock.locked():
            _LOGGER.warning("BOSCH v1.0.0 already running")
            return
        async with self._configuration_lock:
            _LOGGER.info("BOSCH v1.0.0 START ieee=%s", self.ieee)
            ep = self.endpoints[1]
            cluster = ep.in_clusters[0xFCA1]
            for ids in ([0x10, 0x11, 0x12, 0x13], [0x20, 0x21, 0x22, 0x23], [0x24]):
                try:
                    _LOGGER.debug("BOSCH v1.0.0 READ %s", [hex(i) for i in ids])
                    result = await cluster._read_attributes(ids, manufacturer=MANUFACTURER)
                    _LOGGER.debug("BOSCH v1.0.0 READ RESULT %s: %r", ids, result)
                    if ids == [0x24]:
                        records = result[0]
                        if not isinstance(records, list) or not any(
                            r.attrid == 0x24 and r.status == foundation.Status.SUCCESS for r in records
                        ):
                            _LOGGER.warning("BOSCH v1.0.0 STOP: 0x0024 not successfully read")
                            return
                except Exception:
                    _LOGGER.exception("BOSCH v1.0.0 READ FAILED %s", ids)
                    if ids == [0x24]:
                        return
            try:
                _LOGGER.info("BOSCH v1.0.0 TX pairingCompleted 0x12 payload=00")
                result = await cluster.request(False, 0x12, PairingPayload, 0,
                                               manufacturer=MANUFACTURER,
                                               expect_reply=True, disable_default_response=False)
                _LOGGER.debug("BOSCH v1.0.0 pairingCompleted RESULT %r", result)
                if getattr(result, 'status', foundation.Status.SUCCESS) != foundation.Status.SUCCESS or (
                    isinstance(result, (tuple, list)) and len(result) == 2 and result[1] != foundation.Status.SUCCESS
                ):
                    _LOGGER.warning("BOSCH v1.0.0 STOP: pairingCompleted rejected")
                    return
            except Exception:
                _LOGGER.exception("BOSCH v1.0.0 pairingCompleted FAILED")
                return
            for cid in (0x0001, 0x0000, 0xFCA1):
                try:
                    result = await ep.in_clusters[cid].bind()
                    _LOGGER.debug("BOSCH v1.0.0 BIND 0x%04x RESULT %r", cid, result)
                except Exception:
                    _LOGGER.exception("BOSCH v1.0.0 BIND 0x%04x FAILED", cid)
            for attr in (0x0021, 0x0020):
                try:
                    result = await ep.in_clusters[0x0001].configure_reporting(attr, 60, 3600, 1)
                    _LOGGER.debug("BOSCH v1.0.0 REPORT 0x%04x RESULT %r", attr, result)
                except Exception:
                    _LOGGER.exception("BOSCH v1.0.0 REPORT 0x%04x FAILED", attr)
            _LOGGER.info("BOSCH v1.0.0 END (inspect individual results)")
