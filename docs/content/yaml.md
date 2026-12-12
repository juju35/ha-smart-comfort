---
title: YAML
order: 8
icon: mdiCodeBraces
subtitle: Keep the configuration in smart_comfort.yaml, in sync with the panel.
---

> [!SUMMARY]
> YAML is **optional**: the panel can do everything. If you like keeping your configuration in a file, Smart Comfort writes it to `smart_comfort.yaml` and keeps the file and the panel in sync, both ways.

## Start from your current setup

The easiest way: configure with the panel first, then in **Settings → Configuration source**, click **Create smart_comfort.yaml**. The file is written in your configuration folder with what you've set (the defaults are left out).

![The configuration source card](shot:panel-settings-file|698)

Nothing goes in `configuration.yaml`.

## How the sync works

| You change… | What happens |
|---|---|
| the file | applied within seconds, no restart |
| the panel | only the changed lines are rewritten in the file; comments and layout are kept, the previous version is saved as `smart_comfort.yaml.bak` |
| both at once | the panel shows both versions and lets you choose |

`!include`, `!include_dir_merge_list`, `!include_dir_list` and `!secret` work: a room is rewritten in the file it comes from.

## A minimal file

```yaml
notify:
  - notify.mobile_app_my_phone
outdoor_temperature: [weather.home]

rooms:
  - name: Living room
    temperature: sensor.living_room_temperature
    openings: [binary_sensor.living_room_window]
    climate: climate.living_room_ac
  - name: Bedroom
    temperature: sensor.bedroom_temperature
    alerts:
      too_hot: { threshold: 25 }
```

Everything is optional apart from the rooms themselves: every option you leave out uses its default.

## Settings at three levels

Most settings exist at three levels; the most specific wins:

```yaml
alerts:
  too_hot: { threshold: 27 }        # every living space

rooms:
  - name: Bedroom
    alerts:
      too_hot: { threshold: 25 }    # this room only
    fans:
      - entity_id: fan.bedroom
        night_preset: Sleep         # this device only
```

## Seasonal targets

Off by default. Turned on, too cold and too hot follow the season and each room's `type` (`living_space`, `bedroom`, `bathroom`, `annex`); change only the values you want:

```yaml
seasonal:
  enabled: true
  heating_from: "10-15"      # month-day
  heating_to: "04-15"
  targets:
    bedroom: { heating: 17 }

rooms:
  - name: Bedroom
    type: bedroom
```

The full table is in the README (Alerts section).

## Finding an option

- The **YAML** tab of the panel shows your configuration as YAML: set something in the panel, then look at how it's written.
- The **README** has the [full reference of the options](https://github.com/juju35/ha-smart-comfort#settings-reference).
- The `smart_comfort.get_config` action returns every option in use.
