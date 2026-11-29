# ha-smart-comfort

[![Marketplace](https://img.shields.io/badge/Marketplace-Custom-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![HACS Validation](https://github.com/juju35/ha-smart-comfort/actions/workflows/hacs.yml/badge.svg)](https://github.com/juju35/ha-smart-comfort/actions/workflows/hacs.yml)
[![Validate](https://github.com/juju35/ha-smart-comfort/actions/workflows/validate.yml/badge.svg)](https://github.com/juju35/ha-smart-comfort/actions/workflows/validate.yml)
[![Lint](https://github.com/juju35/ha-smart-comfort/actions/workflows/lint.yml/badge.svg)](https://github.com/juju35/ha-smart-comfort/actions/workflows/lint.yml)
[![Release](https://img.shields.io/github/v/release/juju35/ha-smart-comfort)](https://github.com/juju35/ha-smart-comfort/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/juju35/ha-smart-comfort/blob/main/LICENSE)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/julienstep9)

<p align="center"><img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/custom_components/smart_comfort/brand/icon.png" alt="Smart Comfort" width="120"></p>

Home Assistant integration for **fewer, smarter comfort alerts** — temperature, CO₂, humidity, windows to open or close — and **automatic control of air conditioners, fans, air purifiers, dehumidifiers and heating**, room by room.

Comfort automations built with a cooldown keep notifying every couple of hours as long as a room stays warm, flap around a threshold, and pile up one notification per sensor. Smart Comfort tracks each problem as an **episode**: notified once when it starts, again only if it gets worse (or after a reminder delay, if you want one), grouped with the others into a single notification that replaces the previous one, held during quiet hours, and cleared from the phones when everything is back to normal.

[![Open your Home Assistant instance and open a repository inside the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-smart-comfort&category=integration)

## Features

- **Sixteen alerts per room**: too hot, too cold, open the windows (warmer inside than outside), close the windows (hotter outside), window open in the cold, high CO₂, polluted air (PM2.5, PM10 or air quality index), high humidity, condensation risk, open the windows (drier outside), dehumidifier tank full, heating fault, low pellets, noisy room, close the windows (noisy outside), close the windows (poor air outside) — each with its threshold, hysteresis, delay, severity and escalation step, globally and per room
- **Room types**: each room is a **living space** or an **annex** (cellar, garage, workshop, laundry, attic), each with its own alert defaults — an annex only watches for frost (too cold at 5 °C) and mould (humidity at 80 %), plus polluted air, and stays silent on heat, ventilation, windows, CO₂ and noise; tune the annex defaults once for all of them, override any room, and Discover suggests the type from the area name
- **Comfort score** per room, 0 to 100 %, lowered by each problem under way according to its severity, and a little short of an alert (a heated room below its setpoint, humidity outside 40–60 % in a living space; the Overview takes the mean of the rooms'); its statistics give the comfort of the day or the week — annex rooms stay out of the home's Overview score, so a cold cellar never drags it down
- **Episodes, not cooldowns**: one notification when a problem starts, none while it lasts; again when it gets worse by the escalation step, or after the reminder delay (off by default)
- **Hysteresis and delay**: a problem starts once its condition has held for the delay, and ends only once the value is back past the threshold by the hysteresis — no flapping. An unavailable sensor changes nothing
- **Digest**: what comes up within the digest window (5 minutes by default) goes out in **one** notification listing every current problem, replacing the previous one on the phone (notification `tag`) instead of piling up
- **Quiet hours** and **presence**: during quiet hours, or while nobody is home, only critical alerts are sent; the others go out at the end if they are still relevant, and those over meanwhile are never sent
- **Severities** mapped to the iOS / Android interruption levels: info (silent), warning (time-sensitive, sound), critical (bypasses silent mode and Focus, configurable volume)
- **Actionable notifications**: **Snooze 4 h** and **Got it** (no more reminders for these problems) buttons, right from the phone
- **Cleared when resolved**: the notification is removed from the phones once every notified problem is over
- **Device control** per room:
  - **air conditioner**: cools above a temperature once the openings have been closed for a while, turns off below another one, or when an opening stays open (whatever its mode, heating included)
  - **fans**: on above a temperature, off below another one (hysteresis band in between), full speed while a window is open during the day
  - **air purifiers**: boost while a window is open during the day (preset, speed, or a mode select such as `manual`/`automatic`), back to normal when closed (the closed preset / mode, or else the state it had before the boost), **boosted while the room's air is polluted** (the same settings, at any hour; a purifier with night settings stays quiet at night) and back to the state it had before once the air is clean again, and optionally **kept on** (turned back on after a power cut)
  - **dehumidifiers** (a `humidifier` entity, or a `switch` plug): dry above a humidity, stop below another one, or while a **condensation risk** is under way (the coldest wall too close to the dew point); off when a window stays open, quieter or off at night, **left alone while their tank is full** (an alert says so), and **boosted after a shower** (a quick humidity rise), together with the fans that have a shower speed (an extractor). When the outdoor air is drier, they first **suggest opening the windows** and wait a while before drying
  - **heating** (thermostats, pilot wire radiators by their presets, pellet stoves): **comfort / eco (or frost protection) from a schedule** — a guest room heated only while its boolean is on —, away while nobody is home, **frost protection** in an annex and while a window stays open, off once it is warm outdoors and never while the room's air conditioner cools (nor cooling while it heats); **anticipation** from the room's learnt warm-up time, **EDF Tempo** (lower setpoints on red and white days, a little warmer in the off-peak hours before a red day), a **pellet stove as the main source** with backup radiators kept at eco while it heats, and a **heating fault** alert when a room doesn't warm up
  - **covers** (roller shutters, blinds, curtains, awnings): **solar protection** — closed (or set to a position) while the sun is on their facade and it is warm, outdoors or in the room, then **back to the position they had before**; only partly closed with a window open behind them, never moved during the quiet night, a nap or while someone is in the room, an optional illuminance threshold (real sun, not clouds), and an awning **retracted in the wind**. The air conditioner and the fans wait for the covers a while before starting
  - commands are sent only when the target changes and the device isn't already in that state; a device changed **by hand** is left alone for an hour (configurable)
  - a room whose air conditioner or fan Smart Comfort has turned on gets no "too hot" alert, one whose purifier it has boosted no "polluted air" alert, one whose dehumidifier dries no "high humidity" or "condensation risk" alert, one whose heater heats no "too cold" alert, and one whose covers are closed for the sun no "too hot" alert while it stays below the threshold plus its escalation step (a device turned on by hand doesn't count)
  - **indicator lights and displays** of the devices (an on/off indicator light or switch, a display brightness, a brightness select such as bright / dim / off) turned off in their hours (the quiet night by default) and during the naps of their room, and back on after at the brightness or option they had; found by Discover
  - **back to normal at a set time**, per device (`reset_at`): the purifier back to its automatic mode at 20:40, even after a change by hand
  - **quiet night**: in the night hours (22:00–07:00 by default), devices with night settings run quieter — a fan at a lower speed or a sleep preset, a purifier in its sleep preset or mode, an air conditioner in its silent fan mode, a dehumidifier in its quiet mode or off — and get no window boost; the day settings (or the state before the night) come back in the morning
- **Adaptive lighting**: the dimmable lights of each room that are on get the brightness of the moment — day with the sun up, evening once it is down, night in the quiet night hours — at once when turned on, then gradually; optionally the warmth too (color temperature, can be turned off). Smart Comfort never turns a light on or off, night lights are only set at night, and a light changed by hand is left alone until it is turned off or for the manual override (60 minutes by default)
- **Lights on presence** moved to [House Rules](https://github.com/juju35/ha-house-rules) in 2.0: its import brings them over as they were — see [Lights on presence: moved to House Rules](#lights-on-presence-moved-to-house-rules)
- **Outdoors**: outdoor places (garden, terrace…) with their temperature, air quality and noise sensors, plus sensors in no area (weather entity, a city air quality index such as Atmo France)
- **Noise**: a sound level sensor per room (noisy room alert), and outdoor noise sensors: no suggestion to open the windows while it is noisy outside, and an alert to close them when they are open in the noise
- **Indoor air quality**: PM2.5, PM10 and air quality index sensors per room — those of the air purifiers too (`sensor.*_pm2_5_density`, a HomeKit air quality from 1 excellent to 5 poor…), the worst counts — for a **polluted air** alert with its value ("PM2.5 47 µg/m³, above 25 µg/m³"), and the purifiers of the room boosted until the air is clean again
- **Outdoor air quality**: an index from 1 (good) to 6 (extremely poor) — European indexes (Atmo, EAQI) as is, US AQI by its bands, text states (good, poor…) — the worst sensor counts: no suggestion to open the windows while the air is poor, and an alert to close them when they are open then
- **Calendar of the alerts**: every alert is an event of the *Comfort alerts* calendar, from when it started to when it ended, with its room, its kind and its worst value ("29.5 °C, above 26 °C"); kept 90 days, so the calendar view of Home Assistant shows when each room was too hot, too humid or noisy
- **No re-notification after a restart**: episodes, snoozes and device targets are stored; nothing is sent during the startup grace period
- **YAML or UI**: configure everything in YAML (imported at startup), in the **Smart Comfort panel** of the sidebar, or in the integration options — rooms, alerts, control
- **Dashboard cards**, added by the integration: a **card** (`custom:smart-comfort-card`: every alert, the rooms, the switches, the latest activity), a **mini card** (`custom:smart-comfort-mini-card`: the alerts of the moment and the switches, with a button that opens the full card) and an **activity card** (`custom:smart-comfort-activity-card`: what Smart Comfort did and why, live)
- Sensors for the active alerts and the comfort of each room, switches to pause the notifications or the device control, buttons, actions and events
- English, French, German, Spanish, Italian, Dutch, European Portuguese, Polish, Serbian (Cyrillic and Latin), Romanian, Danish, Swedish, Bulgarian, Russian, Ukrainian, Hungarian, Slovak, Czech, Slovenian, Latvian and Greek

## Prerequisites

- Home Assistant 2024.12 or newer
- A notify action: the [Companion app](https://companion.home-assistant.io/) (`notify.mobile_app_…`) or a notify group of several phones. The snooze buttons, replacement and clearing of notifications need the Companion app; other notifiers get the title and message (and no clearing message)
- Temperature (and optionally CO₂ / humidity / noise / PM2.5 / PM10 / air quality index) sensors per room, door/window `binary_sensor`s, and outdoor temperature sensors (or a weather entity) for the window alerts; optionally outdoor air quality and noise sensors

## Installation

### Via the Marketplace (recommended)

Click the button below to add the repository directly:

[![Add to the Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-smart-comfort&category=integration)

Then click **Install** and restart Home Assistant.

Or manually:

1. Open **Settings → Marketplace → Add from link** (top right; this needs a GitHub account connected)
2. Add `https://github.com/juju35/ha-smart-comfort` — Type: **Integration**
3. Open **Smart Comfort** and click **Install**
4. Restart Home Assistant

### Manual

Copy `custom_components/smart_comfort/` to `/config/custom_components/smart_comfort/`, then restart Home Assistant.

## Configuration

Both ways can be used together:

- **YAML file** (recommended for YAML users): create `smart_comfort.yaml` in the configuration folder — empty, or with the same content as a `smart_comfort:` section (below), or with **Settings → Create smart_comfort.yaml** in the panel. Nothing goes in `configuration.yaml`. The file and the panel stay in sync both ways: what is saved in the panel is written to the file, **only what changed** (comments, layout and the other settings kept, previous version in `smart_comfort.yaml.bak`), and changes made to the file are applied within seconds. `!include`, `!include_dir_merge_list` / `!include_dir_list` and `!secret` work: a room is rewritten in the file it comes from. If both the panel and the file changed, the panel shows both and lets you choose. `file_write: false` / `file_watch: false` turn off one direction
- **YAML in `configuration.yaml`**: add a `smart_comfort:` section (below) — directly, with `!include` or a [package](https://www.home-assistant.io/docs/configuration/packages/). At startup it creates the integration; afterwards the configuration stays editable in the panel. When the YAML changes (at a restart, or with **Reload the YAML** — the panel's button, `smart_comfort.reload`, or Developer tools → YAML), **only what changed in it is applied**: the changes made in the UI to the other settings stay. When the YAML and the UI changed the same setting, the YAML wins, and a repair lists the settings concerned. This section is left out while `smart_comfort.yaml` exists
- **UI**: [![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=smart_comfort) — **Settings → Devices & services → Add integration → Smart Comfort**, then the **Smart Comfort** panel in the sidebar (below), or **Configure** for the same settings as forms

### Configuration panel

Once set up, Smart Comfort adds a **Smart Comfort** page to the sidebar, for administrators. Its top bar is the living room across the page (as on the ENT ONE panel): **Smart Comfort**, the points to watch as a pill, the comfort score, the outdoor temperature and the quiet night under it, the picture showing the worst state, with **Notify now** and the integration as round buttons. The tabs sit under it, Alerts with the number of active alerts; unsaved changes are saved or discarded at the right of the tabs. **Hide the top bar** (`hide_header`) hides this banner too, the tabs staying.

- **Overview**: while nothing is set up (no room nor outdoor place), a **Discover** button that runs the discovery and opens its result in the Rooms tab; a room filter (the rooms with alerts as chips, the busiest first, the fine ones behind **+ N OK**) with the notifications, device control and adaptive lighting switches beside it (the device control pill opens a menu with one switch per family: air conditioners, fans, purifiers, dehumidifiers, heating), tiles for the alerts (and how many are handled), the outdoor temperature, the outdoor air and the noise; **To handle**: the active alerts with their state (notified, snoozed, acknowledged, handled by a running device) and **Snooze** / **Got it** buttons, the readings and devices of each room with their targets and manual overrides, the last notification, and switches for the notifications and the device control
- **Activity**: what Smart Comfort did and why, live and by day — devices (cooling, window boost, night mode, back to normal…), lights (brightness of the moment), indicator lights, notifications sent and cleared, changes by hand that pause a device or a light, reset times, commands that failed — drawn by the panel itself, at once, with filters (devices, lights, notifications, by hand) and a room filter; a line opens its entity
- **Rooms**: **Discover** adds a room for every Home Assistant area with something to follow (a comfort sensor, an air conditioner, a heater, a fan, a purifier, a dehumidifier or a dimmable light — not a hallway with only its door) and sets it up: temperature, CO₂, humidity and noise sensors (a weather station preferred over a device's own sensor; never the temperatures of machines — NAS, internet box, server, UPS, printer, fridge…), PM2.5, PM10 and air quality index sensors (those of the purifiers too), windows and doors (an appliance's own door, light or extractor fan is left out — fridge, freezer, dishwasher, oven, range hood, washer, dryer; recognised by integration such as Home Connect or Miele, by name, or by a program / operation-state entity on the device), air conditioner (only one that can cool), heaters (thermostats and radiators that heat but don't cool, pellet stoves with their pellet level, pilot wire presets), dehumidifiers with their tank sensor, fans with their natural / direct presets, purifiers with their auto / manual mode select or presets, dimmable lights (not the indicators of devices nor the floodlights of cameras; night lights flagged as such), the quiet morning of the bedrooms, and the night settings from their quiet presets and fan modes. Areas, bedrooms, night lights, indicators and machines are recognised by their names in English, French, German, Spanish, Italian, Dutch, Portuguese, Polish and Serbian (Garden, Jardin, Giardino, Tuin, Jardim, Ogród, Bašta / Башта…). The outdoor areas (garden, terrace, balcony…) with a sensor become outdoor places (an outdoor module counts by its device's area); outdoor sensors in no area — a sensor named outdoor, a city air quality index (Atmo France, WAQI…), and the weather entity when there is no outdoor temperature sensor — go to the other outdoor sensors. What is already set is kept, and running it again only adds what is new. Nothing is saved until **Save**. Each room shows the icon of its area (or one from its name), a **Type** (living space or annex — cellar, garage, workshop…), and folds into sections — **Sensors**, **Windows and doors**, **Devices**, **Lighting** (lights, quiet morning, naps), **Alerts** — each with a one-line summary; only what the room has is shown, and **+** buttons add the rest (a CO₂ sensor, a fan, a light, a nap, a customized alert…). Each device is a tile with its essential settings (thresholds, setpoints, night behaviour, tank, schedule…) and the rest under **Advanced**; an empty field shows the default it falls back to, greyed, and a switch its actual state. Discover suggests the annex type from the area name (cellar, garage, atelier, grenier, Keller, Werkstatt…)
- **Outdoors**: the outdoor places (garden, terrace…) with their temperature, air quality and noise sensors, and the other outdoor sensors (weather entity, city air quality index) with how the temperatures are combined
- **Alerts**: one line per alert with its state, threshold and severity; open it to change them (hysteresis, delay and escalation under **Advanced**). A second group, **Annex defaults**, holds the same fields for the annex rooms, tuned once for every annex
- **Schedule**: every time window on one 24-hour line with the time now — quiet hours (notifications), quiet night (devices and lights), quiet morning (bedroom lights) and window boost — and their times, all in one place
- **Settings**: notifications (where, presence, grouping, reminder; the rest under **Advanced**), device control (the air conditioner, fan, purifier, dehumidifier and heating defaults folded, each with its icon; the heating ones in setpoints, schedule and anticipation, EDF Tempo and safety) and adaptive lighting (the brightness of each moment on one row, the warmth only when it is on)
- **Pickers**: each one lists only the entities that fit — temperature, humidity, CO₂, noise, PM2.5 and PM10 sensors by their device class, air quality indexes (the `aqi` class, a level in words, or an air quality service such as Atmo France, WAQI or AirVisual), outdoor temperature sensors and weather entities, door, window and opening sensors, presence entities (zone, person, group, tracker, boolean, occupancy or presence sensor, calendar), schedules (`schedule` and `input_boolean` helpers), EDF Tempo colours (enum sensors), off-peak hours, tank full sensors (`problem` class), dehumidifiers (the dehumidifier class, or a plug). Another entity still goes in the YAML
- **YAML**: the configuration of Smart Comfort only, as it goes under `smart_comfort:` in `configuration.yaml` (the defaults are not repeated), with a **Copy** button — to move to YAML or keep a copy. Unsaved changes are included

Changes are checked and saved with **Save** (or dropped with **Discard**); the integration reloads with them, and the page keeps following its status. Only the settings that differ from the defaults are stored. When the configuration comes from YAML, the page says so, with a **Reload the YAML** button: only what changed in the YAML is applied, and the page tells which settings changed here it replaced.

Each tab has its own address, e.g. `/smart-comfort/rooms` (the addresses of earlier versions, `/notifications` and `/control`, open **Settings**).

| Overview of the Smart Comfort panel | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-overview.png" alt="Overview of the Smart Comfort panel" width="700"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-overview-dark.png" alt="Overview of the Smart Comfort panel, dark mode" width="700"> |

<details>
<summary>More screenshots</summary>

| The panel's item in the sidebar, with the badge of the active alerts | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-sidebar.png" alt="The Smart Comfort item in the sidebar, with the badge of the active alerts" width="700"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-sidebar-dark.png" alt="The Smart Comfort item in the sidebar, with the badge of the active alerts, dark mode" width="700"> |

| Discover offered in the overview while nothing is set up | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-start.png" alt="Discover offered in the overview while nothing is set up" width="700"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-start-dark.png" alt="Discover offered in the overview while nothing is set up, dark mode" width="700"> |

| Rooms found by Discover, before saving | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-discover.png" alt="Rooms found by Discover, before saving" width="700"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-discover-dark.png" alt="Rooms found by Discover, before saving, dark mode" width="700"> |

| The Activity tab: what Smart Comfort did and why, by day | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-activity.png" alt="The Activity tab: what Smart Comfort did and why, by day" width="700"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-activity-dark.png" alt="The Activity tab, dark mode" width="700"> |

| A room in the Smart Comfort panel | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-room.png" alt="A room in the Smart Comfort panel" width="591"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-room-dark.png" alt="A room in the Smart Comfort panel, dark mode" width="591"> |

| The Outdoors tab | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-outdoors.png" alt="The outdoor places and the other outdoor sensors" width="698"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-outdoors-dark.png" alt="The outdoor places and the other outdoor sensors, dark mode" width="698"> |

| Alert settings in the Smart Comfort panel | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-alerts.png" alt="Alert settings in the Smart Comfort panel" width="698"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-alerts-dark.png" alt="Alert settings in the Smart Comfort panel, dark mode" width="698"> |

| The day on one line: quiet hours, quiet night, quiet morning, window boost | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-schedule.png" alt="The Schedule tab" width="698"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-schedule-dark.png" alt="The Schedule tab, dark mode" width="698"> |

| Adaptive lighting settings | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-lighting.png" alt="Adaptive lighting settings in the Settings tab" width="700"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-lighting-dark.png" alt="Adaptive lighting settings in the Settings tab, dark mode" width="700"> |

| Quiet morning and naps of a bedroom | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-naps.png" alt="Quiet morning and nap slots of a bedroom" width="700"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-naps-dark.png" alt="Quiet morning and nap slots of a bedroom, dark mode" width="700"> |

| The YAML tab: the configuration as it goes in `configuration.yaml` | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-yaml.png" alt="The YAML tab" width="698"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-yaml-dark.png" alt="The YAML tab, dark mode" width="698"> |

| Settings: the configuration kept in `smart_comfort.yaml` | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-settings-file.png" alt="The configuration source card: smart_comfort.yaml, included files, editing and monitoring switches" width="698"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-settings-file-dark.png" alt="The configuration source card, dark mode" width="698"> |

| The YAML tab with `smart_comfort.yaml` | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-yaml-file.png" alt="The YAML tab showing the content of smart_comfort.yaml" width="698"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-yaml-file-dark.png" alt="The YAML tab with smart_comfort.yaml, dark mode" width="698"> |

</details>

### Example

```yaml
smart_comfort:
  notify:
    - notify.family            # a notify group, or notify.mobile_app_…
  outdoor_temperature: [weather.home]       # outdoor sensors in no outdoor place
  outdoor_aggregate: min       # min avoids a sensor in the sun
  outdoor_air_quality: [sensor.atmo_france_qualite_globale_rennes]
  quiet_start: "22:30"
  quiet_end: "08:00"
  presence: zone.home
  url: homeassistant://navigate/lovelace/comfort

  alerts:                        # living-space defaults
    too_hot: { threshold: 27, delay: 15, escalation: 1 }
    close_windows: { min_outdoor: 27, severity: critical }
    co2_high: { threshold: 1300 }
    polluted_air: { threshold: 25, pm10_threshold: 50, aqi_threshold: 3 }

  annex_alerts:                  # defaults of the annex rooms, same fields
    too_cold: { threshold: 4 }   # frost protection

  control:
    start: "09:00"             # window boost hours
    end: "21:00"
    night_start: "22:00"       # quiet night
    night_end: "07:00"
    climate: { night_fan_mode: silent }
    fans: { on_above: 23, off_below: 22, percentage: 50, open_percentage: 100, night_percentage: 20 }
    purifiers: { open_percentage: 100, keep_on: true }

  rooms:
    - name: Living room
      temperature: sensor.living_room_temperature
      co2: sensor.living_room_co2
      pm25: [sensor.living_room_purifier_pm2_5_density]   # lists: the worst counts
      air_quality: [sensor.living_room_purifier_air_quality]
      openings:
        - binary_sensor.living_room_window
        - binary_sensor.living_room_french_door
      climate: climate.living_room_ac
      fans:
        - entity_id: fan.living_room_fan
          preset: Natural
          open_preset: Standard
      purifiers:
        - entity_id: fan.living_room_purifier
          mode_select: select.living_room_purifier_mode
          open_mode: manual
          closed_mode: automatic

    - name: Bedroom
      temperature: sensor.bedroom_temperature
      noise: sensor.bedroom_sound_level
      openings: [binary_sensor.bedroom_window]
      alerts:
        too_hot: { threshold: 25 }   # overrides for this room only
      purifiers:
        - entity_id: fan.bedroom_purifier
          open_preset: Favorite
          closed_preset: Auto
          night_preset: Sleep        # quieter at night
      lights:
        - light.bedroom
        - entity_id: light.bedroom_night_light
          night_only: true           # set only at night

    - name: Bathroom
      humidity: sensor.bathroom_humidity

    - name: Cellar
      type: annex                # frost and mould only, out of the home's comfort score
      temperature: sensor.cellar_temperature
      humidity: sensor.cellar_humidity

  outdoors:
    - name: Terrace
      temperature:
        - sensor.outdoor_north_temperature
        - sensor.outdoor_south_temperature
      noise: [sensor.street_sound_level]
    - name: Garden
      air_quality: [sensor.garden_aqi]
```

### General options

| Option | Default | Description |
|---|---|---|
| `notify` | none | Notify actions the alerts go to |
| `outdoor_temperature` | none | Outdoor sensors (or `weather` entities, their `temperature` attribute), with those of the outdoor places; unavailable ones are ignored |
| `outdoor_aggregate` | `min` | `min`, `max` or `mean` of the outdoor temperature sensors |
| `outdoor_noise` | none | Outdoor sound level sensors (dB, mean of the available ones, with those of the outdoor places) for the noise alerts |
| `outdoor_air_quality` | none | Outdoor air quality index sensors (the worst of the available ones, with those of the outdoor places) for the air alerts |
| `outdoor_humidity` | none | Outdoor relative humidity sensors (%, mean of the available ones, with those of the outdoor places): with the outdoor temperature, tells whether airing dries a damp room (`air_to_dry`) |
| `digest_window` | 5 min | Wait for other alerts before sending one grouped notification. Critical alerts don't wait |
| `reminder` | 0 | Minutes after which a problem still going on is notified again. 0: never (only when it gets worse) |
| `snooze_duration` | 240 min | Duration of the **Snooze** button and of the `snooze` action by default |
| `startup_grace` | 10 min | Nothing is sent during this time after Home Assistant starts |
| `quiet_start` / `quiet_end` | none | Quiet hours (may cross midnight): only critical alerts are sent |
| `presence` | none | One entity or a list: zones (`zone.home`: number of people), persons, groups, trackers or booleans — nobody is home when none of them says so — and calendars (a Google calendar of absences, holidays…): away while one of their events is on. While nobody is home, only critical alerts are sent and the heating goes to its away setpoint |
| `clear_when_resolved` | `true` | Remove the notification once every notified problem is over |
| `critical_volume` | 0.5 | Volume of the iOS critical sound, 0 to 1 |
| `url` | none | Opened when the notification is tapped |
| `tag` | `smart_comfort` | Notification tag: each notification replaces the previous one |
| `hide_header` | `off` | Hide the dashboards' top bar (title, menu, buttons; the view tabs stay) and the Smart Comfort panel's top bar (its tabs stay): `off`, `everyone` or `non_admins`. Add `?show_header` to a dashboard's address to see it anyway |

### Alerts

Set under `alerts:` for every living-space room, under `annex_alerts:` for every annex room, and under `rooms[].alerts:` for one room (either type). A room's `type` is `living_space` (the default) or `annex` (cellar, garage, workshop, laundry, attic…); an annex uses the `annex_alerts` defaults instead of `alerts` and is kept out of the home's Overview comfort score. The built-in annex defaults keep only frost (`too_cold` at 5 °C) and mould (`humidity_high` at 80 %) plus `polluted_air`, with `too_hot`, `ventilate`, `close_windows`, `window_open_cold`, `co2_high`, `noise_high`, `noisy_outside` and `bad_air_outside` off; `annex_alerts` overrides them for all annexes at once, and `rooms[].alerts:` still wins for one room.

| Alert | Condition | Default (living space) |
|---|---|---|
| `too_hot` | temperature > `threshold` | 27 °C, warning |
| `too_cold` | temperature < `threshold` (a room Smart Comfort heats to a lower setpoint — eco, away, frost protection: below that setpoint − 1 °C) | 17 °C, warning |
| `ventilate` | openings closed, temperature ≥ `min_indoor` and ≥ outdoor + `threshold` | 24 °C, +2 °C, info |
| `close_windows` | an opening open, outdoor ≥ `min_outdoor` and ≥ temperature + `threshold` | 25 °C, +0.5 °C, warning |
| `window_open_cold` | an opening open for the delay, outdoor ≤ `max_outdoor`, and the room has no `too_hot`, `co2_high`, `polluted_air` or `humidity_high` problem | 12 °C, 20 min, **disabled** |
| `co2_high` | CO₂ > `threshold` | 1200 ppm, info |
| `polluted_air` | PM2.5 > `threshold`, or PM10 > `pm10_threshold`, or the air quality level > `aqi_threshold` (room `pm25`, `pm10`, `air_quality` sensors) | 25 µg/m³, 50 µg/m³, 3, warning |
| `humidity_high` | humidity > `threshold` | 70 %, info |
| `condensation_risk` | the coldest surface less than `threshold` above the dew point of the room's air (room `temperature` and `humidity`; `surface_temperature` sensor, else estimated) | 2 °C, 30 min, info |
| `air_to_dry` | the room has `humidity_high` or `condensation_risk` (pending or alerting), its openings are closed, the outdoor air holds at least `threshold` less water, outdoor ≥ `min_outdoor` (`outdoor_humidity` sensors) | 2 g/m³, 5 °C, info |
| `tank_full` | a dehumidifier's `tank` sensor is on | warning |
| `heating_fault` | a heater heats on Smart Comfort's command, openings closed, the room at least 1 °C below the setpoint the device reports, and it hasn't warmed by 0.3 °C for `heating.fault_after` | warning |
| `pellets_low` | a stove's `pellets` level < `threshold` | 20 %, warning |
| `noise_high` | room noise > `threshold` (room `noise` sensor) | 60 dB, info |
| `noisy_outside` | an opening open, outdoor noise > `threshold` (outdoor noise sensors) | 65 dB, info |
| `bad_air_outside` | an opening open, outdoor air quality level > `threshold` (outdoor air quality sensors) | 3 (degraded), info |

`polluted_air` ends at or below `threshold` − `hysteresis` (25 − 10 = 15 µg/m³ of PM2.5), `pm10_threshold` − `pm10_hysteresis` (50 − 20 = 30 µg/m³) and `aqi_threshold` − `aqi_hysteresis` (3 − 1: level 2), after 10 minutes by default; its value is the first reading over its threshold, PM2.5 first, with its unit (`metric` attribute: `pm25`, `pm10` or `aqi`). The room sensors are lists (`pm25`, `pm10`, `air_quality`): the worst one counts. The air quality index is read like the outdoor one (see below), except a HomeKit one (`homekit_controller`, 1 excellent … 5 poor), taken as is: level 4 (inferior) and 5 (poor) are polluted by default, a US AQI from 151. While the alert is on, the purifiers of the room are boosted with their window boost settings (`open_mode` / `open_preset` / `open_percentage`), at any hour but not at night for a purifier with night settings, and go back to the state they had before (or their closed preset / mode) once it ends; a purifier changed by hand is left alone for the manual override. With `suppress_when_handled`, the alert isn't notified while a purifier is boosted.

`condensation_risk` compares the dew point of the room's air (from its temperature and humidity) with the temperature of its coldest wall or window: a `surface_temperature` sensor on the room, or, without one, an estimate of a cold spot from the indoor and outdoor temperatures (75 % of the way from the outdoor to the indoor one, the EN ISO 13788 mould limit). `air_to_dry` compares the water held by the indoor and outdoor air (g/m³), and like `ventilate` takes `max_outdoor_noise` and `max_outdoor_air`. Both are handled — not notified with `suppress_when_handled` — while a dehumidifier of the room dries, as `humidity_high` is; `too_cold` is while a heater heats.

`window_open_cold` stays quiet while the room airs out: as long as it is too hot, or its CO₂, polluted air, humidity or condensation risk is above its threshold (pending or alerting, hysteresis included), an open window is no alert, and one already on ends. Its delay starts again once that problem is over.

`ventilate` also takes `max_outdoor_noise` (65 dB) and `max_outdoor_air` (3): no suggestion to open while the outdoor noise or air quality level is above them. Without an outdoor noise or air quality sensor (or while it is unavailable) it doesn't hold anything back.

### Outdoor places

Under `outdoors:`, one entry per place: `name`, and lists of entities `temperature` (sensors or `weather` entities), `air_quality`, `noise` and `humidity`. Their sensors add up with the top-level `outdoor_temperature`, `outdoor_air_quality`, `outdoor_noise` and `outdoor_humidity`.

Air quality is read as a level from 1 (good) to 6 (extremely poor): a European index (Atmo France, EAQI) as is, a US AQI (device class `aqi`, or a value above 6) by its bands (≤ 50: 1, ≤ 100: 2, ≤ 150: 3, ≤ 200: 4, ≤ 300: 5, above: 6), a text state (`good`, `fair`, `moderate`, `poor`, `very_poor`, `extremely_poor`, `bon`, `mauvais`…) by its name. 0 means no data (Atmo).

Each alert also takes `enabled`, `hysteresis` (how far back past the threshold the value must go for the problem to end), `delay` (minutes the condition must hold), `severity` (`info`, `warning`, `critical`) and `escalation` (notify again when the value gets this much worse; 0: never).

### Device control

The first rows (`enabled`, `start` / `end`, `manual_override`, `suppress_when_handled`, `night_start` / `night_end`, `display_off` / `display_on`, `shower_rise` / `shower_boost`) are global: set them under `control:` only. The `climate.*`, `fans.*`, `purifiers.*`, `dehumidifiers.*`, `heating.*` and `covers.*` options are set under `control:` for every room, under `rooms[].control:` for one room, and on the device item itself for one device (without the prefix). A room's devices: `climate` (one air conditioner), `fans`, `purifiers`, `dehumidifiers` (`humidifier` or `switch` entities) `heating` (`climate` entities; one that is also the room's air conditioner is left to it) and `covers` (`cover` entities).

| Option | Default | Description |
|---|---|---|
| `enabled` | `true` | Control the devices (also the **Device control** switch) |
| `start` / `end` | 09:00 / 21:00 | Window boost hours of the fans and purifiers. Both empty (or equal): all day |
| `manual_override` | 60 min | A device changed by hand is left alone this long, then its target is applied again. 0: never paused |
| `suppress_when_handled` | `true` | No alert for a problem a device is handling on Smart Comfort's command: "too hot" while the room's air conditioner or fan runs, "polluted air" while its purifier is boosted, "high humidity", "condensation risk" and "open the windows (drier outside)" while a dehumidifier dries, "too cold" while a heater heats, "too hot" while the room's covers are closed for the sun — the covers alone only below the too hot threshold plus its escalation step (1 °C at least), so a room still warming behind them is notified |
| `night_start` / `night_end` | 22:00 / 07:00 | Quiet night hours: devices with night settings use them, and get no window boost |
| `display_off` / `display_on` | the quiet night | Hours the indicator lights and displays of the devices are off (e.g. 20:00 / 10:00) |
| `shower_rise` / `shower_boost` | 10 % / 30 min | A humidity rise of this many points within 10 minutes is a shower: the room's dehumidifiers and its fans that have a shower speed or preset are boosted this long (not at night for those with night settings). Empty: no shower detection |
| `display` | none | On a device item: its indicator light or display — a `light` or `switch` (on/off), a `number` (off: its minimum), a `select` (off: its off option, such as `Off` or `Fermer`). Off in the display hours and during the naps of the room; Smart Comfort acts only when these start or end, so one turned back on by hand stays on until the next change |
| `reset_at` | none | On a device item: a time it goes back to its normal state (closed preset / mode, temperature control), its manual pause ended |
| `climate.cool_above` / `off_below` | 23 / 21 °C | Cool above, turn off below |
| `climate.setpoint` / `fan_mode` | 22 °C / none | Setpoint and fan mode when cooling |
| `climate.closed_for` / `off_on_open` | 2 / 1 min | Openings closed for this long before cooling; off when one stays open this long |
| `climate.min_outdoor` | 18 °C | No cooling while the outdoor temperature is below this (Smart Comfort's own cooling stops 1 °C lower; a device cooled by hand is left alone). Empty: whatever the outdoor temperature; unknown outdoor temperature: cools |
| `climate.night_fan_mode` | none | Fan mode when cooling at night (e.g. `silent`) |
| `climate.wait_covers` / `fans.wait_covers` | 15 min | Before starting for the heat, wait this long after the room's covers closed (or will close, after their `delay`) for the sun: they may be enough. 0: don't wait |
| `fans.on_above` / `off_below` | 23 / 22 °C | On above, off below. Leave both empty for fans driven by the windows only |
| `fans.percentage` / `preset` | 50 % / none | When on |
| `fans.open_percentage` / `open_preset` | 100 % / none | While a window is open in the boost hours |
| `fans.off_preset` | none | Preset set before turning off (the fan restarts in it) |
| `fans.night_percentage` / `night_preset` | none | Speed and preset when on at night (unset: the day ones) |
| `fans.shower_percentage` / `shower_preset` | none | Speed and preset after a shower (a bathroom extractor); neither: no shower boost |
| `purifiers.open_percentage` / `open_preset` | 100 % / none | While a window is open in the boost hours, and while the room's air is polluted |
| `purifiers.closed_preset` | none | When the windows are closed. Without it (nor `closed_mode`), the purifier goes back to the state it had before the boost |
| `purifiers.mode_select` / `open_mode` / `closed_mode` | none | A `select` entity and its options for the two states (e.g. `manual` / `automatic`) |
| `purifiers.keep_on` | `false` | Turn the purifier back on when it has been off for 10 seconds |
| `purifiers.night_percentage` / `night_preset` / `night_mode` | none | At night: speed, preset, mode select option (e.g. `Sleep`). An off purifier stays off; the state before the night comes back in the morning (or the closed preset / mode) |
| `dehumidifiers.on_above` / `off_below` | 65 / 55 % | Dry above, stop below (hysteresis band in between); also dries while the room has a `condensation_risk` alert |
| `dehumidifiers.mode` / `target_humidity` | none | Mode and target humidity set when drying (humidifier entities) |
| `dehumidifiers.boost_mode` | none | Mode after a shower (unset: `mode`) |
| `dehumidifiers.night_mode` / `night_off` | none / `false` | At night: its quiet mode, or off. One that was drying when the night began dries again in the morning, until `off_below` |
| `dehumidifiers.tank` | none | Tank full `binary_sensor`: the `tank_full` alert, and the device left alone until emptied (Discover finds it) |
| `dehumidifiers.off_on_open` | 5 min | Off when an opening stays open this long (airing dries the room) |
| `dehumidifiers.prefer_airing` / `airing_wait` | `true` / 30 min | While `air_to_dry` suggests opening the windows, wait this long — from when the room became damp — before starting to dry |
| `heating.comfort` / `eco` / `frost` / `away` | 20 / 17 / 7 / 16 °C | Setpoints of the modes |
| `heating.comfort_preset` / `eco_preset` / `frost_preset` / `away_preset` | none | Pilot wire radiators: the preset of each mode, set instead of a setpoint (Discover picks them); away and frost protection without their own preset use the eco one, eco without its own the comfort one. Give a radiator driven by presets its comfort preset: without one it gets a setpoint, which it may not take. A preset can't be lowered by a few degrees: on red Tempo days a radiator with comfort and eco presets stays at eco |
| `heating.schedule` | none | `schedule` helper (or any on/off entity, such as an `input_boolean` for a guest room): on = comfort, off = `schedule_off`. Without one: comfort, frost protection in an annex. While nobody is home (the `presence` option), the away setpoint when it is lower — never warmer than eco, and frost protection stays |
| `heating.schedule_off` | `eco` | The mode outside the schedule's slots: `eco`, or `frost` protection (a room unused then; a guest room heated only while its boolean is on). Anticipation starts comfort early from either |
| `heating.preheat` / `preheat_max` | `true` / 120 min | Comfort starts early, from the room's learnt warm-up rate (°C/h, 1 until learnt), at most this long before the schedule turns on (its `next_event`) |
| `heating.off_on_open` | 5 min | Frost protection when an opening stays open this long |
| `heating.max_outdoor` | 16 °C | Heating off while it is at least this warm outdoors, back on 1 °C below. Empty: never off. Heaters stay off while the room's air conditioner cools, and the air conditioner doesn't cool while they heat |
| `heating.tempo` / `tempo_tomorrow` | none | EDF Tempo colour sensors of today and tomorrow (`Rouge`, `red`, `TEMPO_BLANC`, 1–3…) |
| `heating.tempo_red` / `tempo_white` / `tempo_preheat` | 2 / 0 / 1 °C | Comfort and eco setpoints lowered on red / white days, raised in the off-peak hours before a red day (never below frost protection) |
| `heating.offpeak` / `offpeak_start` / `offpeak_end` | none / 22:00 / 06:00 | Off-peak hours: an on/off entity (`on`, `HC`…), else these times |
| `heating.stove` / `pellets` | `false` / none | A pellet stove, its pellet level sensor (`pellets_low` alert) |
| `heating.backup` / `backup_margin` | `false` / 1 °C | A backup heater: at eco while a stove of the home heats and on red Tempo days, unless the room is this far below comfort |
| `heating.fault_after` | 90 min | Heating that doesn't warm the room this long: the `heating_fault` alert |
| `covers.facing` / `azimuth` | none | The facade the cover faces (`north`, `northeast`, `east`, `southeast`, `south`, `southwest`, `west`, `northwest`: the sun within 67.5° of it), or a sun azimuth range `[from, to]` in degrees (clockwise, may cross north). It shades only while the sun is there (`sun.sun`). Neither: wherever the sun is |
| `covers.close_above` / `open_below` | 24 / 23 °C | Closes once it is this warm outdoors, reopens below `open_below` |
| `covers.room_above` | none | Also closes once the room is this warm (the gap between the outdoor thresholds as hysteresis). Empty: the outdoor threshold only |
| `covers.position` | none | Protection position (%, 0 closed). Empty: closed, or fully deployed for an awning (device class `awning`). A cover that takes no position is closed (opened from 50 %). Never higher than the cover was before the protection: one already lower (closed by hand) is left as it is |
| `covers.open_position` | 50 % | With an opening open behind it (`openings`, else the room's), no lower than this. Empty: it doesn't move while one is open |
| `covers.openings` | the room's | The openings behind the cover |
| `covers.delay` | 10 min | A condition must hold this long before the cover closes or reopens (no flapping) |
| `covers.min_elevation` | 10° | Sun elevation from which it shades (2° lower to reopen) |
| `covers.illuminance` / `min_illuminance` | none / 20000 lx | An illuminance sensor: closes only while it is brighter than this (half of it to reopen) — real sun, not clouds |
| `covers.wind` / `max_wind` | none / 40 | A wind speed sensor (in its own unit): an awning is retracted from `max_wind`, until 15 min after it drops — even after a change by hand, and again if it is deployed meanwhile; another cover closed for the sun goes back to its position |
| `covers.presence` | none | An occupancy or presence entity: the cover doesn't move while it is on. No cover moves during the quiet night, nor during the naps of its room |

An air conditioner in another mode than `cool` or `off` (heat, dry…) is left alone by the temperature control, but turned off when an opening stays open.

A cover closed for the sun goes back, when the protection ends, to the position it had before (fully open, or retracted for an awning, when it reported none); a cover Smart Comfort didn't close is never opened. Moved by hand, it is left alone for `manual_override`. A restore that fails or can't be sent (the cover unavailable) is tried again, unless the cover is moved by hand meanwhile. Discover adds the `cover` entities of the shutter, blind, curtain, shade and awning classes (no garage door, gate or door), with the outdoor illuminance sensor, the outdoor wind sensor for the awnings, and the occupancy sensor of a bedroom; the covers of an outdoor area (a terrace's awning) go to a room of that area, of the annex type (no comfort score, no comfort alert). Set each one's `facing`.

Presets and modes depend on each device: set them on the device item (Discover picks them from the device's own list), not under `control:`. The panel offers them per device only.

```yaml
      fans:
        - entity_id: fan.living_fan
          preset: Naturel
          open_preset: Standard
          display: number.living_fan_screen_brightness
      purifiers:
        - entity_id: fan.bedroom_purifier
          open_preset: Favorite
          closed_preset: Auto
          night_preset: Sleep
          display: light.bedroom_purifier_indicator_light
          reset_at: "20:40"          # back to Auto, even after a change by hand
```

```yaml
smart_comfort:
  outdoor_humidity: [sensor.garden_humidity]
  control:
    heating:
      schedule: schedule.heating          # on: comfort, off: eco
      tempo: sensor.rte_tempo_today
      tempo_tomorrow: sensor.rte_tempo_tomorrow
  rooms:
    - name: Cellar
      type: annex                          # frost protection, mould watch
      temperature: sensor.cellar_temperature
      humidity: sensor.cellar_humidity
      dehumidifiers:
        - entity_id: humidifier.cellar
          tank: binary_sensor.cellar_tank_full
          night_mode: sleep
    - name: Living room
      heating:
        - entity_id: climate.pellet_stove
          stove: true
          pellets: sensor.pellet_stove_level
    - name: Bedroom
      heating:
        - entity_id: climate.bedroom_radiator
          comfort_preset: comfort          # pilot wire
          eco_preset: eco
          frost_preset: frost
          backup: true                     # eco while the stove heats
    - name: Guest room
      heating:
        - entity_id: climate.guest_radiator
          schedule: input_boolean.guests   # on: comfort
          schedule_off: frost              # otherwise frost protection
```

```yaml
smart_comfort:
  control:
    covers:
      close_above: 24                      # outdoors
      open_below: 23
      illuminance: sensor.garden_illuminance
  rooms:
    - name: Bedroom
      covers:
        - entity_id: cover.bedroom_shutter
          facing: south
          position: 20                     # protection at 20 %
          presence: binary_sensor.bedroom_occupancy
    - name: Office
      covers:
        - entity_id: cover.office_blind
          azimuth: [200, 300]              # west, with the sun from 200° to 300°
          room_above: 26
    - name: Terrace
      covers:
        - entity_id: cover.terrace_awning
          facing: southwest
          wind: sensor.garden_wind_speed   # retracted from 40 km/h
```

Thresholds, setpoints and messages are in °C; sensors in °F or K are converted, and the setpoints sent to the devices are converted to Home Assistant's unit. An opening unavailable for 10 minutes (dead battery…) is left out of its room instead of blocking its alerts and devices (`ignored_openings` attribute of the room sensor). The problems of a sensor removed from a room end.

### Adaptive lighting

Set under `lighting:` for every light, under `rooms[].lighting:` for the lights of one room, and on the light item itself (`rooms[].lights:`) for one light. `enabled` and `transition` are global.

| Option | Default | Description |
|---|---|---|
| `enabled` | `true` | Adapt the lights (also the **Adaptive lighting** switch) |
| `day` | 100 % | Brightness with the sun up (elevation above 6°) |
| `evening` | 60 % | Brightness once the sun is down (below −6°); in between, a blend of the two |
| `night` | 15 % | Brightness in the quiet night hours (`control.night_start` / `night_end`) |
| `warmth` | `true` | Also set the color temperature, for the lights that support it. `false`: brightness only |
| `day_kelvin` / `evening_kelvin` / `night_kelvin` | 4000 / 2700 / 2200 K | Color temperature by time of day (within what each light can do) |
| `transition` | 120 s | Duration of the gradual changes; a light just turned on gets its brightness at once |
| `morning` | 40 % | Brightness of the quiet morning (rooms with `quiet_morning`), from the end of the night until `morning_end` |
| `morning_end` | 09:30 | End of the quiet morning (global) |
| `quiet_morning` | `false` | Dimmer lights in the morning for this room or light (Discover sets it on bedrooms) |
| `nap` | 15 % | Brightness during the nap slots of the room (`rooms[].naps`) |
| `morning_kelvin` / `nap_kelvin` | 3000 / 2200 K | Color temperature of the quiet morning and of the naps |
| `night_only` | `false` | On a light item: a night light, set only in the night hours and the naps, left alone by day |

Naps are set per room under `rooms[].naps:` — slots (`start`, `end` and optionally `days`, `mon` … `sun`, every day when none) and/or on/off entities: a nap while one is on (a core `schedule` helper, an `input_boolean` for an unplanned nap…). A `schedule` helper lets [House Rules](https://github.com/juju35/ha-house-rules) read the same naps: they are defined once for both integrations. In the panel: room → Lighting → **Nap** (a slot) or **Nap schedule** (an entity). Discover never adds any. Order of precedence: night, nap, quiet morning, then day / evening.

Only the lights that are on are set: Smart Comfort never turns a light on or off. A brightness or warmth changed by hand pauses the light until it is turned off, or for `control.manual_override` minutes. On/off-only lights are left alone.

```yaml
smart_comfort:
  lighting:
    evening: 50
    night: 10
    warmth: false              # brightness only
  rooms:
    - name: Living room
      lights: [light.living_room, light.sofa]
      lighting: { evening: 70 }  # this room only
    - name: Kids' bedroom
      lights: [light.kids, { entity_id: light.kids_night_light, night_only: true }]
      lighting: { quiet_morning: true }   # dimmer until morning_end (09:30)
      naps:
        - { start: "13:30", end: "15:30", days: [sat, sun] }
        - schedule.kids_nap          # shared with House Rules
```

### Lights on presence: moved to House Rules

Since 2.0, Smart Comfort no longer turns lights on and off with presence: [House Rules](https://github.com/juju35/ha-house-rules) does it (`presence_light`), with everything it did here — several sensors, a light level sensor, a presence that must last, slots with their brightness, color and delay, slots during the naps, lights kept off during the naps. Smart Comfort keeps the adaptive lighting, the naps and the displays.

A room that still has `presence:` keeps working for everything else: its lights on presence are no longer applied, and a repair lists the rooms. To move them:

1. Install House Rules (1.3.0 or later) from the Marketplace.
2. In its panel, **Settings → Import → Analyze**: a `presence_light` rule per room, read from Smart Comfort's configuration, with the room's sensors, light level sensor and lights, and the naps of every room (a `schedule` helper keeps them shared by both integrations). Pick them and **Import**.
3. Remove `presence:` from these rooms in Smart Comfort (in the panel: room → Lighting → the bin next to *Lights on presence*). The repair goes.
4. A light whose House Rules slots set its brightness or color at every hour can leave the room's `lights` here: the adaptive lighting would otherwise give it the brightness of the moment as soon as it is turned on.

### Cards

The integration adds its cards to the dashboards itself (no resource to add), for any user: the card (`custom:smart-comfort-card`), the mini card (`custom:smart-comfort-mini-card`), its compact version, and the activity card (`custom:smart-comfort-activity-card`).

#### Card (`custom:smart-comfort-card`)

Everything at a glance: every alert with since when and its state (snoozed, handled by a device, seen), a tile per room with its temperature (else humidity, else CO₂) and its main problem, the notifications, device control and adaptive lighting switches (a tap turns them on or off), and the latest activity. It is what the mini card shows once switched to its full view. A tap on an alert or a room opens its comfort sensor.

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/card.png" alt="The card: alerts, rooms, switches and activity" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/card-dark.png" alt="The card, dark mode" width="400"> |

```yaml
type: custom:smart-comfort-card
title: Smart Comfort        # optional
show_title: false           # optional: no title (shown by default)
show_subtitle: false        # optional: no subtitle (shown by default)
illustration: false         # optional: classic header, no illustration (shown by default)
illustration_theme: night   # optional: auto (default: follows the Home Assistant theme, night with a dark theme, day with a light theme), day or night
rooms: [Living room]        # optional: only these rooms, their names as shown in the panel
activity: 5                 # activity entries (5 by default, 0 for none)
```

**Illustrated header** (card and mini card, 90 px): the room's wall with an air conditioner and a thermometer, on a parquet floor strip — a green thermometer when all is well, the sun and a red thermometer when a room is too hot (heat waves at night), a snowflake and a low blue thermometer when it is too cold, an alert sign for any other problem, and the air conditioner blowing with the thermometer going down while a device cools a room. The icon's colour is the status: green all good, grey only snoozed or handled alerts, blue cooling, amber an alert to deal with, red a critical one. It turns to night when the sun is down or the Home Assistant theme is dark, honours reduced motion, and `illustration: false` brings back the classic header with its status pill.

| Animated header | Light | Dark |
|---|---|---|
| Too hot: the mercury rises and the sun turns (heat waves at night). | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/header-hot.gif" alt="Header, hot" width="368"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/header-hot-dark.gif" alt="Header, hot, dark mode" width="368"> |
| Too cold: the snowflake bobs by the low thermometer. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/header-cold.gif" alt="Header, cold" width="368"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/header-cold-dark.gif" alt="Header, cold, dark mode" width="368"> |
| Cooling: the air conditioner blows, its light blinks and the mercury goes down. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/header-cool.gif" alt="Header, cool" width="368"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/header-cool-dark.gif" alt="Header, cool, dark mode" width="368"> |
| Another alert: the alert sign pulses. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/header-warn.gif" alt="Header, warn" width="368"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/header-warn-dark.gif" alt="Header, warn, dark mode" width="368"> |

**Panel top bar**: the same states, across the panel's page.

| Animated top bar | Light | Dark |
|---|---|---|
| Too hot. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-header-hot.gif" alt="Panel top bar, hot" width="480"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-header-hot-dark.gif" alt="Panel top bar, hot, dark mode" width="480"> |
| Too cold. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-header-cold.gif" alt="Panel top bar, cold" width="480"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-header-cold-dark.gif" alt="Panel top bar, cold, dark mode" width="480"> |
| Cooling. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-header-cool.gif" alt="Panel top bar, cool" width="480"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-header-cool-dark.gif" alt="Panel top bar, cool, dark mode" width="480"> |
| Another alert. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-header-warn.gif" alt="Panel top bar, warn" width="480"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-header-warn-dark.gif" alt="Panel top bar, warn, dark mode" width="480"> |

In a Sections view the card is a whole section wide (at least 6 columns). With `rooms` set to a single room, its activity is that room's.

#### Mini card (`custom:smart-comfort-mini-card`)

The alerts of the moment (the ones to deal with first, then the snoozed or handled ones), the outdoor temperature, and the notifications, device control and adaptive lighting switches, which a tap turns on or off. Its button at the top right switches it to the full card — every alert with since when and its state (snoozed, handled by a device, seen), a tile per room with its temperature (else humidity, else CO₂) and its main problem, the latest activity — and back; a click anywhere outside the card brings it back to the compact view too. A tap on an alert or a room opens its comfort sensor.

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/card-mini.png" alt="The mini card: alerts of the moment and switches" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/card-mini-dark.png" alt="The mini card, dark mode" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/card-mini-full.png" alt="The mini card switched to the full card: alerts, rooms and activity" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/card-mini-full-dark.png" alt="The full card, dark mode" width="400"> |

```yaml
type: custom:smart-comfort-mini-card
title: Smart Comfort        # optional
show_title: false           # optional: no title (shown by default)
show_subtitle: false        # optional: no subtitle (shown by default)
illustration: false         # optional: classic header, no illustration (shown by default)
illustration_theme: night   # optional: auto (default: follows the Home Assistant theme, night with a dark theme, day with a light theme), day or night
rooms: [Living room]        # optional: only these rooms, their names as shown in the panel
alerts: 3                   # alerts listed in the compact view (3 by default)
activity: 5                 # activity entries in the full card (5 by default, 0 for none)
zoom: false                 # optional: no full card button
```

In a Sections view the mini card is 6 columns wide (half a section), the full card a whole section. On a narrow card the switches keep their icon only. With `rooms` set to a single room, the activity of the full card is that room's.

#### Activity card (`custom:smart-comfort-activity-card`)

The latest activity of Smart Comfort, live: devices turned on or off and why, lights adjusted, notifications sent, changes made by hand.

It opens on the same illustrated header as the other cards: the room of the Smart Comfort card for the state of the home (hot, cold, cooling, an alert, all good), the history icon in the colour of the status, a pill counting today's entries and the latest entry under the title, over the parquet floor.

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/card-activity.png" alt="The activity card: the latest activity of Smart Comfort" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/card-activity-dark.png" alt="The activity card, dark mode" width="400"> |

```yaml
type: custom:smart-comfort-activity-card
title: Smart Comfort        # optional ("" for no header)
show_title: false           # optional: no title (shown by default)
illustration: false         # optional: the classic header instead of the illustrated one (default: true)
illustration_theme: night   # optional: auto (default: follows the Home Assistant theme), day or night
limit: 10                   # entries shown (10 by default)
kinds: [device, lighting]   # optional: device, lighting, presence (before 2.0), display, notified, manual, reset, failed
room: Living room           # optional: one room only, its name as shown in the panel
```

In a Sections view the card is at least 6 columns wide (half a section): narrower, its lines would hold a word each. The visual editor lists the kinds by their translated names.

The activity (the last 300 entries) is kept across restarts. It is also available to any user with the WebSocket command `smart_comfort/activity` (`limit`), which sends the latest entries, then each new one.

### Entities

| Entity | Description |
|---|---|
| `sensor.smart_comfort_active_alerts` | Number of current problems. Attributes: `alerts` (room, kind, value, since, notified_at, snoozed, acknowledged, handled…), `snoozes`, `outdoor_temperature`, `outdoor_noise`, `outdoor_air_quality` |
| `sensor.smart_comfort_<room>_comfort` | `ok` or the main problem of the room. Attributes: `room_name`, readings, open and ignored openings, alerts, device targets and manual overrides |
| `sensor.smart_comfort_<room>_comfort_score` | How comfortable the room is now, 0 to 100 %: 100 with nothing wrong, minus 10 per *info* problem under way, 25 per *warning*, 50 per *critical* (the severity set for each alert), and short of an alert 5 per °C a heated room is below the setpoint its heater reports beyond 0.5 °C (at most 15; not while a too cold alert is on) and, in a living space, 1 per % of humidity outside 40–60 % (at most 10; not while a high humidity alert is on). Its long-term statistics give the day's, the week's or the month's comfort in a statistics card or graph |
| `sensor.smart_comfort_last_notification` | Time of the last notification. Attributes: `title`, `message`, `severity`, `alerts` |
| `calendar.smart_comfort_comfort_alerts` | The alerts as events: one per alert, from its start to its end (the ones going on end a minute ahead, so the calendar is `on` while they last). Summary `🌡️ Bedroom: Too hot`, location the room, description its worst value. Finished alerts are kept 90 days (at most 1000) |
| `switch.smart_comfort_notifications` | Send notifications (problems are still tracked when off) |
| `switch.smart_comfort_device_control` | Control the devices |
| `switch.smart_comfort_air_conditioner_control` | Control the air conditioners (under *Device control*). Turned off: the ones Smart Comfort was driving go back to rest (off), then all are left alone; the other devices are still controlled |
| `switch.smart_comfort_fan_control` | Control the fans (same) |
| `switch.smart_comfort_purifier_control` | Control the air purifiers (same) |
| `switch.smart_comfort_dehumidifier_control` | Control the dehumidifiers (same: those drying turned off) |
| `switch.smart_comfort_heating_control` | Control the heating (same: the heaters it set back to comfort) |
| `switch.smart_comfort_cover_control` | Control the covers (same: those it closed for the sun back to their position before) |
| `switch.smart_comfort_adaptive_lighting` | Adapt the brightness of the lights |
| `button.smart_comfort_notify_now` | Send every current problem now, ignoring quiet hours and the digest window |
| `button.smart_comfort_cancel_snoozes` | Cancel every snooze |

### Actions

| Action | Fields | Description |
|---|---|---|
| `smart_comfort.snooze` | `duration` (min), `rooms`, `kinds` | Don't notify for a while. Without `kinds`, problems that come up meanwhile in these rooms are snoozed too |
| `smart_comfort.unsnooze` | `rooms` | Cancel the snoozes |
| `smart_comfort.acknowledge` | `rooms`, `kinds` | No reminder nor escalation for the current problems until they end |
| `smart_comfort.notify_now` | | Send a summary now; returns `sent` |
| `smart_comfort.get_config` | | Returns the options in use (response only), to copy into the YAML or check what is set |
| `smart_comfort.reload` | | Reads `smart_comfort.yaml` (or `smart_comfort:`) again and applies only what changed since the last import; returns `applied` and `conflicts` (the settings where the YAML replaced a UI change) |

Rooms are given by name or id (`Living room` or `living_room`).

```yaml
action: smart_comfort.snooze
data:
  rooms: [Bedroom]
  duration: 480
```

### Events

- `smart_comfort_notified`: `at`, `title`, `message`, `severity`, `alerts`
- `smart_comfort_control`: `entity_id`, `action`, `data`, `target`, for each command sent to a device

### Diagnostics

**Settings → Devices & services → Smart Comfort → ⋮ → Download diagnostics** gives the options and the current state (alerts, snoozes, rooms with their readings and device targets, outdoor values, switches, last notification), to attach to an issue. The notifiers (`notify`) and the notification link (`url`) are redacted.

## How it works

Every 30 seconds, and a few seconds after a watched sensor or device changes, Smart Comfort reads the rooms, decides the device targets and sends their commands, updates the episodes, then decides whether a notification is due:

1. A problem is **pending** while its condition holds for less than the delay, **active** after that, and over once the value is back past the threshold by the hysteresis
2. An active problem is **due** when it has never been notified, when it got worse by the escalation step, or after the reminder delay. Snoozed problems are skipped; acknowledged ones are only notified once
3. The first due problem starts the digest window; at its end, one notification lists **every** current problem (new, worse, still going on), since it replaces the previous one. A critical problem is sent right away
4. During quiet hours or while nobody is home, only critical problems are sent; the others are still due at the end
5. When no notified problem is left, the notification is cleared

To debug:

```yaml
logger:
  logs:
    custom_components.smart_comfort: debug
```

## Development

The frontend's large files (the panel, the activity card and the mini card) are written as ES modules in `src/<file>/`, assembled at build by `scripts/build-frontend.mjs` into `custom_components/smart_comfort/frontend/` (not committed); the tests, the screenshots and the release build them first. Modules share one scope once assembled, so top-level names stay unique; a new module must be listed in its `index.js`.

```bash
npm ci && npm run build          # assembles the panel and the cards from src/ (not committed)
pip install -r requirements_test.txt && pytest
```

The engine (`engine.py`), the device decisions (`control.py`) and the texts (`message.py`) are plain Python, tested without Home Assistant.

The screenshots are rendered by `python scripts/screenshots.py` (Playwright and Chromium: the panel with mock data, in the light and the dark theme). On a pull request that changes the panel or the script, the **Screenshots** workflow renders them and commits them to the branch.

### Releasing

1. Bump the version in `custom_components/smart_comfort/manifest.json`
2. Add a `## <version>` section at the top of [CHANGELOG.md](https://github.com/juju35/ha-smart-comfort/blob/main/CHANGELOG.md)
3. Push to `main`: the **Release** workflow creates the tag and the GitHub release with the changelog section as notes

## Translations

The integration and its notifications follow the language of Home Assistant. Currently supported (Brazilian Portuguese: pt-BR uses the European Portuguese texts, in the integration, the notifications, the panel and the cards):

| Language | Code |
|---|---|
| English | `en` |
| Français | `fr` |
| Deutsch | `de` |
| Español | `es` |
| Српски | `sr` |
| Srpski (latinica) | `sr-Latn` |
| Italiano | `it` |
| Nederlands | `nl` |
| Português (Portugal) | `pt` |
| Polski | `pl` |
| Română | `ro` |
| Dansk | `da` |
| Svenska | `sv` |
| Български | `bg` |
| Русский | `ru` |
| Українська | `uk` |
| Magyar | `hu` |
| Slovenčina | `sk` |
| Čeština | `cs` |
| Slovenščina | `sl` |
| Latviešu | `lv` |
| Ελληνικά | `el` |

Contributions for additional languages are welcome!

## License

[MIT](https://github.com/juju35/ha-smart-comfort/blob/main/LICENSE)

## Support

If you find this project useful, you can support its development:

<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="50"></a>
