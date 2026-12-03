---
title: Welcome
order: 1
icon: mdiBookOpenPageVariantOutline
subtitle: Start here — what Smart Comfort does and how to set it up in a few minutes.
---

<p class="btn-row"><a class="btn" href="getting-started.md">Get started in 5 minutes</a><a class="btn ghost" href="https://github.com/juju35/ha-smart-comfort">View on GitHub</a></p>

## What Smart Comfort does

Smart Comfort watches each room of your home — temperature, humidity, CO₂, air quality, noise, open windows — and does two things:

1. **It tells you when something needs your attention**, without flooding your phone. One notification when a problem starts, a new one only if it gets worse, everything grouped in a single notification that disappears once all is fine again.
2. **It acts for you**, if you let it: air conditioners, fans, purifiers, dehumidifiers, heating and shutters are turned on, adjusted and turned off according to the room, the windows and the time of day.

You don't have to write automations. Smart Comfort finds your rooms and devices by itself, and its defaults are meant to work as they are.

![The Smart Comfort panel](shot:panel-overview|700)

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

## Three ideas to keep in mind

**Episodes, not repetitions.** A room that stays too hot all afternoon gives you one notification, not one every hour. You're notified again only if it gets clearly worse.

**Everything starts from the rooms.** A room is a Home Assistant area: its sensors, its windows, its devices and its lights. Most settings are defaults for every room, which each room can override.

**Your hand always wins.** When you change a device or a light yourself, Smart Comfort leaves it alone for a while (an hour by default) instead of fighting you.

The full list of options lives in the [README](https://github.com/juju35/ha-smart-comfort#settings-reference); this manual explains how to use them.
