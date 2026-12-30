---
title: The panel
order: 3
icon: mdiViewDashboardOutline
subtitle: A tour of the Smart Comfort page in the sidebar, tab by tab.
---

> [!SUMMARY]
> Everything happens on the **Smart Comfort** page of the sidebar (for administrators). **Overview** is your daily view, **Activity** explains what was done, the other tabs are for setting things up. Nothing changes until you click **Save**.

## Where do I…?

| I want to… | Go to |
|---|---|
| See what's wrong right now | **Overview** → *To handle first* |
| Stop being notified about a problem for a while | **Overview** → **Snooze** on the alert (4 hours) |
| See which room is cold, damp or badly insulated | **Climate** |
| Understand why a device just turned on | **Activity** |
| Pause the control of every device at once | **Overview** → the *Device control* switch |
| Add a sensor or a device to a room | **Rooms** → the room → **+** |
| Change the "too hot" temperature | **Alerts** (every room) or **Rooms** → the room → *Alerts* (one room) |
| Stop notifications at night | **Schedule** → *Quiet hours* |
| Choose which phone gets the notifications | **Settings** → *Notifications* |

## The top bar and the sidebar badge

The top bar shows the state of the home at a glance: the number of points to watch, the **comfort score**, the outdoor temperature, and a living room that changes with the situation (hot, cold, cooling, an alert). Each tab puts its own piece in front of it: the score on a screen, the house and the water heater, the rooms, the bell with the number of alerts, the week. Its round buttons send a summary now (**Notify now**) or open the integration.

The sidebar item carries a badge with the number of active alerts, coloured by the worst one.

![The sidebar badge](shot:panel-sidebar|500)

> [!TIP]
> Changes are never applied until you click **Save** (at the right of the tabs). **Discard** drops them.

## Overview

Your daily view, in two columns (one on a narrow screen).

- **The score**: a ring with the home's comfort out of 100, how many points to watch, their counts (critical, to watch, info) and the rooms that are fine; a bar per room group (living spaces, bedrooms, bathrooms) with its score; and the rooms short of an alert (a heated room below its setpoint, humidity out of range) with the points they cost.
- **To handle first**: every alert, the critical ones first, then the one that takes the most points off the score (**+18 pts**: what the home's score wins back once it is over; an annex's alert is marked *not counted*), with **Snooze** (no notification for 4 hours), **Got it** (no more reminders for this problem) and, when a device of the room can work on it, a button to boost it for an hour (**Cool 1 h**, **Heat 1 h**, **Purify 1 h**, **Dry 1 h**; the time left while it runs, a click ends it). The household mode (**Auto · Home**, **Away**, **Vacation**, **Guests**, see [Alerts](alerts.md)) is in its header. A household alert (**Home — Heat wave**) stands for its rooms on one line; an alert kept quiet by the flood guard says *quiet: flood guard*, a reminded one *reminder 2*.
- **Rooms**: by group, with each group's score; **To watch** keeps only the rooms with an alert or short of one. A tile per room with its state, its readings and a *Boost* or *Paused* badge. Click a room to unfold its devices and lights, each with why it is in its state; **Room settings** opens it in the **Rooms** tab. The annexes and the outdoor places come last.
- **My day** (right): the day's type and high from the forecast, the low, the change since yesterday, and the gestures of the day as a timeline (*to do* or *automatic*); *Expensive hours* while your tariff is expensive (see [Alerts](alerts.md)).
- **Devices in action**: every device Smart Comfort is running, with its reason ("Cooling: the room is too warm"); under it the switches: notifications, device control (its menu turns off one family only), central heating (amber with the number of rooms calling for heat; a click shows the switch), adaptive lighting and simulation.
- **Last notification** and **Suggestions**.

With YAML or a configuration file, a **YAML · synced** badge in the top bar replaces the banner that was on every tab; a click reloads it. The YAML tab says where the configuration is kept in its bar.

> [!EXAMPLE]
> The score reads 70 for four living spaces: the office is too cold (**+18 pts**) and the bedroom's windows should be closed (**+2 pts**). Click **Heat 1 h** on the office's line: the heating goes to comfort at once, and the office tile shows *Boost · 60 min*.

### Suggestions

After two weeks, Smart Comfort spots your habits and suggests a setting in a **Suggestions** card: an alert notified 5 times or more without you ever tapping *Got it* (its threshold moved by a step, or an advice alert like *Open the windows* turned off in that room), an air conditioner or a fan you changed by hand 5 times or more (started 1 °C later). **Apply** changes the setting; **Dismiss** hides it. Either way it stays away for 30 days.

> [!EXAMPLE]
> "Bedroom: “Too hot” was notified 6 times in two weeks and never acknowledged. Move its threshold to 28 °C?" — you find 27.5 °C fine at night: **Apply**.

### Simulation

