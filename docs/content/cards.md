---
title: Dashboard cards
order: 8
icon: mdiCardsOutline
subtitle: The Smart Comfort cards and how to add them to a dashboard.
---

> [!SUMMARY]
> Three cards come with Smart Comfort, nothing to install: the **mini card** for your home dashboard, the **card** for a comfort view, the **activity card** to see what's happening. Add them like any card: edit a dashboard → **Add card** → *Smart Comfort*.

## Which card?

| Card | Best for |
|---|---|
| **Mini card** | The home dashboard: the alerts of the moment and the switches, in little space |
| **Card** | A dedicated comfort view: every alert, every room, the latest activity |
| **Activity card** | Understanding what Smart Comfort does, live |

To add one: edit a dashboard → **Add card** → search for *Smart Comfort*. The visual editor offers the main options.

The round button at the top right of the header opens the panel: on **Overview**, or on **Activity** for the activity card (administrators, like the panel).

## Mini card

The alerts to deal with, the outdoor temperature, and the notifications / devices / lighting buttons. Notifications and lighting toggle with a tap; **Devices** opens its menu. The button at the top right opens the full card; a click elsewhere brings it back.

![The mini card](shot:card-mini|400)

```yaml
type: custom:smart-comfort-mini-card
```

- **At a glance**: each alert shows its priority (*High*, *Medium*, *Low*), the header the day's type after the outdoor temperature (*Outside 31 °C · Hot*).
- **In the full card**: the alert says how many reminders went out, or that it stays *quiet* while the flood guard holds the room; each room tile says why a device works (*Cooling: the room is too warm*) or, with nothing running, the airing advice (*Close the windows*).
- **Suggestion** (full card): the first habit Smart Comfort spotted (*an alert never acknowledged: move its threshold?*); an administrator can **Apply** or **Dismiss** it right there.
- **Simulation**: the fourth switch, to try your settings without moving a device (see [panel.md](panel.md)).

> [!EXAMPLE]
> The living room tile reads *27.8 °C · Too hot* and under it *Cooling: the room is too warm*: the air conditioner is on it, nothing to do.

### Act on an alert, pause or boost

- **On an alert**: when a device of the room can work on it, the alert has a button — **Cool 1 h** for too hot (air conditioner, fans), **Heat 1 h** for too cold, **Purify 1 h** for polluted air, **Dry 1 h** for damp air. A tap runs those devices at full effect for an hour, then Smart Comfort takes them back. While they run, the button shows the time left; tap it again to stop.
- **On hold**: the pauses and boosts under way, one line per room, with the time left. Tap **×** to end one now.
- **Devices menu**: the device control switch, then a duration and **Pause all** or **Boost all** — for a party, a film night, or to cool the whole home before you come back.

> [!EXAMPLE]
> 18:30, the living room is at 27 °C and you have guests at 19:00. Tap **Cool 1 h** on the alert: the air conditioner and the fan start at once. At 19:30 the boost ends; if it's still warm, the air conditioner keeps cooling for the room, else it turns off.

> [!TIP]
> One hour is the default: set `hold_duration` (minutes) on the card to change it. No button on an alert means the room has no device for it, or its family is switched off.

## Card

Every alert with its state, a tile per room with its main reading and problem, the switches and the latest activity. A tap on an alert or a room opens its details.

![The card](shot:card|400)

```yaml
type: custom:smart-comfort-card
rooms: [Living room, Bedroom]   # optional: only these rooms
```

## Activity card

The latest actions of Smart Comfort and their reasons.

![The activity card](shot:card-activity|400)

```yaml
type: custom:smart-comfort-activity-card
room: Living room   # optional: one room only
```

## Useful options

| Option | Cards | Effect |
|---|---|---|
| `rooms` | card, mini card | Only these rooms |
| `room` | activity card | One room only |
| `illustration: false` | all | A plain header instead of the illustration |
| `illustration_theme` | all | `day` or `night` to force the illustration |
| `alerts` | mini card | Number of alerts in the compact view (3) |
| `hold_duration` | card, mini card | Minutes of the alert buttons' boost and of the Devices menu (60) |
| `activity` / `limit` | card / activity card | Number of activity lines |

The full list is in the [README](https://github.com/juju35/ha-smart-comfort#cards).

## An example dashboard

A simple comfort view: the mini card at the top of your home dashboard, and a dedicated view with the full card and the activity of the living room.

On the home dashboard:

```yaml
type: custom:smart-comfort-mini-card
```

On a *Comfort* view:

```yaml
type: vertical-stack
cards:
  - type: custom:smart-comfort-card
  - type: custom:smart-comfort-activity-card
    room: Living room
```

## Other ways to use Smart Comfort on a dashboard

Smart Comfort also creates entities you can use anywhere:

- `sensor.smart_comfort_active_alerts` — number of current problems
- `sensor.smart_comfort_<room>_comfort_score` — comfort of a room, great in a statistics graph
- `switch.smart_comfort_notifications`, `switch.smart_comfort_device_control` — for a button or an automation
- `calendar.smart_comfort_comfort_alerts` — the history of the alerts
