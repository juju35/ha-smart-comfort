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
| Understand why a device just turned on | **Activity** |
| Pause the control of every device at once | **Overview** → the *Device control* switch |
| Add a sensor or a device to a room | **Rooms** → the room → **+** |
| Change the "too hot" temperature | **Alerts** (every room) or **Rooms** → the room → *Alerts* (one room) |
| Stop notifications at night | **Schedule** → *Quiet hours* |
| Choose which phone gets the notifications | **Settings** → *Notifications* |

## The top bar and the sidebar badge

The top bar shows the state of the home at a glance: the number of points to watch, the **comfort score**, the outdoor temperature, and an illustration that changes with the situation (hot, cold, cooling, an alert). Its round buttons send a summary now (**Notify now**) or open the integration.

The sidebar item carries a badge with the number of active alerts, coloured by the worst one.

![The sidebar badge](shot:panel-sidebar|500)

> [!TIP]
> Changes are never applied until you click **Save** (at the right of the tabs). **Discard** drops them.

## Overview

Your daily view, laid out like System Hub's Status tab.

- **The score**: the home's comfort out of 100, then how many alerts are critical, to watch and for information, and how many rooms are fine (no alert, nothing short of one). Under it, the rooms short of an alert (a heated room below its setpoint, humidity out of range) and the points they cost.
- **Switches** for the household mode (**Auto · Home**, **Away**, **Vacation**, **Guests**, see [Alerts](alerts.md)), the notifications, the device control and the adaptive lighting. The device control switch opens a menu to turn off one family only (air conditioners, fans, purifiers, dehumidifiers, heating, covers). With a [central heating switch](devices.md), a **Central heating** pill shows whether it's on, amber with the number of rooms calling for heat; click it to see the switch.
- **Today**: the day's type and high from the forecast, the low, the change since yesterday, and the gestures of the day (*to do* or *automatic*); *Expensive hours* while your tariff is expensive (see [Alerts](alerts.md)).
- **To handle first**: every alert, the critical ones first, then the one that takes the most points off the score (**+25 pts**: what you win back once it is over; an annex's alert is marked *not counted*), with **Snooze** (no notification for 4 hours), **Got it** (no more reminders for this problem) and, when a device of the room can work on it, a button to boost it for an hour (**Cool 1 h**, **Heat 1 h**, **Purify 1 h**, **Dry 1 h**; the time left while it runs, a click ends it). A household alert (**Home — Heat wave**) stands for its rooms on one line; an alert kept quiet by the flood guard says *quiet: flood guard*, a reminded one *reminder 2*.
- **Rooms by type**: living spaces, bedrooms, bathrooms and annexes in columns, each with its score; a tile per room with its state, its readings and a *Boost* or *Paused* badge. Click a room to unfold its devices and lights: their state, what Smart Comfort aims for, and "manual until…" for one you changed by hand; **Room settings** opens it in the **Rooms** tab. The outdoor places come last.

> [!EXAMPLE]
> The score reads 55: the office is too cold (**+25 pts**) and the bedroom's windows should be closed (**+10 pts**). Click **Heat 1 h** on the office's line: the heating goes to comfort at once, and the office tile shows *Boost · 60 min*.

### Suggestions

After two weeks, Smart Comfort spots your habits and suggests a setting in a **Suggestions** card: an alert notified 5 times or more without you ever tapping *Got it* (its threshold moved by a step, or an advice alert like *Open the windows* turned off in that room), an air conditioner or a fan you changed by hand 5 times or more (started 1 °C later). **Apply** changes the setting; **Dismiss** hides it. Either way it stays away for 30 days.

> [!EXAMPLE]
> "Bedroom: “Too hot” was notified 6 times in two weeks and never acknowledged. Move its threshold to 28 °C?" — you find 27.5 °C fine at night: **Apply**.

### Simulation

Turn on `switch.smart_comfort_simulation` to try a new setup safely: Smart Comfort decides as usual but sends nothing to your devices. The Overview shows a banner until when, and the **Activity** tab lists what would have been done, marked *Simulated*. It turns itself off after 4 hours (**Simulation length**, in Settings → Device control); then the real state is applied.

> [!EXAMPLE]
> You've just added the covers' winter mode: turn the simulation on for the afternoon, then check in Activity that the shutters would have opened at 10:00 and closed at 17:15.

Each device of an unfolded room tile says why it is in its state, in words: "Cooling: the room is too warm", "Changed by hand: left alone until 16:00", "Resting after its longest run, until 15:15".

## Activity

What Smart Comfort did, and why: "Cooling", "Window boost", "Off: a window stays open", "Changed by hand: left alone until 15:20", notifications sent and cleared…

![The Activity tab](shot:panel-activity|700)

This is the first place to look when you wonder "why did my fan just turn on?". Filter by devices, lights, notifications or changes by hand, and by room. Click a line to open its entity.

## Rooms

Where each room is set up. Each room folds into sections:

| Section | What you set |
|---|---|
| **Sensors** | Temperature, humidity, CO₂, volatile organic compounds, formaldehyde, noise, air quality |
| **Windows and doors** | The openings that hold back or trigger window alerts and boosts |
| **Devices** | Air conditioner, heaters, fans, purifiers, dehumidifiers, covers |
| **Lighting** | Dimmable lights, quiet morning, naps |
| **Alerts** | Alerts customised for this room only |

Only what the room has is shown; the **+** buttons add the rest. Each device shows its essential settings, the others are under **Advanced**. An empty field shows, greyed, the default it falls back to.

![A room](shot:panel-room|591)

## Outdoors

Garden, terrace, balcony: their temperature, humidity, air quality and noise sensors. Below, **other outdoor sensors** that belong to no area — a weather entity, a city air quality index.

Outdoor values decide the window advice: open when it's cooler outside, close when it's hotter, noisier or polluted.

## Alerts

One line per alert with its state, threshold and severity. Open a line to change it; hysteresis, delay and escalation are under **Advanced**. The **Seasonal targets (ADEME)** card (off by default) makes too cold and too hot follow the season and the room type, with a table you can edit (see [Alerts](alerts.md)). The **Annex defaults** group holds the same settings for cellars, garages and the like.

See [Alerts and notifications](alerts.md) for what each setting does.

## Schedule

All the time windows on one 24-hour line, with the time now:

| Window | Effect |
|---|---|
| **Quiet hours** | Only critical alerts are sent |
| **Quiet night** | Devices run quieter, lights at their night level |
| **Quiet morning** | Bedroom lights stay dimmer |
| **Window boost** | Fans and purifiers at full speed while a window is open |
| **Displays off** | Indicator lights and screens of the devices off |

![The Schedule tab](shot:panel-schedule|698)

## Settings

Notifications (where, presence, grouping, reminders), the default behaviour of each device family (and the **Central heating** switch, see [Devices](devices.md)), adaptive lighting, and the **configuration source** (the `smart_comfort.yaml` file, see [YAML](yaml.md)).

## YAML

Your configuration as YAML, only what differs from the defaults, with a **Copy** button. Handy to keep a copy or to share your setup in an issue.