Turn on `switch.smart_comfort_simulation` to try a new setup safely: Smart Comfort decides as usual but sends nothing to your devices. The Overview shows a banner until when, and the **Activity** tab lists what would have been done, marked *Simulated*. It turns itself off after 4 hours (**Simulation length**, in Settings → Device control); then the real state is applied.

> [!EXAMPLE]
> You've just added the covers' winter mode: turn the simulation on for the afternoon, then check in Activity that the shutters would have opened at 10:00 and closed at 17:15.

Each device of an unfolded room tile says why it is in its state, in words: "Cooling: the room is too warm", "Changed by hand: left alone until 16:00", "Resting after its longest run, until 15:15".

## Climate

Your home cut open, each room tinted by the measure you pick: **Heating**, **Airing**, **Condensation**, **Insulation** or **Sun**. Click a room for its details, its temperature over 24 hours and what to do; under the house, a table compares every room. The water heater is shown there too, never driven. See [The climate of each room](climate.md).

![The Climate tab](shot:panel-climate|700)

> [!EXAMPLE]
> Pick **Condensation** on a cold morning: the bathroom is amber, with *1.2 °C of margin*. Its sheet says to air it for a few minutes.

## Activity

What Smart Comfort did, and why: "Cooling", "Window boost", "Off: a window stays open", "Changed by hand: left alone until 15:20", notifications sent and cleared…

![The Activity tab](shot:panel-activity|700)

This is the first place to look when you wonder "why did my fan just turn on?". Filter by devices, shutters, lights, notifications, changes by hand or simulated lines, and by room. Each day shows how many actions and notifications it had. At the top, today's figures: the actions, the notifications, the changes by hand and the simulated lines. On the right, **Most active today** lists the devices Smart Comfort moved the most. Click a line to open its entity.

## Rooms

Where each room is set up. The header tells how many rooms are to watch and how many are fine, and holds **Discover**. The rooms are listed on the left by type, with their reading and their alerts; click one to open its sheet on the right (on a phone or a tablet in portrait, the sheet is under the list): its alerts, **Pause 1 h** (or **Take back** while paused) and **Boost 1 h** for all its devices, the buttons to move it up or down or delete it, its readings (temperature, humidity, CO₂, PM2.5; in colour when an alert is about it) and its **airing advice** (open, keep open, close, keep closed), then one sub-tab at a time (with how many items each holds):

