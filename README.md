# ha-smart-comfort

<!-- ha-marketplace:exclude-start -->
[![Marketplace](https://img.shields.io/badge/Marketplace-Custom-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![HACS Validation](https://github.com/juju35/ha-smart-comfort/actions/workflows/hacs.yml/badge.svg)](https://github.com/juju35/ha-smart-comfort/actions/workflows/hacs.yml)
[![Validate](https://github.com/juju35/ha-smart-comfort/actions/workflows/validate.yml/badge.svg)](https://github.com/juju35/ha-smart-comfort/actions/workflows/validate.yml)
[![Lint](https://github.com/juju35/ha-smart-comfort/actions/workflows/lint.yml/badge.svg)](https://github.com/juju35/ha-smart-comfort/actions/workflows/lint.yml)
[![Release](https://img.shields.io/github/v/release/juju35/ha-smart-comfort)](https://github.com/juju35/ha-smart-comfort/releases/latest)
[![jsDelivr](https://data.jsdelivr.com/v1/package/gh/juju35/vehicle-images/badge)](https://www.jsdelivr.com/package/gh/juju35/vehicle-images)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/juju35/ha-smart-comfort/blob/main/LICENSE)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/julienstep9)
<!-- ha-marketplace:exclude-end -->

<p align="center"><img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/custom_components/smart_comfort/brand/icon.png" alt="Smart Comfort" width="120"></p>

<p align="center">💛 <b>Free and open source.</b> Support my work with a coffee or a <a href="https://github.com/juju35/ha-smart-comfort">star on GitHub ⭐</a><br>
<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="36"></a></p>

<p align="center"><a href="https://juju35.github.io/homeassistant-projects/projects/ha-smart-comfort/manual/"><img src="https://img.shields.io/badge/%F0%9F%93%96%20User%20manual-start%20here-2E7D32?style=for-the-badge" alt="User manual — start here" height="36"></a></p>

<p align="center"><b>New to Smart Comfort?</b> The <a href="https://juju35.github.io/homeassistant-projects/projects/ha-smart-comfort/manual/">user manual</a> walks you through it: <a href="https://juju35.github.io/homeassistant-projects/projects/ha-smart-comfort/manual/getting-started/">getting started</a> · <a href="https://juju35.github.io/homeassistant-projects/projects/ha-smart-comfort/manual/panel/">the panel</a> · <a href="https://juju35.github.io/homeassistant-projects/projects/ha-smart-comfort/manual/alerts/">alerts</a> · <a href="https://juju35.github.io/homeassistant-projects/projects/ha-smart-comfort/manual/devices/">devices</a> · <a href="https://juju35.github.io/homeassistant-projects/projects/ha-smart-comfort/manual/troubleshooting/">troubleshooting</a></p>

Home Assistant integration for **fewer, smarter comfort alerts** — too hot, too cold, CO₂, humidity, windows to open or close — and **automatic control of air conditioners, fans, purifiers, dehumidifiers, heating and covers**, room by room.

A comfort automation with a cooldown notifies again every hour or two while a room stays warm. Smart Comfort sends **one notification when a problem starts**, another only if it gets worse, groups everything into a single notification that replaces the previous one, and clears it from the phones once all is back to normal.

[![Open your Home Assistant instance and open a repository inside the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-smart-comfort&category=integration)

## Features

**Alerts**

- **19 alerts per room**: too hot, too cold, open or close the windows, window open in the cold, you can close the window now, CO₂, volatile organic compounds, formaldehyde, polluted air, humidity, condensation risk, dehumidifier tank full, heating fault, low pellets, noise — plus outdoor noise and outdoor air quality
- **Episodes, not cooldowns**: notified once when a problem starts, then only when it gets worse (or after an optional reminder)
- **No flapping**: a delay before a problem starts, a hysteresis before it ends
- **One grouped notification** that replaces the previous one, held during **quiet hours** or while **nobody is home** (critical alerts still go out), cleared when everything is fine
- **Snooze 4 h** and **Got it** buttons on the phone, iOS / Android interruption levels by severity
- **Comfort score** per room (0–100 %) and a **calendar** of past alerts

**Devices** — each room can drive its:

- **air conditioner**, **fans** and **purifiers** — by temperature, window open, polluted air, quieter at night
- **dehumidifiers** — by humidity, after a shower, airing first when the outdoor air is drier
- **shared devices** — a ducted unit or a purifier serving several rooms runs for the one that needs it most
- **safety** — a longest run then a rest, and commands sent again until the device shows them
- **heating** — schedule, presence, anticipation, EDF Tempo, pellet stove, plain heaters on a smart plug
- **covers** — closed for the sun (before it on a hot day), back where they were afterwards, a winter mode for free heat and insulation, glare zones, limits, retracted in the wind and held during a weather warning
- **device lights and displays** — off at night and during naps

A device changed by hand is left alone for an hour, and a problem a device is already handling isn't notified. Actions **pause** the control of a room or a device, or **boost** it for a while, then hand it back to Smart Comfort.

**And also**

- **Adaptive lighting**: the lights that are on get the brightness (and warmth) of the moment — day, evening, night, quiet morning, naps
- **Room types**: a **living space** (also **bedroom** or **bathroom**), or an **annex** (cellar, garage…) that only watches frost and mould
- **Seasonal targets (ADEME)**, off by default: too cold / too hot follow the season and the room type
- **Outdoor places** with their temperature, humidity, air quality and noise sensors
- **Setup in one click**: **Discover** finds the rooms and their sensors and devices
- **Why, in words**: each device says why it is in its state ("Cooling: the room is too warm", "Changed by hand: left alone until 16:00")
- **Simulation mode**: try a configuration safely — everything is decided, nothing is sent, the Activity tab shows what would have been done
- **Learned suggestions**: an alert you always ignore, a device you keep changing by hand — the Overview suggests the setting that fits, applied in one click (the mini card shows it too)
- **Airing advice** per room: open, keep open, close or keep closed, from CO₂, humidity and the indoor and outdoor temperatures, with how fast an open window airs the room
- **Room climate**: your home cut open, each room with its heating, airing, condensation margin, insulation (learnt on cold nights) and solar gain, and the water heater
- **Repairs**: an entity of the configuration that no longer exists (removed in one click), a sensor that has gone quiet (its frozen value left out), a device that doesn't respond
- **A sidebar panel**, **three dashboard cards**, and YAML that stays in sync with the panel
- 22 languages

## Prerequisites

- Home Assistant 2024.12 or newer
- A notify action: the [Companion app](https://companion.home-assistant.io/) (`notify.mobile_app_…`) or a notify group. Buttons, replacement and clearing of notifications need the Companion app
- Sensors per room (temperature at least), door / window `binary_sensor`s, and an outdoor temperature sensor or a weather entity for the window alerts

<!-- ha-marketplace:exclude-start -->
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
<!-- ha-marketplace:exclude-end -->

## Configuration

### Quick start

1. [![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=smart_comfort) — or **Settings → Devices & services → Add integration → Smart Comfort**
2. Open **Smart Comfort** in the sidebar and click **Discover**: a room is created for each area with something to follow, with its sensors, windows, devices and lights
3. Check the rooms, pick where notifications go (**Settings → Notifications**), and click **Save**

Every default is meant to work as is; change only what you need. The [user manual](https://juju35.github.io/homeassistant-projects/projects/ha-smart-comfort/manual/getting-started/) walks through these steps with screenshots.

### Configuration panel

The **Smart Comfort** page in the sidebar (administrators only) holds the whole configuration. Its top bar shows the comfort score, the outdoor temperature and the state of the home, with a picture of its own on each tab; its sidebar item shows the number of active alerts.

| Tab | What it's for |
|---|---|
| **Overview** | The comfort score with the counts by severity; the alerts to handle first, by the points they'd win back, with **Snooze** / **Got it** and a boost button; the rooms by type with their score; the notifications / device control / lighting switches (device control also per family) |
| **Climate** | The home cut open, its rooms tinted by the measure picked (heating, airing, condensation, insulation, sun); a room's details with its temperature over 24 hours and what to do; every room in a table; the water heater, read only |
| **Activity** | Today's figures, then what Smart Comfort did and why, live and by day, with filters |
| **Rooms** | **Discover**, then each room: its alerts and readings, sensors, windows and doors, devices (what each does now and why), lighting, alerts, details (name, type, area). Only what a room has is shown; **+** adds the rest, **Advanced** holds the less common settings |
| **Outdoors** | Outdoor places and other outdoor sensors (weather entity, city air quality index) |
| **Alerts** | Threshold and severity of each alert, the **Seasonal targets (ADEME)** and the **Annex defaults** |
| **Schedule** | Quiet hours, quiet night, quiet morning, expensive hours and window boost on one 24-hour line; the week from the forecast |
| **YAML** | The whole configuration as one YAML document (the whole `smart_comfort.yaml`, or every option kept by Home Assistant): check it, see what it changes path by path, apply it; a plan of its keys, Copy, Export, Import |
| **Settings** | One setting per row: the configuration source, notifications, briefing and tariff, device defaults, adaptive lighting, dashboards |

Nothing is applied before **Save** (or dropped with **Discard**). Each tab has its own address, e.g. `/smart-comfort/rooms`. **Header on phones** (`phone_header`: `normal` or `tall`) gives phones a 118 px header, with the living room under the title. **Hide the top bar** (`hide_header`) hides the panel's banner, the tabs staying.

<details>
<summary>What Discover finds</summary>

Discover adds a room for every Home Assistant area with a comfort sensor, an air conditioner, a heater, a fan, a purifier, a dehumidifier or a dimmable light (not a hallway with only its door), and fills it in:

- temperature, CO₂, volatile organic compounds, formaldehyde, humidity, noise, PM2.5, PM10 and air quality sensors — a weather station preferred over a device's own sensor, never the temperature of a machine (NAS, box, server, UPS, printer, fridge…)
- windows and doors — but not the door, light or fan of an appliance (fridge, oven, dishwasher, range hood…)
- air conditioner, heaters (thermostats, pilot wire presets, pellet stoves), dehumidifiers with their tank sensor, fans and purifiers with their presets, modes and night settings, covers (shutters, blinds, curtains, awnings — not garage doors or gates)
- dimmable lights (night lights flagged, not device indicators nor camera floodlights), the quiet morning of the bedrooms, the indicator lights and displays of the devices
- the room type: **annex** for a cellar, garage, workshop, attic…
- outdoor areas (garden, terrace…) as outdoor places, and outdoor sensors in no area (a city air quality index — the overall one of today, not the level of each pollutant or pollen — and the weather entity)

Names are recognised in English, French, German, Spanish, Italian, Dutch, Portuguese, Polish and Serbian. What is already set is kept: running it again only adds what is new.

</details>

| Overview of the Smart Comfort panel | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-overview.png" alt="Overview of the Smart Comfort panel" width="700"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-overview-dark.png" alt="Overview of the Smart Comfort panel, dark mode" width="700"> |

| The Climate tab | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-climate.png" alt="Climate tab of the Smart Comfort panel" width="700"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-climate-dark.png" alt="Climate tab of the Smart Comfort panel, dark mode" width="700"> |

<details>
<summary>More screenshots</summary>

| Settings: the rooms and their illustrations | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-settings-rooms.png" alt="Settings: the rooms and their illustrations" width="700"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-settings-rooms-dark.png" alt="Settings: the rooms and their illustrations, dark mode" width="700"> |

| Settings: picking the illustration of a room | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-settings-room-picker.png" alt="Settings: picking the illustration of a room" width="700"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-settings-room-picker-dark.png" alt="Settings: picking the illustration of a room, dark mode" width="700"> |

| The Climate tab on a phone | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/phone-climate.png" alt="Climate tab on a phone" width="320"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/phone-climate-dark.png" alt="Climate tab on a phone, dark mode" width="320"> |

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

| The YAML tab: the configuration as YAML, read only from `configuration.yaml` | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-yaml.png" alt="The YAML tab" width="698"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-yaml-dark.png" alt="The YAML tab, dark mode" width="698"> |

| Settings: the configuration kept in `smart_comfort.yaml` | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-settings-file.png" alt="The configuration source card: smart_comfort.yaml, included files, editing and monitoring switches" width="698"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-settings-file-dark.png" alt="The configuration source card, dark mode" width="698"> |

On a phone, with the normal header, then the tall one (**Header on phones** in Settings):

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/phone.png" alt="On a phone" width="260"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/phone-dark.png" alt="On a phone, dark" width="260"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/phone-tall.png" alt="On a phone, tall header" width="260"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/phone-tall-dark.png" alt="On a phone, tall header, dark" width="260"> |

| The YAML tab with `smart_comfort.yaml`, checked: the plan and what applying changes | Dark mode |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-yaml-file.png" alt="The YAML tab showing the content of smart_comfort.yaml" width="698"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-yaml-file-dark.png" alt="The YAML tab with smart_comfort.yaml, dark mode" width="698"> |

</details>

### YAML

Put the configuration in **`smart_comfort.yaml`**, in the configuration folder (or create it with **Settings → Create smart_comfort.yaml** in the panel). Nothing goes in `configuration.yaml`.

The file and the panel stay **in sync both ways**:

- a change saved in the panel rewrites **only what changed** in the file — comments and layout kept, previous version in `smart_comfort.yaml.bak`
- a change made to the file is applied within seconds, without a restart
- if both changed, the panel shows both and lets you choose
- `!include`, `!include_dir_merge_list`, `!include_dir_list` and `!secret` work; `file_write: false` / `file_watch: false` turn off one direction

<details>
<summary>A <code>smart_comfort:</code> section in <code>configuration.yaml</code> instead</summary>

A `smart_comfort:` section (directly, with `!include` or in a [package](https://www.home-assistant.io/docs/configuration/packages/)) creates the integration at startup; the panel can still edit it afterwards. When the YAML changes (restart, **Reload the YAML** in the panel, `smart_comfort.reload`, or Developer tools → YAML), only what changed in it is applied and the UI changes to other settings stay. When both changed the same setting, the YAML wins and a repair lists it. This section is ignored while `smart_comfort.yaml` exists.

</details>

### Example

Only `rooms` is really needed; everything else has a default.

```yaml
notify:
  - notify.family              # a notify group, or notify.mobile_app_…
outdoor_temperature: [weather.home]
presence: zone.home
quiet_start: "22:30"           # only critical alerts until quiet_end
quiet_end: "08:00"

alerts:                        # defaults of the living spaces
  too_hot: { threshold: 27 }
  co2_high: { threshold: 1300 }

rooms:
  - name: Living room
    temperature: sensor.living_room_temperature
    co2: sensor.living_room_co2
    tvoc: sensor.living_room_voc
    hcho: sensor.living_room_hcho
    openings: [binary_sensor.living_room_window]
    climate: climate.living_room_ac
    fans: [fan.living_room_fan]
    purifiers: [fan.living_room_purifier]
    lights: [light.living_room]

  - name: Bedroom
    temperature: sensor.bedroom_temperature
    openings: [binary_sensor.bedroom_window]
    alerts:
      too_hot: { threshold: 25 }   # this room only

  - name: Cellar
    type: annex                    # frost and mould only
    temperature: sensor.cellar_temperature
    humidity: sensor.cellar_humidity
```

This is the content of `smart_comfort.yaml`; in `configuration.yaml`, indent it under `smart_comfort:`. Every option can be set in the panel too: the reference below is for YAML users and for the details.

### Settings reference

Settings apply at three levels — **global** (top level, or under `alerts:` / `control:` / `lighting:`), **per room** (`rooms[].alerts:`, `rooms[].control:`, `rooms[].lighting:`) and **per device** (on the device item, without the family prefix). The most specific wins.

Thresholds and setpoints are in °C (sensors in °F or K are converted). When Home Assistant is set to °F, the panel, the cards, the notifications and the briefing show and take °F; the YAML, the list of day types and the integration's own options form stay in °C. An unavailable sensor changes nothing; an opening unavailable for 10 minutes is left out of its room.

<details>
<summary>General options</summary>

| Option | Default | Description |
|---|---|---|
| `notify` | none | Notify actions the alerts go to |
| `outdoor_temperature` | none | Outdoor sensors or `weather` entities, added to those of the outdoor places |
| `outdoor_aggregate` | `min` | `min`, `max` or `mean` of the outdoor temperatures |
| `outdoor_humidity` | none | Outdoor humidity sensors (mean), to know whether airing dries a room |
| `outdoor_noise` | none | Outdoor sound level sensors (dB, mean) |
| `outdoor_air_quality` | none | Outdoor air quality index sensors (the worst counts) |
| `digest_window` | 5 min | Wait for other alerts before sending one grouped notification (not for critical ones) |
| `reminder` | 0 | Notify a problem still going on again after this many minutes. 0: never |
| `critical_reminders` | `[15, 30, 60]` | A critical alert not acknowledged is reminded after these minutes, then after each reminder (the last one repeats). `[]`: only `reminder` |
| `flood_guard_count` / `flood_guard_minutes` | 5 / 30 min | Past this many alerts in this many minutes for one room, its new alerts stay quiet; one summary once it settles (at the latest after 2 h). 0: off |
| `household_min_rooms` | 3 | Living spaces too hot (or too cold) at once from which one household alert replaces theirs. 0: off |
| `snooze_duration` | 240 min | Duration of the **Snooze** button |
| `startup_grace` | 10 min | Nothing is sent this long after Home Assistant starts |
| `stale_after` | 240 min | A sensor that has reported nothing for this long has gone quiet: its last value is left out (as if unavailable) and a repair lists it (HomeKit indoor PM2.5, PM10 and air quality sensors follow Home Assistant availability instead). 0: never |
| `quiet_start` / `quiet_end` | none | Quiet hours (may cross midnight): only critical alerts |
| `presence` | none | Zones, persons, groups, trackers, booleans (nobody home when none says so) or calendars (away during their events). Away: only critical alerts, heating at its away setpoint |
| `briefing_time` | none | Time of the morning briefing (none: off) |
| `briefing_detail` | `normal` | `summary` (the day), `normal` (with the gestures) or `detailed` (each room's temperature too) |
| `forecast` | the first `weather` of `outdoor_temperature` | Weather entity whose daily (and hourly) forecast the briefing reads |
| `day_cutoffs` | `[7, 15, 24, 30]` | Forecast highs under which a day is cold, cool, mild, hot; very hot above |
| `tariff` | none | Current electricity tariff: a sensor or select (its state), or a binary sensor (on: expensive) |
| `tariff_tomorrow` | none | Tomorrow's tariff (a Tempo colour sensor…): shown on the Schedule's week, and used for the expensive hours after the day changes |
| `tariff_expensive` | `[hp, heures_pleines, peak, on_peak, rouge, red, rouge_hp, hp_rouge]` | The tariff's states that are expensive |
| `tariff_reduce` / `tariff_cool_offset` | 1.5 / 1 °C | Expensive hours: heaters' comfort and eco lower, air conditioners start later |
| `precool_margin` | 1 °C | A hot day: air conditioners start cooling this much sooner (not during expensive hours) |
| `vacation` | none | A boolean, calendar, schedule or binary sensor on means vacation (household mode on `auto`): as away |
| `guests` | none | A boolean, calendar, schedule or binary sensor on means guests (household mode on `auto`), even while everyone is away or on vacation: no heating or air conditioner goes away, notifications and the morning briefing go out as at home, and `guest_margin` applies ([#195](https://github.com/juju35/ha-smart-comfort/issues/195)) |
| `guest_margin` | 1 °C | Household mode `guests`: too hot and too cold come this much sooner in the living spaces |
| `water_heater` | none | A `water_heater` entity, or the temperature sensor of the tank: shown in the Climate tab, never driven |
| `house` | `juju35` | How the Climate tab draws the home: `juju35`, `country`, `chalet`, `coastal`, `modern`, `apartment` or `cabin` (a mobile home) |
| `clear_when_resolved` | `true` | Remove the notification once every problem is over |
| `critical_volume` | 0.5 | Volume of the iOS critical sound, 0 to 1 |
| `url` | none | Opened when the notification is tapped |
| `tag` | `smart_comfort` | Notification tag: each notification replaces the previous one |
| `hide_header` | `off` | Hide the dashboards' and the panel's top bar: `off`, `everyone` or `non_admins` (`?show_header` in an address shows it anyway) |

</details>

<details>
<summary>Room climate</summary>

The **Climate** tab works out, for each room:

- **heating** — the setpoint, or the time left to reach it
- **airing** — open or close the windows now, and why
- **condensation** — the margin of the coldest wall above the dew point (`surface_temperature`, or an estimate); to watch below the `condensation_risk` threshold (2 °C)
- **insulation** — learnt from how fast the room cools with its heating off, its openings closed, the sun down and at least 5 °C of difference with outdoors: good up to 2 % of that difference lost an hour, average up to 4 %, poor above. A room without `openings` counts as closed
- **sun** — the degrees it brought today, measured with the heating off while it is on the room's facade and the `forecast` weather entity, if any, doesn't report clouds or rain

The facade is `rooms[].facing` (`north`, `northeast`, `east`, `southeast`, `south`, `southwest`, `west`, `northwest`), else those of the room's covers. The rooms are placed on Home Assistant's floors, each drawn as what its name tells (in the panel's languages), else its area's icon, else its type; a living room when nothing does. `rooms[].illustration` picks another picture: `living`, `lounge`, `open_plan` (kitchen, table and sofa in one), `kitchen`, `dining`, `office`, `games`, `cinema`, `gym`, `bedroom`, `baby`, `kids`, `teen`, `guest`, `bathroom`, `toilet`, `laundry`, `hall`, `corridor`, `garage`, `workshop`, `cellar`, `attic`, `facade`, `garden`, `pool`, `terrace`, `balcony` or `veranda` (Settings → Rooms and illustrations). On a floor, the rooms are drawn from the left in the order of `rooms`. In a garage, `rooms[].model` and `rooms[].paint` draw your own car: an id of the [catalogue](https://juju35.github.io/vehicle-images/) (456 cars, loaded from [jsDelivr](https://www.jsdelivr.com) only when one is chosen) and a hex colour. `rooms[].basement` puts a room in the basement (`true`), inside (`false`) or outside, under the house (`outside`); without it, a room of a floor under the ground is in the basement, and a cellar on no floor; one drawn as a garden, a pool, a terrace or a house front is outside. A place such a room can't have is ignored: a living room stays in the house, a garden outside, a garage goes anywhere. `rooms[].hidden: true` leaves a room out of the house: it is still in the list, watched and heated. A reversible air conditioner in heat mode counts as a heater. An attic is drawn under the roof in the juju35 house, the country house and the chalet, and as a room over every floor in the others, whatever its floor.

```yaml
water_heater: water_heater.tank
house: chalet
rooms:
  - name: Living room
    temperature: sensor.living_room_temperature
    facing: south
  - name: Suite
    illustration: guest
  - name: Garage
    model: renault-espace   # your own car, from the catalogue
    paint: "#335688"        # optional: the drawing's own paint by default
```

Keep the quotes around `paint`: without them, YAML reads `#335688` as a comment and `003000` as a number, and the configuration is refused.

</details>

<details>
<summary>Alerts</summary>

Set under `alerts:` for the living spaces, `annex_alerts:` for the annexes, `rooms[].alerts:` for one room. Each alert takes:

- `enabled`, `threshold`, `severity` (`info`, `warning`, `critical`)
- `delay` — minutes the condition must hold before the alert starts
- `hysteresis` — how far back past the threshold the value must go for it to end
- `escalation` — notify again when the value gets this much worse (0: never)

| Alert | Condition | Default (living space) |
|---|---|---|
| `too_hot` | temperature > `threshold` | 27 °C, warning |
| `too_cold` | temperature < `threshold` (a room heated to a lower setpoint — eco, away, frost: below that setpoint − 1 °C) | 17 °C, warning |
| `ventilate` | windows closed, temperature ≥ `min_indoor` and ≥ outdoor + `threshold` | 24 °C, +2 °C, info |
| `close_windows` | a window open, outdoor ≥ `min_outdoor` and ≥ indoor + `threshold` | 25 °C, +0.5 °C, warning |
| `window_open_cold` | a window open for the delay, outdoor ≤ `max_outdoor`, and the room isn't airing out a heat, CO₂, pollution or humidity problem (nor told it can close it) | 12 °C, 20 min, **disabled** |
| `can_close` | a window opened while CO₂ was above `threshold`, CO₂ back to it, outdoor ≤ `max_outdoor`: you can close it. Ends when you close it; the message gives the air changes an hour | 800 ppm, 15 °C, info |
| `co2_high` | CO₂ > `threshold` | 1200 ppm, info |
| `tvoc_high` | TVOC > `threshold` | 1000 µg/m³, warning |
| `hcho_high` | formaldehyde > `threshold` | 100 µg/m³, warning |
| `polluted_air` | PM2.5 > `threshold`, PM10 > `pm10_threshold` or air quality level > `aqi_threshold` | 25 µg/m³, 50 µg/m³, 3, warning |
| `humidity_high` | humidity > `threshold` | 70 %, info |
| `condensation_risk` | the coldest wall less than `threshold` above the dew point | 2 °C, 30 min, info |
| `air_to_dry` | the room is damp, its windows closed, and the outdoor air holds at least `threshold` less water (outdoor ≥ `min_outdoor`) | 2 g/m³, 5 °C, info |
| `tank_full` | a dehumidifier's `tank` sensor is on | warning |
| `heating_fault` | a heater heats, windows closed, the room 1 °C below setpoint and not warming for `heating.fault_after` | warning |
| `pellets_low` | a stove's `pellets` level < `threshold` | 20 %, warning |
| `noise_high` | room noise > `threshold` | 60 dB, info |
| `noisy_outside` | a window open, outdoor noise > `threshold` | 65 dB, info |
| `bad_air_outside` | a window open, outdoor air quality level > `threshold` | 3 (degraded), info |

**Annex rooms** (`type: annex`) keep only `too_cold` at 5 °C (frost), `humidity_high` at 80 % (mould) and `polluted_air`; the others are off. They stay out of the home's comfort score. **Bedrooms** and **bathrooms** (`type: bedroom`, `type: bathroom`) are living spaces: the same defaults, their own seasonal targets.

**Seasonal targets** (`seasonal:`, off by default), after the ADEME's guidance: `too_cold` below the heating target from `heating_from` to `heating_to` (month-day, `10-15` to `04-15`), below the mid-season one the rest of the year; `too_hot` above the summer one. A threshold set on a room (`rooms[].alerts`) still wins; an empty target keeps the alert's own threshold.

| `targets` | `heating` | `mid_season` | `summer` |
|---|---|---|---|
| `living_space` | 19 | 18 | 26 |
| `bedroom` | 16 | 16 | 26 |
| `bathroom` | 22 | 20 | 27 |
| `annex` | 5 | — | — |

```yaml
seasonal:
  enabled: true
  targets:
    bedroom: { heating: 17 }
```

**Good to know**

- `ventilate` and `air_to_dry` also take `max_outdoor_noise` (65 dB) and `max_outdoor_air` (3): no suggestion to open while it is noisy or polluted outside
- `polluted_air`: the room's `pm25`, `pm10` and `air_quality` sensors are lists, the worst counts (an air purifier's own sensor works). It ends at 15 µg/m³ PM2.5, 30 µg/m³ PM10, level 2. While it's on, the room's purifiers are boosted
- `tvoc_high` and `hcho_high`: one sensor each, in ppb, ppm, mg/m³ or µg/m³ — read as µg/m³ before comparing (ppb of TVOC × 3.76, of formaldehyde × 1.23, toluene equivalent at 25 °C). A sensor reporting another unit is compared as is. Discover finds the TVOC sensors by their device class and the formaldehyde ones by name
- `condensation_risk` uses a `surface_temperature` sensor of the room, or estimates the coldest wall from the indoor and outdoor temperatures (EN ISO 13788)
- Air quality is read as a level from 1 (good) to 6 (extremely poor): European indexes (Atmo, EAQI) as is, US AQI by its bands, text states (`good`, `poor`, `bon`, `mauvais`…) by name. A HomeKit index (1 excellent … 5 poor) is taken as is: 4 and 5 are polluted

</details>

<details>
<summary>Outdoor places</summary>

Under `outdoors:`, one entry per place: `name`, and lists of `temperature` (sensors or `weather` entities), `humidity`, `air_quality` and `noise`. They add up with the top-level `outdoor_*` options.

```yaml
outdoors:
  - name: Terrace
    temperature: [sensor.terrace_north_temperature, sensor.terrace_south_temperature]
    noise: [sensor.street_sound_level]
  - name: Garden
    air_quality: [sensor.garden_aqi]
```

</details>

### Device control

A room's `temperature` and `humidity` take one sensor or a list: several are averaged, those unavailable or gone quiet left out ([#193](https://github.com/juju35/ha-smart-comfort/issues/193)).

A room's devices: `climate` (an air conditioner, or a list: each follows its own settings and program, from the room's average), `fans`, `purifiers`, `dehumidifiers` (`humidifier` or `switch` entities), `heating` (`climate` entities, or `switch` entities for a plain heater on a smart plug) and `covers`. Each family can be turned off with its own switch.

General rules:

- a command is sent only when the target changes and the device isn't already in that state
- a device changed **by hand** is left alone for `manual_override` (60 min)
- a problem a device is handling on Smart Comfort's command isn't notified (`suppress_when_handled`): "too hot" while it cools, "polluted air" while a purifier is boosted, "humidity" while a dehumidifier dries, "too cold" while a heater heats
- in the **quiet night** (22:00–07:00), devices with night settings run quieter and get no window boost
- presets and modes depend on each device: set them on the device item (Discover picks them)

<details>
<summary>Global control options (under <code>control:</code> only)</summary>

| Option | Default | Description |
|---|---|---|
| `enabled` | `true` | Control the devices (also the **Device control** switch) |
| `start` / `end` | 09:00 / 21:00 | Window boost hours of fans and purifiers. Both empty: all day |
| `manual_override` | 60 min | How long a device changed by hand is left alone. 0: never paused |
| `suppress_when_handled` | `true` | No alert for a problem a device is handling. Covers alone only below the too hot threshold plus its escalation step |
| `night_start` / `night_end` | 22:00 / 07:00 | Quiet night hours |
| `display_off` / `display_on` | the quiet night | Hours the indicator lights and displays are off |
| `shower_rise` / `shower_boost` | 10 % / 30 min | A humidity rise of this many points in 10 minutes is a shower: dehumidifiers and extractor fans boosted this long. Empty: off |
| `simulation_minutes` | 240 min | The simulation switch turns itself off after this long. 0: until you turn it off |
| `confirm_tries` | 3 | A command the device doesn't show after 3 minutes is sent again, this many times at most; then the **Devices not responding** repair lists it. 0: never |
| `central_heating.entity_id` | none | Central heating switch (`switch` or `input_boolean`: a valve, a boiler relay, a circulator): on while a heater of a room really heats, off once none does. See [Central heating](#central-heating) |
| `central_heating.off_delay` | 5 min | How long without demand before the central heating switch is turned off |
| `central_heating.hysteresis` | 0.5 °C | A heater without `hvac_action` calls for heat once its room is this far below its setpoint, until it reaches it |

On any device item:

| Option | Description |
|---|---|
| `display` | Its indicator light or display (`light`, `switch`, `number` or `select`): off in the display hours and during naps |
| `reset_at` | A time it goes back to normal, even after a change by hand (e.g. the purifier back to auto at 20:40) |
| `serves` | Air conditioner, fan, purifier or dehumidifier: other rooms it also serves (their ids or names, e.g. a ducted unit or a purifier in a hall). It runs for the one that needs it most (the warmest, the most humid, the polluted one); its own room's windows still stop it. List it in one room only |
| `max_runtime` / `rest_time` | Air conditioner, fan or dehumidifier: after running `max_runtime` minutes in a row on Smart Comfort's command, it is turned off for `rest_time` minutes (default 15), then what the room needs applies again. 0 (default): no limit. Also settable per family |

</details>

<details>
<summary>Air conditioner (<code>climate.*</code>)</summary>

Cools above a temperature once the windows have been closed a while, off below another one or when a window stays open. Another mode (heat, dry…) is left alone, but turned off when a window stays open. No cooling while the room is heated (same rule as the fans, with its own `off_below`).

| Option | Default | Description |
|---|---|---|
| `cool_above` / `off_below` | 23 / 21 °C | Cool above, turn off below |
| `setpoint` / `fan_mode` | 22 °C / none | When cooling |
| `night_fan_mode` | none | Fan mode at night (e.g. `silent`) |
| `closed_for` / `off_on_open` | 2 / 1 min | Windows closed this long before cooling; off when one stays open this long |
| `min_outdoor` | 18 °C | No cooling while it is cooler than this outside. Empty: no limit |
| `wait_covers` | 15 min | Wait this long for the covers closed for the sun before cooling. 0: don't wait |

**Solar surplus and forecast** ([#234](https://github.com/juju35/ha-smart-comfort/issues/234)): cool on what the solar panels leave over, on the days worth it. Nothing changes without them. In the panel: the **Solar surplus and forecast** block. They hold back cooling only, not heating; a change by hand or a boost is left alone.

| Option | Default | Description |
|---|---|---|
| `surplus` | none | What is left of the solar production once the home is served: a power sensor (W or kW, positive while there is some left), or an on/off entity (an inverter's signal). No cooling without it, at night included; unavailable counts as none |
| `min_surplus` | 1500 W | Cooling starts from this surplus. It then goes on while anything is left (above 0): what the air conditioner draws comes off the surplus |
| `surplus_for` | 10 min | The surplus lasts this long before cooling starts, and has been gone this long before it stops |
| `min_forecast` | none | Cooling starts only on days whose forecast high reaches this (°C). Empty, or a forecast unknown: every day |

**Program** ([#190](https://github.com/juju35/ha-smart-comfort/issues/190)): by time slots and by presence, cooling or heating (a reversible unit). Without one, it cools as above all the time. In the panel: the **Program** block of the device (and of **Settings → Device control → Air conditioners** for every one).

| Option | Default | Description |
|---|---|---|
| `mode` | `cool` | `cool`, `heat` (a reversible unit) or `both`: heat in the heating season, cool the rest of the year |
| `schedule` | none | A `schedule` helper (or any on/off entity): on = comfort. Empty: comfort all the time. A slot's data (`temperature`, `mode`: `cool` or `heat`) is used while it is on |
| `schedule_off` | `eco` | Outside the schedule's slots: `eco` or `off` |
| `eco_setpoint` | 27 °C | Cooling setpoint at eco; `cool_above` and `off_below` move with it (23 / 21 → 28 / 26 °C) |
| `heat_comfort` / `heat_eco` | 21 / 18 °C | Heating setpoints at comfort and eco (lowered in the expensive hours, like the heaters) |
| `away` | none | While nobody is home: `eco` or `off`. Empty: as usual |
| `presence` / `vacant_after` | none / 30 min | A presence sensor of the room: eco once it has seen nobody this long |
| `max_outdoor` | 16 °C | No heating while it is at least this warm outdoors. Empty: never |

In a room with heaters, a reversible air conditioner only heats as a backup: from 1 °C below its setpoint until it reaches it. `both` follows the heating season's dates (`seasonal.heating_from` / `heating_to`, used even with the seasonal targets off). A unit that `serves` several rooms heats for the coldest. Its warm-up rate is learnt and a heating that doesn't warm the room is reported, as for the heaters. Heating for the next comfort slot starts early, from the room's learnt warm-up rate (2 hours at most). Quote `off` in YAML (`schedule_off: "off"`), or leave it bare: both are read as off.

</details>

<details>
<summary>Fans (<code>fans.*</code>)</summary>

On above a temperature, off below another one, full speed while a window is open during the day. Not turned on while the room is heated: one of its heaters in heat mode is heating, or aims at least at the fan's `off_below` (a thermostat idle between two cycles). A heater kept in heat mode at a low setpoint (summer) doesn't count, nor a heat pump in `auto`/`heat_cool`. A fan blowing on Smart Comfort's command is turned off then.

| Option | Default | Description |
|---|---|---|
| `on_above` / `off_below` | 23 / 22 °C | On above, off below. Both empty: driven by the windows only |
| `percentage` / `preset` | 50 % / none | When on |
| `open_percentage` / `open_preset` | 100 % / none | While a window is open in the boost hours |
| `night_percentage` / `night_preset` | none | At night (unset: the day ones) |
| `shower_percentage` / `shower_preset` | none | After a shower (a bathroom extractor) |
| `off_preset` | none | Preset set before turning off |
| `wait_covers` | 15 min | Wait this long for the covers closed for the sun |

</details>

<details>
<summary>Air purifiers (<code>purifiers.*</code>)</summary>

Boosted while a window is open during the day and while the room's air is polluted, back to their previous state afterwards.

| Option | Default | Description |
|---|---|---|
| `open_percentage` / `open_preset` | 100 % / none | Boost: window open in the boost hours, or polluted air |
| `closed_preset` | none | When the windows are closed. Unset: back to the state before the boost |
| `mode_select` / `open_mode` / `closed_mode` | none | A `select` entity and its options for the two states (e.g. `manual` / `automatic`) |
| `night_percentage` / `night_preset` / `night_mode` | none | At night (e.g. `Sleep`). An off purifier stays off |
| `keep_on` | `false` | Turn it back on when it has been off for 10 seconds (power cut) |

</details>

<details>
<summary>Dehumidifiers (<code>dehumidifiers.*</code>)</summary>

Dry above a humidity or during a condensation risk, off when a window stays open, left alone while the tank is full, boosted after a shower. When the outdoor air is drier, airing is suggested first.

| Option | Default | Description |
|---|---|---|
| `on_above` / `off_below` | 65 / 55 % | Dry above, stop below |
| `mode` / `target_humidity` | none | When drying (`humidifier` entities) |
| `boost_mode` | none | After a shower (unset: `mode`) |
| `night_mode` / `night_off` | none / `false` | At night: a quiet mode, or off |
| `tank` | none | Tank full `binary_sensor` (`tank_full` alert) |
| `off_on_open` | 5 min | Off when a window stays open this long |
| `prefer_airing` / `airing_wait` | `true` / 30 min | While airing is suggested, wait this long before drying |

</details>

<details>
<summary>Heating (<code>heating.*</code>)</summary>

Comfort or eco from a schedule, away while nobody is home, frost protection in an annex or while a window stays open, off when it's warm outside and never while the air conditioner cools.

A room can have its own `persons` (persons, groups, trackers, booleans): it goes away as soon as none of them is home, the other rooms as usual ([#194](https://github.com/juju35/ha-smart-comfort/issues/194)). So does its air conditioner when its program has an `away` level. Guests at home (`guests`), or a household mode chosen by hand, keep it as usual.

```yaml
presence: zone.home
guests: input_boolean.guests
rooms:
  - name: Paul's room
    persons: [person.paul]
    temperature: sensor.paul_temperature
    heating: [climate.paul_radiator]
```

A plain heater on a smart plug (a `switch` entity, no thermostat) follows the same modes as an on/off thermostat: switched off once the room reaches the mode's setpoint, back on once it is `hysteresis` below it. It is off while the room temperature is unknown, and turned off (never left on) when the heating family is turned off. Presets, `stove` and `pellets` don't apply to it. Discover doesn't add plugs: add them yourself.

| Option | Default | Description |
|---|---|---|
| `comfort` / `eco` / `frost` / `away` | 20 / 17 / 7 / 16 °C | Setpoints of the modes |
| `away_after` | 0 min | The away setpoint this long after the last departure ([#233](https://github.com/juju35/ha-smart-comfort/issues/233)): a short errand changes nothing. Vacation or a household mode set by hand doesn't wait. 0: at once |
| `comfort_preset` / `eco_preset` / `frost_preset` / `away_preset` | none | Pilot wire radiators: presets instead of setpoints (Discover picks them) |
| `schedule` | none | `schedule` helper or any on/off entity: on = comfort. Unset: comfort (frost in an annex) |
| `schedule_off` | `eco` | Mode outside the schedule: `eco` or `frost` (e.g. a guest room) |
| `preheat` / `preheat_max` | `true` / 120 min | Start comfort early, from the room's learnt warm-up rate |
| `off_on_open` | 5 min | Frost protection when a window stays open this long; heating resumes as soon as it is closed |
| `max_outdoor` | 16 °C | Off while it is this warm outside. Empty: never |
| `tempo` / `tempo_tomorrow` | none | EDF Tempo colour sensors of today and tomorrow |
| `tempo_red` / `tempo_white` / `tempo_preheat` | 2 / 0 / 1 °C | Setpoints lowered on red / white days, raised in off-peak hours before a red day |
| `offpeak` / `offpeak_start` / `offpeak_end` | none / 22:00 / 06:00 | Off-peak hours: an on/off entity, else these times |
| `stove` / `pellets` | `false` / none | A pellet stove and its pellet level sensor |
| `backup` / `backup_margin` | `false` / 1 °C | A backup heater, at eco while a stove heats, unless the room is this far below comfort |
| `fault_after` | 180 min | Heating that doesn't warm the room this long: `heating_fault` ([#231](https://github.com/juju35/ha-smart-comfort/issues/231)). Raise it for a slow room (balanced radiators, underfloor heating) |
| `hysteresis` | 0.5 °C | Heater on a smart plug: back on this far below the setpoint |
| `power` | none | Heater on a smart plug, per device only: its power sensor (W or kW). Below 5 W, the plug is on but the heater doesn't heat (switched off on itself, unplugged): "too cold" is notified all the same |

<a id="central-heating"></a>**Central heating.** Radiators fed by one hot-water valve, a boiler or a circulator: set its switch as `control.central_heating.entity_id`. It is turned on while at least one heater really heats (`hvac_action: heating` or `preheating`; a heater that doesn't report it, while its room is `hysteresis` below its setpoint; a heater on a smart plug, while switched on and drawing power), and off once none has for `off_delay` minutes. A heater kept in heat mode at its eco or frost setpoint without heating doesn't count. Changed by hand, it is left alone for `manual_override`, like any device. A switch that is also a device of a room (a heater on a smart plug) stays the room's: it is not driven as the central heating (a warning in the log). Each switch is logged in the activity, and `binary_sensor.smart_comfort_heat_demand` tells the demand (with the rooms calling for heat), with or without a switch to drive.

```yaml
control:
  central_heating:
    entity_id: switch.central_valve   # NodOn relay, boiler relay, circulator…
    off_delay: 5
```

</details>

<details>
<summary>Covers (<code>covers.*</code>)</summary>

Solar protection: closed (or set to a position) while the sun is on their facade and it is warm, then back to where they were. Never moved during the quiet night (but to close with `close_at_night`), a nap, or while someone is in the room; awnings retracted in the wind. Set each cover's `facing`.

| Option | Default | Description |
|---|---|---|
| `facing` / `azimuth` | none | The facade (`north` … `northwest`), or a sun azimuth range `[from, to]`. Neither: wherever the sun is |
| `close_above` / `open_below` | 24 / 23 °C | Close when it is this warm outside, reopen below |
| `room_above` | none | Also close when the room is this warm |
| `position` | none | Protection position (%, 0 closed). Empty: closed (awning: deployed) |
| `open_position` | 50 % | No lower than this with a window open behind it |
| `openings` | the room's | The windows behind the cover |
| `delay` | 10 min | A condition must hold this long before moving |
| `min_elevation` | 10° | Sun elevation from which it shades |
| `illuminance` / `min_illuminance` | none / 20000 lx | Close only while it is this bright (real sun, not clouds) |
| `wind` / `max_wind` | none / 40 | An awning is retracted from this wind speed |
| `presence` | none | An occupancy sensor: no move while it is on |
| `not_before` / `not_after` | none | Times (`"08:00"`) it may move between ([#235](https://github.com/juju35/ha-smart-comfort/issues/235)): outside them it stays where it is, but for the wind and a weather lock. With `not_after` alone, it stays until sunrise |
| `close_at_night` | `false` | Closed at sunset, opened in the morning (sunrise, the end of the quiet night and `not_before`, whichever comes last), all year. It closes even once the quiet night has started, but not after `not_after`, nor on an open window: once that is closed, before midnight. Not for awnings |
| `direction` | `both` | Which way Smart Comfort may move it: `both`, `close` (you open it again) or `open` (it never closes; with `close_at_night`, it opens in the morning what you closed in the evening). Not for the wind or a weather lock, nor for awnings |
| `min_position` / `max_position` | none | Smart Comfort keeps it within these positions (%): plants on the sill, an airing gap. Not for the wind or a weather lock |
| `glare` | none | YAML only: glare zones, a list of `azimuth: [from, to]`, `max_elevation` (30°) and `position` (20 %). While the sun is in one (and bright), the cover goes no higher than its position, hot or not |
| `winter` / `frost_below` | `off` / 0 °C | Winter mode (`off`, `auto`, `on`; not for awnings): opened while the sun is on its facade (free heat), closed after sunset and, out of the sun, at or below `frost_below`; opened again in the morning; never closed on an open window. `auto`: the heating season of the seasonal targets, else a day whose forecast high (or the outdoor temperature) is below 12 °C |
| `preventive` | 0 min | On a hot or very hot day (the forecast), closed this long before the sun reaches its facade (by the sun's mean course), then until the sun leaves it, even below `close_above`. 0: off |
| `solar` / `min_solar` | none / 1000 W | A solar production sensor: below `min_solar` it isn't sunny enough to close (with or instead of `illuminance`) |
| `lock` / `lock_position` | none | Weather warning entities: while one is `on` (or at an `orange` / `red` level), the cover goes to `lock_position` and stays there, even after a change by hand. No position: an awning retracted, another cover left where it is |

</details>

<details>
<summary>Examples: purifiers, heating, covers</summary>

```yaml
rooms:
  - name: Bedroom
    purifiers:
      - entity_id: fan.bedroom_purifier
        open_preset: Favorite
        closed_preset: Auto
        night_preset: Sleep
        display: light.bedroom_purifier_indicator_light
        reset_at: "20:40"                # back to Auto, even after a change by hand
    heating:
      - entity_id: climate.bedroom_radiator
        comfort_preset: comfort          # pilot wire
        eco_preset: eco
        frost_preset: frost
    covers:
      - entity_id: cover.bedroom_shutter
        facing: south
        position: 20

  - name: Guest room
    heating:
      - entity_id: climate.guest_radiator
        schedule: input_boolean.guests   # on: comfort
        schedule_off: frost              # otherwise frost protection

  - name: Kids room
    heating:
      - entity_id: switch.kids_room_heater     # a plain heater on a smart plug
        comfort: 21                            # off at 21 °C
        hysteresis: 1                          # back on at 20 °C
        power: sensor.kids_room_heater_power

control:
  heating:
    schedule: schedule.heating
    tempo: sensor.rte_tempo_today
    tempo_tomorrow: sensor.rte_tempo_tomorrow
  covers:
    illuminance: sensor.garden_illuminance
```

</details>

### Adaptive lighting

The dimmable lights of a room that are on get the brightness of the moment — day, evening, night — at once when turned on, then gradually; optionally the warmth too. Smart Comfort **never turns a light on or off**, and a light changed by hand is left alone until it is turned off.

Bedrooms can have a **quiet morning** (dimmer until 09:30) and **naps** (`rooms[].naps:` — slots, or a `schedule` helper shared with [House Rules](https://github.com/juju35/ha-house-rules)).

```yaml
lighting:
  evening: 50
  warmth: false                    # brightness only
rooms:
  - name: Kids' bedroom
    lights: [light.kids, { entity_id: light.kids_night_light, night_only: true }]
    lighting: { quiet_morning: true }
    naps:
      - { start: "13:30", end: "15:30", days: [sat, sun] }
      - schedule.kids_nap
```

<details>
<summary>Lighting options</summary>

Set under `lighting:`, `rooms[].lighting:` or on the light item. `enabled`, `transition` and `morning_end` are global. Precedence: night, nap, quiet morning, then day / evening.

| Option | Default | Description |
|---|---|---|
| `enabled` | `true` | Adapt the lights (also the **Adaptive lighting** switch) |
| `day` / `evening` / `night` | 100 / 60 / 15 % | Brightness with the sun up, once it is down, in the quiet night |
| `warmth` | `true` | Also set the color temperature |
| `day_kelvin` / `evening_kelvin` / `night_kelvin` | 4000 / 2700 / 2200 K | Color temperatures |
| `transition` | 120 s | Duration of the gradual changes |
| `quiet_morning` / `morning` / `morning_end` | `false` / 40 % / 09:30 | Dimmer lights in the morning (Discover sets it on bedrooms) |
| `nap` | 15 % | Brightness during the naps |
| `morning_kelvin` / `nap_kelvin` | 3000 / 2200 K | Color temperatures of the quiet morning and naps |
| `night_only` | `false` | On a light item: a night light, set only at night and during naps |

</details>

<details>
<summary>Lights on presence: moved to House Rules in 2.0</summary>

Since 2.0, [House Rules](https://github.com/juju35/ha-house-rules) turns lights on and off with presence (`presence_light`). A room that still has `presence:` keeps working for the rest, and a repair lists it. To move:

1. Install House Rules (1.3.0 or later) from the Marketplace
2. In its panel, **Settings → Import → Analyze**, pick the rules and **Import**
3. Remove `presence:` from these rooms in Smart Comfort (room → Lighting → the bin next to *Lights on presence*)
4. A light whose House Rules slots set its brightness at every hour can leave the room's `lights` here

</details>

### Cards

The integration registers its cards itself (no resource to add): the **card**, the **mini card** and the **activity card**.

The round button at the top right of the header opens the panel: on **Overview**, or on **Activity** for the activity card (administrators, like the panel).

#### Card (`custom:smart-comfort-card`)

Every alert with its state, a tile per room with its main reading and problem, the notifications / device control / lighting / simulation switches, and the latest activity. A tap on an alert or a room opens its comfort sensor.

**Pause and boost**: an alert a device of its room can work on has a button — *Cool* (too hot: air conditioner, fans), *Heat* (too cold), *Purify* (polluted air, VOC, formaldehyde), *Dry* (humidity, condensation risk) — that boosts those devices for `hold_duration` (`smart_comfort.boost`); while they run it shows the time left, and a tap ends it. No button when the room has no such device or its family is switched off. The **On hold** section lists the pauses and boosts under way (a tap on × ends one), and the room tiles show them. The **Devices** button opens a menu: the device control switch, a duration, **Pause all** / **Boost all** (the card's rooms only, when `rooms` is set); it turns amber while something is on hold.

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/card.png" alt="The card: alerts, rooms, switches and activity" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/card-dark.png" alt="The card, dark mode" width="400"> |

```yaml
type: custom:smart-comfort-card
title: Smart Comfort        # optional
show_title: false           # optional: no title (shown by default)
show_subtitle: false        # optional: no subtitle (shown by default)
illustration: false         # optional: classic header, no illustration (shown by default)
animations: false           # optional: nothing moves in this card, as with the reduced motion setting of the system (true by default)
illustration_theme: night   # optional: auto (default, follows the theme), day or night
rooms: [Living room]        # optional: only these rooms
activity: 5                 # activity entries (5 by default, 0 for none)
hold_duration: 60           # minutes of the alert buttons' boost and of the device menu (60 by default)
```

In a Sections view the card is a whole section wide.

**Illustrated header** (90 px): a room with an air conditioner and a thermometer that shows the state of the home. The icon's colour is the status: green all good, grey only snoozed or handled alerts, blue cooling, amber an alert, red a critical one. Night with a dark theme; reduced motion is honoured.

| Animated header | Light | Dark |
|---|---|---|
| Too hot: the mercury rises and the sun turns (heat waves at night). | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/header-hot.gif" alt="Header, hot" width="368"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/header-hot-dark.gif" alt="Header, hot, dark mode" width="368"> |
| Too cold: the snowflake bobs by the low thermometer. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/header-cold.gif" alt="Header, cold" width="368"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/header-cold-dark.gif" alt="Header, cold, dark mode" width="368"> |
| Cooling: the air conditioner blows, its light blinks and the mercury goes down. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/header-cool.gif" alt="Header, cool" width="368"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/header-cool-dark.gif" alt="Header, cool, dark mode" width="368"> |
| Another alert: the alert sign pulses. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/header-warn.gif" alt="Header, warn" width="368"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/header-warn-dark.gif" alt="Header, warn, dark mode" width="368"> |

<details>
<summary>The same states on the panel's top bar</summary>

| Animated top bar | Light | Dark |
|---|---|---|
| Too hot. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-header-hot.gif" alt="Panel top bar, hot" width="480"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-header-hot-dark.gif" alt="Panel top bar, hot, dark mode" width="480"> |
| Too cold. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-header-cold.gif" alt="Panel top bar, cold" width="480"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-header-cold-dark.gif" alt="Panel top bar, cold, dark mode" width="480"> |
| Cooling. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-header-cool.gif" alt="Panel top bar, cool" width="480"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-header-cool-dark.gif" alt="Panel top bar, cool, dark mode" width="480"> |
| Another alert. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-header-warn.gif" alt="Panel top bar, warn" width="480"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-header-warn-dark.gif" alt="Panel top bar, warn, dark mode" width="480"> |

</details>

<details>
<summary>The top bar of each tab</summary>

The same living room on every tab, following the state of the home, with the tab's own piece in front of it.

| Tab | Light | Dark |
|---|---|---|
| Climate: the water heater, the house with its rooms, the set temperature, the misted window. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-tab-climate.gif" alt="Panel top bar, climate tab" width="480"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-tab-climate-dark.gif" alt="Panel top bar, climate tab, dark mode" width="480"> |
| Activity: the log, the fan and the purifier. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-tab-activity.gif" alt="Panel top bar, activity tab" width="480"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-tab-activity-dark.gif" alt="Panel top bar, activity tab, dark mode" width="480"> |
| Rooms: three of your rooms, those with an alert first. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-tab-rooms.gif" alt="Panel top bar, rooms tab" width="480"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-tab-rooms-dark.gif" alt="Panel top bar, rooms tab, dark mode" width="480"> |
| Outdoors: the terrace, its weather station and the air quality. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-tab-outdoors.gif" alt="Panel top bar, outdoors tab" width="480"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-tab-outdoors-dark.gif" alt="Panel top bar, outdoors tab, dark mode" width="480"> |
| Alerts: the alerts under way, the bell and the phone. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-tab-alerts.gif" alt="Panel top bar, alerts tab" width="480"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-tab-alerts-dark.gif" alt="Panel top bar, alerts tab, dark mode" width="480"> |
| Schedule: the time, the week and the night. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-tab-schedule.gif" alt="Panel top bar, schedule tab" width="480"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-tab-schedule-dark.gif" alt="Panel top bar, schedule tab, dark mode" width="480"> |
| YAML: the file being edited. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-tab-yaml.gif" alt="Panel top bar, yaml tab" width="480"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-tab-yaml-dark.gif" alt="Panel top bar, yaml tab, dark mode" width="480"> |
| Settings: the tools and the switches. | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-tab-settings.gif" alt="Panel top bar, settings tab" width="480"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/panel-tab-settings-dark.gif" alt="Panel top bar, settings tab, dark mode" width="480"> |

</details>

#### Mini card (`custom:smart-comfort-mini-card`)

The alerts of the moment (with their priority and their pause and boost buttons), what is on hold, the outdoor temperature and the day's type, and the switches (simulation included). The full card adds each alert's reminders, and on each room tile why a device works or the airing advice. The button at the top right switches to the full card and back (a click outside the card also brings it back).

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/card-mini.png" alt="The mini card: alerts of the moment and switches" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/card-mini-dark.png" alt="The mini card, dark mode" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/card-mini-full.png" alt="The mini card switched to the full card: alerts, rooms and activity" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/card-mini-full-dark.png" alt="The full card, dark mode" width="400"> |

```yaml
type: custom:smart-comfort-mini-card
# same options as the card, plus:
alerts: 3                   # alerts listed in the compact view (3 by default)
zoom: false                 # optional: no full card button
```

In a Sections view the mini card is half a section wide, the full card a whole section.

#### Activity card (`custom:smart-comfort-activity-card`)

What Smart Comfort did and why, live: devices turned on or off, lights adjusted, notifications sent, changes made by hand. Same illustrated header, with a pill counting today's entries.

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/card-activity.png" alt="The activity card: the latest activity of Smart Comfort" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-smart-comfort/main/screenshots/card-activity-dark.png" alt="The activity card, dark mode" width="400"> |

```yaml
type: custom:smart-comfort-activity-card
title: Smart Comfort        # optional ("" for no header)
show_title: false           # optional: no title (shown by default)
illustration: false         # optional: classic header (default: true)
animations: false           # optional: nothing moves in this card (default: true)
illustration_theme: night   # optional: auto (default), day or night
limit: 10                   # entries shown (10 by default)
kinds: [device, lighting]   # optional: device, lighting, presence (before 2.0), display, notified, manual, reset, failed
room: Living room           # optional: one room only
```

The last 300 entries are kept across restarts, and available with the WebSocket command `smart_comfort/activity` (`limit`).

### Entities

| Entity | Description |
|---|---|
| `sensor.smart_comfort_active_alerts` | Number of current problems; `alerts`, `snoozes`, `holds` (pauses and boosts under way), `suggestions` (the learned suggestions) and outdoor values as attributes |
| `sensor.smart_comfort_<room>_comfort` | `ok` or the main problem of the room; readings, openings, alerts, device targets (with `paused_until` / `boost_until`, and `reason`: why the device is in its state, in words, with its `reason_code`), `families`, `stale_sensors` and `limits` (what its alerts watch: `[too cold, too hot]` for the temperature, `[warning, serious]` for the rest, `null` for an alert turned off) as attributes |
| `sensor.smart_comfort_<room>_comfort_score` | Comfort now, 0 to 100 %: a little less when a heated room is below its setpoint or the humidity is outside 40–60 %, then each problem keeps 81 % of it (*info*), 56 % (*warning*) or 25 % (*critical*). The home's score in the panel is half the living spaces' average, half the worst one. Its statistics give the comfort of the day or the week |
| `sensor.smart_comfort_<room>_alert_since` | When the room's oldest current alert started (none without one), kept across restarts |
| `sensor.smart_comfort_<room>_airing` | What to do with the room's windows now: `open`, `keep_open`, `close` or `keep_closed`; `reason` (`co2`, `dry`, `cool`, `heat`, `humid`, `cold`) and, while a window is open, `drop` (ppm a minute), `ach` (air changes an hour) and `eta` (minutes to the `can_close` target) as attributes; rooms with openings only |
| `sensor.smart_comfort_<room>_open_since` | When an opening of the room was opened (none while all are closed), kept across restarts — closed and opened again while Home Assistant was off, the first opening still counts; rooms with openings only |
| `sensor.smart_comfort_today` | Today's type (`cold`, `cool`, `mild`, `hot`, `very_hot`) from the forecast, with `high`, `low`, `change`, `tomorrow_high`, the day's `actions` and `expensive` |
| `sensor.smart_comfort_last_notification` | Time of the last notification, with its `title`, `message`, `severity` |
| `binary_sensor.smart_comfort_heat_demand` | On while a heater of a room really heats; the `rooms` calling for heat and the `central_heating` switch as attributes |
| `calendar.smart_comfort_comfort_alerts` | One event per alert, from its start to its end, kept 90 days |
| `switch.smart_comfort_notifications` | Send notifications (problems are still tracked when off) |
| `switch.smart_comfort_device_control` | Control the devices |
| `switch.smart_comfort_air_conditioner_control`, `_fan_control`, `_purifier_control`, `_dehumidifier_control`, `_heating_control`, `_cover_control` | Control one family. Turned off, the devices Smart Comfort was driving go back to rest; those changed by hand are left as they are |
| `switch.smart_comfort_adaptive_lighting` | Adapt the brightness of the lights |
| `switch.smart_comfort_simulation` | Simulation: everything is decided as usual but nothing is sent to the devices; the Activity tab lists what would have been done, marked *Simulated*. Off by itself after `simulation_minutes` (`until` attribute); turned off, the real state is applied from scratch |
| `select.smart_comfort_household_mode` | Household mode: `auto` (from `guests`, `vacation` and `presence`), `home`, `away`, `vacation`, `guests`; the mode in force in `in_force`. Kept across restarts |
| `button.smart_comfort_notify_now` | Send every current problem now |
| `button.smart_comfort_cancel_snoozes` | Cancel every snooze |

### Actions

| Action | Fields | Description |
|---|---|---|
| `smart_comfort.snooze` | `duration` (min), `rooms`, `kinds` | Don't notify for a while |
| `smart_comfort.unsnooze` | `rooms` | Cancel the snoozes |
| `smart_comfort.acknowledge` | `rooms`, `kinds` | No reminder nor escalation for the current problems |
| `smart_comfort.notify_now` | | Send a summary now; returns `sent` |
| `smart_comfort.send_briefing` | | Send the morning briefing now; returns `sent` |
| `smart_comfort.get_config` | | Returns the options in use (administrators and automations) |
| `smart_comfort.reload` | | Reads the YAML again and applies what changed; returns `applied` and `conflicts` (administrators and automations) |
| `smart_comfort.pause_control` | `duration` (min, 60), `rooms`, `devices`, `families` | Leave the devices alone for a while, whatever the rooms need; returns the `devices` paused. The user needs the right to control them |
| `smart_comfort.boost` | `duration` (min, 60), `rooms`, `devices`, `families` | Full effect for a while: an air conditioner cooling (heating, for one in `heat`, or in `both` during the heating season), a fan or a purifier at its window boost, a dehumidifier drying, a heater at comfort. Then back to what the room needs (to rest when it needs nothing). Not for covers, nor for a family or the device control switched off; returns the `devices` boosted. A boost running when the control is switched off still ends on time |
| `smart_comfort.resume_control` | `rooms`, `devices` | End the pauses and boosts now; returns the `devices` resumed |

Rooms are given by name or id (`Living room` or `living_room`). Without `rooms` nor `devices`, every room. `families`: `climate`, `fans`, `purifiers`, `dehumidifiers`, `heating`, `covers` (no boost). Pauses and boosts are kept across restarts.

```yaml
action: smart_comfort.snooze
data:
  rooms: [Bedroom]
  duration: 480
```

```yaml
# Cool the living room down before guests come, for 45 minutes.
action: smart_comfort.boost
data:
  rooms: [Living room]
  families: [climate, fans]
  duration: 45
```

### Repairs

- **Entities of the configuration no longer exist**: a sensor, device or outdoor entity removed, renamed or disabled. **Fix** removes them from the configuration (a device with its settings), and from `smart_comfort.yaml` too.
- **Devices not responding**: a device that never showed a command, even after `confirm_tries` more tries (a cloud device asleep, an unsupported preset). Gone once it shows one.
- **Sensors have gone quiet**: nothing reported for `stale_after` minutes. Their last value is left out: the alerts that depend on them end, the devices of their rooms are left as they are. Gone once they report again. HomeKit indoor PM2.5, PM10 and air quality sensors can report only when the value changes, so Smart Comfort ignores the silence limit for them and keeps using them until Home Assistant marks them unknown or unavailable.

### Events

- `smart_comfort_notified`: `at`, `title`, `message`, `severity`, `alerts`
- `smart_comfort_control`: `entity_id`, `action`, `data`, `target`, for each command sent to a device

### Diagnostics

**Settings → Devices & services → Smart Comfort → ⋮ → Download diagnostics** gives the options and the current state, to attach to an issue. Notifiers and the notification link are redacted.

## How it works

Every 30 seconds, and a few seconds after a watched sensor changes, Smart Comfort reads the rooms, drives the devices, then decides whether to notify:

1. A problem is **pending** while its condition holds for less than the delay, **active** after, and over once the value is back past the threshold by the hysteresis
2. An active problem is **due** when it has never been notified, got worse by the escalation step, or after the reminder delay (the critical reminders' steps for a critical one not acknowledged). Snoozed problems are skipped, and so are the new ones of a room the flood guard keeps quiet (told in its summary)
3. The first due problem opens the digest window; at its end, **one** notification lists every current problem. Critical problems go out at once
4. Living spaces too hot (or too cold) together are told as one household alert
5. During quiet hours, or while away or on vacation (household mode), only critical problems are sent; the others wait
6. When no notified problem is left, the notification is cleared

Episodes, snoozes and device targets survive a restart, so nothing is notified twice.

To debug:

```yaml
logger:
  logs:
    custom_components.smart_comfort: debug
```

## Development

```bash
npm ci && npm run build          # assembles the panel and the cards from src/ (not committed)
pip install -r requirements_test.txt && pytest
```

The panel and the larger cards are ES modules in `src/<file>/`, assembled into `custom_components/smart_comfort/frontend/` by `scripts/build-frontend.mjs`. The engine (`engine.py`), the device decisions (`control.py`) and the texts (`message.py`) are plain Python, tested without Home Assistant.

The screenshots are rendered by `python scripts/screenshots.py` (Playwright, mock data, light and dark); the **Screenshots** workflow commits them to pull requests.

### Releasing

1. Bump the version in `custom_components/smart_comfort/manifest.json` and add a `## <version>` section at the top of [CHANGELOG.md](https://github.com/juju35/ha-smart-comfort/blob/main/CHANGELOG.md)
2. Merge to `main`, then run the **Release** workflow by hand (`gh workflow run release.yml`): it creates the tag and the release with the changelog as notes (other bumps: `gh workflow run release.yml`)

## Translations

The integration, its notifications, panel and cards follow the language of Home Assistant (pt-BR uses the European Portuguese texts):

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
