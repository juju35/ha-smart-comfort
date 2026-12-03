---
title: Adaptive lighting
order: 6
icon: mdiLightbulbAutoOutline
subtitle: Lights that follow the time of day, quiet mornings and naps.
---

> [!SUMMARY]
> Smart Comfort **never turns a light on or off**. It only chooses **how bright and how warm** a light is when you turn it on: bright by day, softer in the evening, very dim at night. You keep full control.

## How it works

Smart Comfort **never turns a light on or off**. When you turn on a dimmable light of a room, it gets the brightness of the moment at once, then follows the time of day gradually:

| Moment | Brightness | Warmth |
|---|---|---|
| Day (sun up) | 100 % | 4000 K |
| Evening (sun down) | 60 % | 2700 K |
| Quiet night (22:00–07:00) | 15 % | 2200 K |

Between day and evening, around sunset, the two blend smoothly. The warmth (colour temperature) can be turned off if you prefer to keep your own colours.

Change a light's brightness yourself and it's left alone until you turn it off (or for an hour).

> [!EXAMPLE]
> 14:00, you turn the kitchen light on: 100 %, a neutral white. 20:00, the sun has set: the same light, if it's on, slowly goes down to 60 % and a warm white. 23:30, you get up for a glass of water and turn it on: 15 %, very warm — no dazzling in the middle of the night.

## Quiet morning

In bedrooms, the lights stay dimmer (40 %) after the night, until 09:30. Discover turns it on for the rooms it recognises as bedrooms; set it per room in **Rooms → Lighting**.

> [!EXAMPLE]
> Saturday, 08:15: you turn on the bedroom light without waking the whole house — it comes on at 40 %, in a soft white.

## Naps

During a nap, the lights of the room go dim, the devices quiet down, the shutters stay still, and indicator lights turn off.

Add naps in **Rooms → Lighting → Nap**:

- **Slots**: e.g. 13:30–15:30 on Saturday and Sunday
- **Nap schedule**: an entity that is on during a nap — a `schedule` helper (which [House Rules](https://github.com/juju35/ha-house-rules) can share), or an `input_boolean` for an unplanned nap

> [!EXAMPLE]
> The little one naps from 13:30 to 15:30 at weekends. Add that slot to the kids' bedroom: during the nap, its lamp stays at 15 %, the purifier quiets down, its ring goes dark and the shutters don't move.

## Night lights

Mark a light as a **night light** to have it set only at night and during naps, and left alone by day.

![Quiet morning and naps of a bedroom](shot:panel-naps|700)

## Lights on presence

Turning lights on and off with presence moved to [House Rules](https://github.com/juju35/ha-house-rules) in Smart Comfort 2.0. House Rules can import your old settings (**Settings → Import → Analyze**).
