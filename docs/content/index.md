---
title: Welcome
order: 1
icon: mdiBookOpenPageVariantOutline
subtitle: Start here — what Smart Comfort does and how to set it up in a few minutes.
---

<p class="btn-row"><a class="btn" href="getting-started.md">Get started in 5 minutes</a><a class="btn ghost" href="https://github.com/juju35/ha-smart-comfort">View on GitHub</a></p>

> [!SUMMARY]
> Smart Comfort keeps an eye on every room of your home and **tells you when something isn't comfortable** — too hot, too cold, stale air, too humid, a window to open or close — **without flooding your phone**. If you let it, it also **drives your devices for you**: air conditioner, fans, purifiers, dehumidifiers, heating and shutters. No automation to write.

## What Smart Comfort does

Smart Comfort watches each room — temperature, humidity, CO₂, volatile organic compounds, formaldehyde, air quality, noise, open windows — and does two things:

1. **It tells you when something needs your attention**, without flooding your phone. One notification when a problem starts, a new one only if it gets worse, everything grouped in a single notification that disappears once all is fine again.
2. **It acts for you**, if you let it: air conditioners, fans, purifiers, dehumidifiers, heating and shutters are turned on, adjusted and turned off according to the room, the windows and the time of day.

You don't have to write automations. Smart Comfort finds your rooms and devices by itself, and its defaults are meant to work as they are.

![The Smart Comfort panel](shot:panel-overview|700)

## A summer day with Smart Comfort

To see what this means in practice, follow a living room with an air conditioner, a fan and a window sensor, on a hot day:

| Time | What happens | What Smart Comfort does |
|---|---|---|
| 08:45 | It's 19 °C outside, 24 °C inside | One silent notification: *Living room — open the windows*, since it's cooler outside |
| 09:15 | You open the window | The fan runs at full speed to bring the fresh air in, and the notification disappears |
| 11:30 | It's now 26 °C outside, warmer than inside | A notification: *Living room — close the windows* |
| 11:35 | You close the window | The fan's boost ends |
| 14:00 | The room reaches 23 °C | The air conditioner starts cooling. Even if the room goes past 27 °C, you get **no** "too hot" alert: the air conditioner is already on it |
| 22:00 | The quiet night begins | Devices that have night settings (a silent mode, a sleep preset) switch to them |

You touched your phone twice. Everything else happened on its own — and the **Activity** tab of the panel tells you, line by line, what was done and why.

## Where to start

| You want to… | Read |
|---|---|
| Install it and get a first result | [Getting started](getting-started.md) |
| Find your way around the Smart Comfort page | [The panel](panel.md) |
| Understand and tune the notifications | [Alerts and notifications](alerts.md) |
| Let Smart Comfort drive your devices | [Devices](devices.md) |
| Adapt the lights to the time of day | [Adaptive lighting](lighting.md) |
| Show Smart Comfort on a dashboard | [Dashboard cards](cards.md) |
| Keep your configuration in a YAML file | [YAML](yaml.md) |
| Fix something that doesn't behave as expected | [Troubleshooting](troubleshooting.md) |
| Understand a word of this manual | [Glossary](glossary.md) |

## Three ideas to keep in mind

**One problem, one notification.** A room that stays too hot all afternoon gives you one notification, not one every hour. You're notified again only if it gets clearly worse.

**Everything starts from the rooms.** A room is a Home Assistant area: its sensors, its windows, its devices and its lights. Most settings are defaults for every room, which each room can change for itself.

**Your hand always wins.** When you change a device or a light yourself, Smart Comfort leaves it alone for a while (an hour by default) instead of fighting you.

> [!TIP]
> You don't need to read everything. Follow [Getting started](getting-started.md), let Smart Comfort run for a day, and come back here only when you want to change something.

The full list of options lives in the [README](https://github.com/juju35/ha-smart-comfort#settings-reference); this manual explains how to use them.
