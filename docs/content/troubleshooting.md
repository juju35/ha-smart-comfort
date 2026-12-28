---
title: Troubleshooting
order: 11
icon: mdiLifebuoy
subtitle: Answers to the most common questions and problems.
---

> [!SUMMARY]
> Something surprised you? Open the **Activity** tab first: it says what Smart Comfort did and why. Below, the most common questions, by theme.

## First reflex: the Activity tab

Whatever surprises you — a device turning on, a light dimming, a notification — the **Activity** tab of the panel says what Smart Comfort did and why. If an action isn't listed there, it wasn't Smart Comfort. Lines marked *Simulated* were not sent: the simulation is on (`switch.smart_comfort_simulation`). In the Overview, unfold a room's tile: each device says why it is in its state.

## Notifications

### I don't receive anything

- Check **Settings → Notifications**: is a notify action selected?
- Is the **Notifications** switch on (Overview)?
- Are you in **quiet hours**, or is nobody home? Only critical alerts are sent then.
- Was Home Assistant restarted less than 10 minutes ago?
- Press **Notify now**: if there's a current problem, you receive it at once.

### The notification stays on my phone

Clearing needs the **Companion app** notifier (`notify.mobile_app_…`, or a group of them). Other notifiers can't remove a notification.

### I'm notified again for the same problem

That's the escalation: the value got worse by the escalation step (1 °C for "too hot"). Raise the step, or set it to 0. Also check that no **reminder** is set in Settings → Notifications.

## Devices

### The air conditioner turned on although it's cold outside

Check **Min. outdoor temperature** (`climate.min_outdoor`, 18 °C by default) in Settings → Device control → Air conditioner: no cooling while it's cooler outside. Raising the room's *Cool from* threshold helps too.

### A device keeps undoing what I set

Smart Comfort leaves a device alone for an hour after you change it by hand (*Manual override*), then applies its target again. This holds right after Home Assistant restarts too, for a change made from a dashboard, the app, Apple Home, a voice assistant or an automation. Increase the delay, adjust the device's thresholds, or remove the device from the room if you'd rather drive it yourself. A device with *Back to normal at* goes back to normal at that time even after a change by hand.

### A device does nothing

- Is **Device control** on, and its family on in the menu?
- Is a window of the room open? Cooling and drying stop then.
- Is it the quiet night, a nap, or is the device left alone after a change by hand? Click the room's tile in the **Overview**: each device shows its target and, changed by hand, "manual until…".
- Is it paused by `smart_comfort.pause_control`? The room's comfort sensor shows `paused_until`; `smart_comfort.resume_control` ends it.
- For heating: is it warmer outside than *Off from (outdoors)* (16 °C)?

### "Heating fault", but the radiator works

The room didn't warm up for 3 hours while its heater was on. In a slow room (balanced radiators, underfloor heating), that can be normal: raise **Fault after (min)** in Settings → Device control → Heating → Windows and safety, or for that heater only in its *Advanced* settings. See [A room that warms up slowly](devices.md#a-room-that-warms-up-slowly).

### A repair says devices are not responding

Smart Comfort sent a command, the device never showed it, and sending it again (3 times by default, *Command re-sends* in Settings → Device control) didn't help: a cloud device asleep, a preset or a mode it doesn't accept, a lost connection. The Activity tab shows "No response from the device". Check the device in Home Assistant and try the same action from **Developer tools → Actions**. The repair goes away as soon as the device shows a command. Set *Command re-sends* to 0 to never send a command again — the right setting for a device that can't report its state (driven by an infrared remote, or whose state is only assumed).

### Smart Comfort and an automation fight over a device

Don't drive the same device from both. Remove the device from the room in Smart Comfort, or disable your automation.

## Sensors and rooms

### A window sensor seems ignored

A window sensor unavailable for 10 minutes (empty battery…) is left out of its room so it doesn't block the alerts and devices. It comes back as soon as it reports again.

### A repair says sensors have gone quiet

A sensor that has reported nothing for 4 hours (*Sensor silence limit*, in Settings → Notifications → advanced) has probably lost its battery or its connection. Its last value is left out, as if it were unavailable: the alerts that depend on it end, and the devices of its room are left as they are, instead of running on a frozen reading. The repair goes away as soon as it reports again.

HomeKit indoor PM2.5, PM10 and air quality sensors can report only when the value changes. The silence limit does not apply to these readings. Smart Comfort keeps using them until Home Assistant marks them unknown or unavailable, or the entity disappears.

> [!TIP]
> Some sensors only report when their value changes. If one of yours is flagged although it works, raise the limit, or set it to 0 to never judge a sensor silent.

### A repair says entities no longer exist

An entity of the configuration was removed, renamed or disabled. **Fix** in the repair removes it from the configuration (a device goes with its settings). If you renamed it, pick the new one in the room instead (Rooms → the room), and the repair goes away.

### The Climate tab says Learning or Not measured

The insulation is measured on nights with the heating off, the windows closed and at least 5 °C between inside and outside; the sun, while it is on the room's **Main facade** with the heating off. A radiator that never stops, or a window sensor stuck on open, leaves nothing to measure. See [The climate of each room](climate.md).

### Discover picked the wrong sensor

Change it in the room (Rooms → Sensors). Running Discover again won't overwrite your choice.

### Discover missed a room or a device

Discover looks at **areas**: assign the device to the right area in Home Assistant, then run Discover again. You can also add anything by hand with the **+** buttons.

## Getting help

When opening an issue, attach the diagnostics: **Settings → Devices & services → Smart Comfort → ⋮ → Download diagnostics** (your notifiers are redacted). Debug logs help too:

```yaml
logger:
  logs:
    custom_components.smart_comfort: debug
```

<p class="btn-row"><a class="btn" href="https://github.com/juju35/ha-smart-comfort/issues">Open an issue on GitHub</a></p>
