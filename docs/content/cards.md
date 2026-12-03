---
title: Dashboard cards
order: 7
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

## Mini card

The alerts to deal with, the outdoor temperature, and the notifications / device control / lighting switches (a tap toggles them). The button at the top right opens the full card; a click elsewhere brings it back.

![The mini card](shot:card-mini|400)

```yaml
type: custom:smart-comfort-mini-card
```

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
