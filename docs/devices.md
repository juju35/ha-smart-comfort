---
title: Devices
order: 5
icon: mdiAirConditioner
subtitle: What Smart Comfort does with air conditioners, fans, purifiers, dehumidifiers, heating and covers.
---

## The rules every device follows

- **Only what's needed.** A command is sent only when the target changes and the device isn't already in that state.
- **Your hand wins.** Change a device yourself and Smart Comfort leaves it alone for an hour (setting *Manual override*), then takes over again.
- **Windows matter.** Cooling and drying stop when a window stays open; fans and purifiers get a boost instead.
- **Nights are quiet.** From 22:00 to 07:00 (the *quiet night*), devices with night settings run quieter: a lower fan speed, a sleep preset, a silent mode.
- **Switch off what you want.** The *Device control* switch stops everything; its menu stops one family only. When you switch a family off, the devices Smart Comfort was running go back to rest — those you changed yourself are left as they are.

> [!TIP]
> Every action is listed in the **Activity** tab with its reason. Start there whenever a device surprises you.

## Air conditioner

**Cools above 23 °C, stops below 21 °C** — once the windows have been closed for 2 minutes.

- Turns off when a window stays open.
- Doesn't cool while it's cooler than 18 °C outside: no air conditioning in November because a sunny living room got warm.
- Waits a while if the room's shutters are closing for the sun: they may be enough.
- In another mode (heating, drying), it's left alone, but still turned off when a window stays open.

## Fans

**On above 23 °C, off below 22 °C**, and full speed while a window is open during the day (09:00–21:00), to bring the fresh air in.

A bathroom extractor can be boosted after a shower (a quick rise in humidity) by giving it a shower speed.

## Air purifiers

- **Boosted while a window is open** during the day, then back to how they were.
- **Boosted while the room's air is polluted** (fine particles, air quality index), back to normal once it's clean.
- At night, a purifier with a sleep preset stays quiet.
- *Keep on*: turns the purifier back on after a power cut.

## Dehumidifiers

- **Dry above 65 %, stop below 55 %**, and while there's a condensation risk.
- Off when a window stays open — airing dries the room.
- If the outdoor air is drier, Smart Comfort first suggests opening the windows and waits 30 minutes before drying.
- Left alone while the tank is full (an alert tells you).
- Boosted after a shower.

## Heating

- **Comfort or eco from a schedule** (a `schedule` helper: on = comfort). Without a schedule: comfort all the time (frost protection in an annex).
- **Away** setpoint while nobody is home, **frost protection** in annexes and while a window stays open.
- **Off when it's warm outside** (16 °C), and never while the air conditioner cools.
- **Anticipation**: comfort starts early enough for the room to be warm on time, from how fast it warms up.
- **EDF Tempo**: 2 °C cooler on red days, and a little warmer in the off-peak hours before one (white days: as you set them).
- Works with thermostats, pilot wire radiators (by their presets) and pellet stoves.

> [!NOTE]
> A guest room heated only when you have guests: give its heater an `input_boolean` as schedule, and *frost* outside the schedule.

## Covers

**Solar protection**: shutters, blinds and awnings close (or go to a position) while the sun is on their facade and it's warm, then go back to where they were.

- Tell each cover which way it faces (*Facing*: south, west…).
- With a window open behind, it only closes partway.
- Never moved during the quiet night, a nap, or while someone is in the room (with a presence sensor).
- An optional light sensor avoids closing for a cloudy sky.
- Awnings are retracted when the wind gets strong.

## Indicator lights and screens

The little lights and screens of your devices (a purifier's ring, a fan's display) are turned off during the quiet night and the naps, then back on. Discover finds them.

## Back to normal at a set time

*Reset at* puts a device back to its normal state at a given time, even after a change by hand — e.g. the bedroom purifier back to Auto at 20:40, whatever was done during the day.
