# Bosch Universal Switch II – ZHA

Custom quirk v1.0.0 for Home Assistant ZHA. Control the Bosch Universal Switch II without a Bosch Smart Home Controller.

[Deutsche Anleitung](README_DE.md)

## Compatibility

- Manufacturer/model: `Bosch` / `RBSH-US4BTN-ZB-EU` (BHI-US)
- Tested by the maintainer: Home Assistant Core 2026.10.4, ZHA, Home Assistant Connect ZBT-1
- Four buttons, each with short press, long press, repeat and release (16 trigger combinations).
- Existing `zha_event` automations and classic ZHA device triggers are supported.
- Standard Power Configuration cluster retained for battery reporting; availability depends on device reports.
- Restart and idle-period tests (over 30 minutes) passed on the maintainer's setup.

Other coordinators, firmware and HA versions have not been independently validated. This is a manual custom quirk, not a HACS integration or an official ZHA release. No dedicated `event.*` entities are created.

## Installation

1. Back up your HA configuration. Create `/config/custom_zha_quirks/` if necessary.
2. Copy `bosch_universalschalter_ii.py` into that directory. Move older matching Bosch quirks outside the directory.
3. Merge these settings into `configuration.yaml` (do not duplicate an existing `zha:` or `logger:` key):

```yaml
zha:
  custom_quirks_path: /config/custom_zha_quirks
logger:
  logs:
    bosch_switch_ii: info
```

4. Restart Home Assistant. Look for `BOSCH v1.0.0 ACTIVE` in the logs when the quirk is applied.
5. For a switch already working with the earlier quirk, do not remove, reset or reconfigure it. Test existing automations.

## Pairing a new switch

Install the quirk first. Scan the device's own installation QR code locally to obtain its text. In Developer tools → Actions, run:

```yaml
action: zha.permit
data:
  duration: 254
  qr_code: "REPLACE_WITH_YOUR_DEVICE_QR_TEXT"
```

With joining enabled, put the switch into pairing mode according to the manufacturer's instructions (factory reset only if needed). Keep it near the coordinator and awake during commissioning. The quirk reads Bosch-specific attributes and sends `pairingCompleted` (command `0x12`) before attempting bindings and battery reporting. Wait for commissioning to finish. If pairing fails, inspect the logs before retrying. Never publish your QR code or install code. QR-code joining depends on coordinator support.

## Automations

Choose the classic **Device** trigger in the automation editor, select the Bosch switch and choose the desired button/action. The newer entity-based “Button pressed” selector may show no entities.

| Action | Device trigger type | Event command (button 1 example) |
|---|---|---|
| Short | `remote_button_short_press` | `button_1_short` |
| Long | `remote_button_long_press` | `button_1_long` |
| Repeat | `remote_button_long_repeat` | `button_1_repeat` |
| Release | `remote_button_long_release` | `button_1_release` |

Subtypes are `button_1` through `button_4`. Repeat intervals were approximately 0.8 seconds in testing. For raw events, listen to `zha_event` in Developer tools → Events and use the actual device ID from your installation. Cluster: `0xFCA1` (64673), endpoint 1. Example:

```yaml
alias: Bosch button 1 test
triggers:
  - trigger: event
    event_type: zha_event
    event_data:
      device_id: REPLACE_WITH_YOUR_HA_DEVICE_ID
      command: button_1_short
      endpoint_id: 1
      cluster_id: 64673
actions:
  - action: persistent_notification.create
    data:
      title: Bosch
      message: Button 1 pressed
mode: queued
```

## Troubleshooting

Use `bosch_switch_ii: debug` under `logger.logs` temporarily, then return to `info`. Check that exactly one matching custom quirk is installed. If button events work but entity-based triggers are absent, use classic device triggers. For a failed upgrade restore the previous quirk and restart HA. Do not reset a working switch merely to troubleshoot the UI.

When reporting issues, provide HA/ZHA version, coordinator, device firmware, sanitized signature and a short relevant log. Remove installation codes, network keys and private identifiers.

## Credits and references

Protocol reference: [zigbee-herdsman-converters, Bosch device definitions](https://github.com/Koenkk/zigbee-herdsman-converters/blob/master/src/devices/bosch.ts) (MIT; see THIRD_PARTY_NOTICES.md).

- [Home Assistant ZHA](https://www.home-assistant.io/integrations/zha/)
- [ZHA permit action](https://www.home-assistant.io/actions/zha.permit/)
- [ZHA device handlers](https://github.com/zigpy/zha-device-handlers)

Community project maintained by guwo65; developed with ChatGPT assistance. Not affiliated with Bosch or Home Assistant. Proposed MIT license (see LICENSE).