| Sub-tab | What you set |
|---|---|
| **Sensors** | Temperature, humidity, CO₂, volatile organic compounds, formaldehyde, noise, air quality |
| **Windows and doors** | The openings that hold back or trigger window alerts and boosts |
| **Devices** | Air conditioner, heaters, fans, purifiers, dehumidifiers |
| **Shutters** | Shutters, blinds, curtains, awnings |
| **Lighting** | Dimmable lights, quiet morning, naps |
| **Alerts** | Alerts customised for this room only |
| **Details** | Its name, type, Home Assistant **area** (its icon, and **Discover** keeps the room matched to it), **Persons** (whose room it is, see [Someone is away](devices.md#someone-is-away-not-everybody)) and **Main facade** (the side its windows face, for the [sun it gets](climate.md#sun)) |

**Devices** and **Shutters** have a line for each one, with what it does now and why (*Cooling: the room is too warm*, *Closed for the sun*); click it to unfold its settings. Only what the room has is shown; the **+** buttons add the rest. Each device shows its essential settings, the others are under **Advanced**. An empty field shows, greyed, the default it falls back to.

![A room](shot:panel-room|591)

## Outdoors

At the top, whether airing helps in some rooms now, then the outdoor readings: the temperature, humidity, dew point, air quality and noise, and the light, solar production and wind sensors your covers use. Under them, each of those sensors against its cover threshold (*sunny*, *not sunny*, *windy, awnings retracted*, *calm*).

> [!EXAMPLE]
> *Living room light: sunny (from 20,000)* and *Garden wind: calm (up to 40)*: the shutters close for the sun, the awning stays out.

 Beside **Forecast and day type** (the next five days from the weather entity, each with its type: cold, cool, mild, hot, very hot), **Weather warnings** lists the warning entities your covers follow (*Weather lock*) and whether one is on.

Then the places (**Add an outdoor place**, at the top, adds one): garden, terrace, balcony, with their temperature, humidity, air quality and noise sensors. Below, **other outdoor sensors** that belong to no area — a weather entity, a city air quality index. The worst air quality sensor counts, so list only today's overall index, not forecasts, pollen or single pollutants.

Outdoor values decide the window advice: open when it's cooler outside, close when it's hotter, noisier or polluted.

## Alerts

At the top, the **active alerts** and the **household mode**, one button per mode.

**Kinds of alert** is a table: each alert with its threshold, its priority (its severity), its delay, its reminders (the critical ones until you acknowledge them) and whether it is on. **Living spaces** and **Annexes** switch between the defaults of the living spaces and those of the cellars, garages and the like. Open a line to change it; hysteresis and escalation are under **Advanced**. The **Seasonal targets (ADEME)** card (off by default) makes too cold and too hot follow the season and the room type, with a table you can edit (see [Alerts](alerts.md)).

Below, three cards sum up the **household alerts**, the **flood guard** (both set in Settings → Notifications) and **what each mode sends**: every severity at home and with guests, only the critical alerts when away or on vacation. The flood guard card lists each room it holds back now (*Bedroom: 6 alerts held back since 11:10*); unfold it to see the kinds of alert and when the summary goes out at the latest.

See [Alerts and notifications](alerts.md) for what each setting does.

## Schedule

At the top, the quiet window under way with its times, and the choice between **Today** and **Week**. Then all the time windows on one 24-hour line, with the time now, grouped: **quiet** (quiet hours, quiet night, quiet morning), **energy** (with a `tariff` entity: today's expensive hours, read back from its history so a restart loses none, and hatched the likely rest of the day — yesterday's tariff changes a day later, told with today's Tempo colour: yesterday's peak hours on a blue day are expensive today if today is red; after the day's colour change (06:00 for Tempo), with **Tomorrow's tariff**), **air and shutters** (window boost, and tonight's night cooling from the forecast) and **notifications** (the morning briefing, the displays off):

| Window | Effect |
|---|---|
| **Quiet hours** | Only critical alerts are sent |
| **Quiet night** | Devices run quieter, lights at their night level |
| **Quiet morning** | Bedroom lights stay dimmer |
| **Window boost** | Fans and purifiers at full speed while a window is open |
| **Displays off** | Indicator lights and screens of the devices off |

**Week** shows the next days from the forecast instead: each one's type, high / low and household mode, and on tomorrow's column the **Tomorrow's tariff** state (red when it has expensive hours). Today shows the mode in force; the next days the mode you chose when it isn't **Auto** (it stays until you change it), **Vacation** where your `vacation` calendar has an event, else **Auto** (presence will decide).

> [!EXAMPLE]
> Your `vacation` entity is `calendar.holidays` with an event from Monday to Wednesday: those days read *Vacation*, the others *Auto*.

> [!NOTE]
> Hours read from the history need the recorder (on by default). A `vacation` boolean or binary sensor only tells about today: the days ahead read *Auto*.

![The Schedule tab](shot:panel-schedule|698)

## YAML

Your whole configuration as one YAML document, edited in place:

- **The band at the top** says where you are: **As saved**, **To check** once you edit, then **Valid** or **Not valid** after a check, and how many lines you changed. **Discard** drops your edits, **Check** reads the document without saving it, **Apply** (on once a check finds changes) asks you to confirm, then applies them.
- **The bar** says where the document comes from: **YAML** for `smart_comfort.yaml` (the whole file as written, comments included; applying keeps a `.bak` copy), **UI** when Home Assistant keeps the settings (every option as one document). **Copy**, **Export** (downloads it as `smart_comfort.yaml`) and **Import** (puts a file in the editor and checks it, nothing applied yet).
- **Beside the editor**, the **Plan** lists the top-level keys (with how many items a list holds) and, under `rooms` and `outdoors`, each room and place by its name: a click jumps to its line. **Before applying** shows what the last check found: each change, path by path (`old → new`), or each error with its path.

With the file, a valid edit that changes no option (a comment, the layout) can still be applied: it is written as is.

> [!NOTE]
> Without the file, `!secret` and `!include` are read when you apply: their values are what gets saved, not the tags. Keep them in `smart_comfort.yaml` instead (**Create smart_comfort.yaml**).

With `smart_comfort:` in `configuration.yaml`, the document is read only: copy it, or use **Reload the YAML** after editing the file (see [YAML](yaml.md)).

> [!EXAMPLE]
> Change `digest_window: 5` to `10`, click **Check**: **Before applying** shows `digest_window 5 → 10`. Click **Apply**, then confirm: Smart Comfort reloads with it.

## Settings

One card per subject, each setting on a row: what it does on the left, its value on the right. The **configuration source** (the `smart_comfort.yaml` file, its path, when it changed and **Reload**, see [YAML](yaml.md)), notifications (where, presence, grouping, reminders), the morning briefing and tariff, the **Climate** tab (its water heater, how its house is drawn), the **Rooms and illustrations** (the picture of each room there, see [the climate of each room](climate.md)), the default behaviour of each device family (one folded group per family, and the **Central heating** switch, see [Devices](devices.md)), adaptive lighting and the dashboards.

> [!EXAMPLE]
> To be told sooner of alerts that come in a burst, find **Digest window** in **Notifications** and lower it to 2: one grouped notification after 2 minutes instead of 5.
