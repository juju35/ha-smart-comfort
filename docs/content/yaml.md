---
title: YAML
order: 9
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
| the file, in the **YAML** tab | the whole file as written, edited right there: **Check** shows what it changes (or what is wrong, path by path), **Apply** writes it, keeps `smart_comfort.yaml.bak` and applies it at once |
| the panel | only the changed lines are rewritten in the file; comments and layout are kept, the previous version is saved as `smart_comfort.yaml.bak` |
| both at once | the panel shows both versions and lets you choose |

`!include`, `!include_dir_merge_list`, `!include_dir_list` and `!secret` work: a room is rewritten in the file it comes from. The YAML tab edits `smart_comfort.yaml` itself; the files it includes are edited in their own file.

> [!EXAMPLE]
> In the **YAML** tab, change `digest_window: 5` to `digest_window: 10`, click **Check**, then **Apply**: the grouped notifications now wait 10 minutes. Typed `digest_window: ten` instead, the check says what is wrong at `digest_window`, and nothing can be applied.

> [!NOTE]
> The file changed elsewhere since you opened the tab (by hand, or by a save from another tab of the panel)? **Apply** says so: **Load the file** takes its new version, **Overwrite** keeps yours. Save or discard the panel's own changes first: the tab is read only meanwhile.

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

> [!NOTE]
> Temperatures in the file are always in °C, even when Home Assistant and the panel are in °F: `cool_above: 26` is shown as 78.8 °F.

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

## An air conditioner on a program

```yaml
rooms:
  - name: Living room
    climate:
      entity_id: climate.living_room_ac
      mode: both                       # heats in the heating season, cools the rest of the year
      schedule: schedule.living_room   # on: comfort
      schedule_off: eco                # or "off"
      away: "off"                      # nobody home
      presence: binary_sensor.living_room_presence
```

Quote `"off"`: bare, YAML reads it as false (Smart Comfort reads that as off too). The options are in [Devices](devices.md#a-program-time-slots-presence-cooling-or-heating).

A room with several air conditioners or sensors takes lists:

```yaml
rooms:
  - name: Loft
    temperature: [sensor.kitchen_temperature, sensor.sofa_temperature]   # averaged
    climate:
      - climate.loft_left
      - entity_id: climate.loft_right
        cool_above: 26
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

- The **YAML** tab of the panel shows your configuration as YAML (the whole `smart_comfort.yaml`, or what goes under `smart_comfort:` without it): set something in the panel, then look at how it's written.
- The **README** has the [full reference of the options](https://github.com/juju35/ha-smart-comfort#settings-reference).
- The `smart_comfort.get_config` action returns every option in use (administrators and automations).
