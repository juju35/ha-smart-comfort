---
title: Devices
order: 5
icon: mdiAirConditioner
subtitle: What Smart Comfort does with air conditioners, fans, purifiers, dehumidifiers, heating and covers.
---

> [!SUMMARY]
> Put a device in a room and Smart Comfort drives it for you, with sensible defaults: the air conditioner cools when it's hot, the dehumidifier dries when it's damp, the shutters close when the sun hits the facade… Change a device yourself and it's left alone for an hour. Don't want a device driven? Remove it from the room, or turn its family off.

## The rules every device follows

- **Only what's needed.** A command is sent only when the target changes and the device isn't already in that state.
- **Your hand wins.** Change a device yourself and Smart Comfort leaves it alone for an hour (setting *Manual override*), then takes over again.
- **Windows matter.** Cooling and drying stop when a window stays open; fans and purifiers get a boost instead.
- **Nights are quiet.** From 22:00 to 07:00 (the *quiet night*), devices with night settings run quieter: a lower fan speed, a sleep preset, a silent mode.
- **Checked, not assumed.** A command the device doesn't show after 3 minutes is sent again, up to 3 times (*Command re-sends*); a device that never responds is listed in a repair. A device that can't report its state (an infrared remote, an assumed state): set *Command re-sends* to 0.
- **Switch off what you want.** The *Device control* switch stops everything; its menu stops one family only. When you switch a family off, the devices Smart Comfort was running go back to rest — those you changed yourself are left as they are.

> [!TIP]
> Every action is listed in the **Activity** tab with its reason. Start there whenever a device surprises you.

Each section below follows the same plan: what the device does, an example, and the settings you're most likely to change. They're in **Settings → Device control** for every room, and in **Rooms → the room → the device** for one device only. The values shown are the defaults.

## Air conditioner

**It cools when the room is hot, and stops once it's cool again** — but only with the windows closed.

> [!EXAMPLE]
> 15:00, the living room reaches 23.4 °C, its window has been closed for a while: the air conditioner starts cooling. At 21 °C, it turns off. If you open the window in between, it stops after a minute: no point cooling the garden.

- It waits for the windows to have been closed for 2 minutes, and turns off when one stays open.
- No cooling while it's cooler than 18 °C outside — no air conditioning in November because a sunny living room got warm. Open the window instead.
- If the room's shutters are closing for the sun, it waits up to 15 minutes: they may be enough.
- Set to another mode by you (heating, drying), it's left alone — but still turned off when a window stays open. To have Smart Comfort heat with it, give it a [program](#a-program-time-slots-presence-cooling-or-heating).

| Setting | Default | What it changes |
|---|---|---|
| **Cool from** / **Off below** | 23 / 21 °C | When it starts and stops cooling |
| **Min. outdoor temperature** | 18 °C | No cooling while it's cooler than this outside (empty: no limit) |
| Night fan mode | none | A quieter fan mode during the quiet night, e.g. `silent` |

### Pre-cooling and expensive hours

- **Pre-cooling**: on a hot day (from the [morning briefing](alerts.md)'s forecast), the air conditioner starts 1 °C sooner (**Pre-cooling** in Settings → Morning briefing and tariff), so the room doesn't overheat at the afternoon peak.
- **Expensive hours**: while your **Electricity tariff** entity is in an expensive state (`hp`, `rouge`…), it starts 1 °C later (**Expensive hours: cooling**). No pre-cooling during them.
- Smart Comfort learns how fast each room cools down, as it does for the heating: the panel shows how long until the room is at its setpoint.

> [!EXAMPLE]
> A 31 °C day is forecast. At 13:00 the living room is at 22.6 °C: with pre-cooling, the air conditioner starts (22 °C instead of 23 °C). At 18:00 peak hours begin: it waits until 24 °C before starting again.

### Several in one room

A large room can have several: add them one by one (Rooms → the room → **Devices**), each with its own thresholds, setpoint and program. They all go by the room's temperature, so give it several sensors too: with more than one **Temperature** (or **Humidity**) sensor, Smart Comfort takes their average and leaves out those that don't answer. None cools while another one heats. Several heaters in a room work the same way.

> [!EXAMPLE]
> The loft has a unit at each end and two thermometers, 24 °C by the kitchen and 23 °C by the sofa: 23.5 °C on average. The first unit starts at 23 °C; the second one, set to **Cool from** 26 °C, only joins in on the hottest days.

### A program: time slots, presence, cooling or heating

**Comfort when you're there, eco the rest of the time — in summer and, for a reversible unit, in winter too.** Open the **Program** block of the air conditioner (or of **Settings → Device control → Air conditioners** for every one). Without a program, nothing changes: it cools as above, all the time.

- **Mode**: *Cool*, *Heat* (a reversible unit), or *Both*: it heats in the heating season and cools the rest of the year.
- **Schedule**: a `schedule` helper of Home Assistant, as for the heating: on = comfort. **Outside the schedule**: *Eco* or *Off*.
- **Eco**: a higher cooling setpoint (**Eco setpoint (cooling)**, 27 °C), and *Cool from* / *Off below* move up with it (23 / 21 → 28 / 26 °C); a lower heating setpoint (**Eco setpoint (heating)**, 18 °C instead of 21 °C).
- **Nobody home**: *Eco* or *Off* while nobody is home (empty: as usual).
- **Presence sensor** of the room: eco once it has seen nobody for **Room empty for** (30 minutes); comfort again as soon as someone is back.
- **A slot's own setpoint**: in the helper's settings, give a time block additional data, `temperature: 25` (and `mode: heat` or `mode: cool` if you want): Smart Comfort uses it while that slot is on.
- **Heating** stops while it's at least 16 °C outside (**No heating from (outdoors)**), and when a window stays open. It starts early enough for the next comfort slot, from how fast the room warms up (2 hours at most). In a room with radiators, the air conditioner only helps: from 1 °C below its setpoint until it reaches it. *Both* follows the heating season's dates (15 October to 15 April by default, set in the **Alerts** tab under **Seasonal targets (ADEME)**), not the weather of the day. A unit serving several rooms heats for the coldest one (and cools for the warmest).

> [!EXAMPLE]
> Living room, mode *Both*, schedule on from 17:00 to 23:00, *Eco* outside it, *Off* when nobody is home. July, 15:00, nobody home: off. 17:00 everybody's back, 26 °C: it cools to 22 °C. 23:00: eco, it only cools again above 28 °C. In January, the same schedule heats to 21 °C in the evening and keeps 18 °C at night.

> [!TIP]
> Different temperatures at different times (24 °C in the evening, 26 °C in the afternoon)? One helper is enough: give each time block its own `temperature`.

### On the solar surplus, on hot days

**Cool with what your solar panels leave over.** Open the **Solar surplus and forecast** block of the air conditioner (or of **Settings → Device control → Air conditioners** for every one).

- **Solar surplus**: a power sensor of what is left once the home is served (positive while there is some), or an on/off entity of your inverter. No cooling without it, so none at night.
- **Cool from** (1500 W) and **Surplus for** (10 minutes): cooling starts once this much has been left for that long. It then goes on while anything is left, since the air conditioner uses part of the surplus itself, and stops once nothing has been left for 10 minutes.
- **Forecast high from**: cooling starts only on days forecast to reach it. Empty: every day.

A boost, or cooling you start yourself, doesn't wait for the sun.

> [!EXAMPLE]
> *Cool from* 1500 W, *Forecast high from* 28 °C. Today's high is 31 °C and the living room reaches 23 °C at 11:00, with 1800 W left since 10:45: it cools. The surplus drops to 600 W: it goes on. At 17:30 the home draws from the grid; at 17:40 the air conditioner stops.

> [!WARNING]
> Without surplus the room isn't cooled, however warm it gets. Leave the setting empty for a room that must stay cool.

## Fans

**On when the room is warm, and full speed while a window is open** during the day (09:00–21:00), to bring the fresh air in.

> [!EXAMPLE]
> The bedroom is at 24 °C: the fan runs at half speed. You open the window at 10:00: it goes to full speed while the window stays open, then back to half speed. Below 22 °C, it turns off.

While the room is heated, the fan **doesn't turn on to cool it**: a winter evening a little warm from the heating doesn't start it. The room counts as heated when one of its heaters in heat mode is heating, or aims at least at the fan's *Off below* temperature (a thermostat resting between two cycles), whoever set it: Smart Comfort, you, or its own schedule. One already blowing on Smart Comfort's command turns off; one you turned on yourself is left alone. The air conditioner follows the same rule.

> [!NOTE]
> A valve left in heat mode at a low setpoint in summer doesn't count, nor a heat pump in *auto* or *heat/cool* (it may be cooling).

A bathroom extractor can be boosted **after a shower**: Smart Comfort recognises a shower from a quick rise in humidity (10 points in 10 minutes), and runs the extractor at its shower speed for 30 minutes.

| Setting | Default | What it changes |
|---|---|---|
| **On from** / **Off below** | 23 / 22 °C | When it turns on and off. Both empty: driven by the windows only |
| Speed | 50 % | Its speed when on |
| **Speed, window open** | 100 % | Its speed while a window is open, in the boost hours |
| **Speed after a shower** | none | Give one to a bathroom extractor to boost it after a shower |

## Air purifiers

**Boosted when it's needed, then back to how they were.**

- **While a window is open** during the day — the outdoor air comes in.
- **While the room's air is polluted** (fine particles, air quality index) — back to normal once it's clean.
- At night, a purifier with a sleep preset stays quiet.

> [!EXAMPLE]
> You're cooking and the kitchen's PM2.5 climbs above 25 µg/m³: the purifier goes to full speed, and you get no "polluted air" alert since it's already handling it. Once the air is clean again, it goes back to how it was.

| Setting | Default | What it changes |
|---|---|---|
| **Speed, window open** | 100 % | Its speed during a boost |
| Night preset | none | E.g. `Sleep`, during the quiet night |
| **Keep on** | off | Turns it back on after a power cut |

## Dehumidifiers

**They dry the room when it's damp, and stop once it's dry.**

- Dry above 65 % humidity, stop below 55 %, and also while there's a condensation risk.
- Off when a window stays open — airing dries the room.
- If the outdoor air is drier, Smart Comfort first suggests opening the windows and waits 30 minutes before drying.
- Left alone while the tank is full (an alert tells you).
- Boosted after a shower.

> [!EXAMPLE]
> Laundry day: the utility room reaches 68 %. It's dry and sunny outside, so you first get *Open the windows (drier outside)*. You don't open them: 30 minutes later, the dehumidifier starts. At 55 %, it stops.

| Setting | Default | What it changes |
|---|---|---|
| **On from** / **Off below** | 65 / 55 % | When it starts and stops drying |
| **Prefer airing** / **Wait for airing** | on / 30 min | Suggest airing first when the outdoor air is drier, and how long to wait |
| Tank | none | Its "tank full" sensor, for the *Tank full* alert |

## Heating

**Comfort when you're there, eco the rest of the time, and nothing wasted.**

- **Comfort or eco from a schedule** — a `schedule` helper of Home Assistant: on = comfort. Without a schedule: comfort all the time (frost protection in an annex).
- **Away** while nobody is home, or room by room (below), **frost protection** in annexes and while a window stays open.
- **Off when it's warm outside** (16 °C), and never while the air conditioner cools.
- **Anticipation**: comfort starts early enough for the room to be warm on time — Smart Comfort learns how fast each room warms up.
- **EDF Tempo**: 2 °C cooler on red days, and a little warmer in the off-peak hours before one (white days: as you set them).
- **Expensive hours** (any tariff, set once for the home in Settings → Morning briefing and tariff): comfort and eco 1.5 °C lower while the tariff is expensive.

> [!TIP]
> On a Tempo contract, set **Electricity tariff** to a sensor of the current period and colour (*HP Rouge*, *HC Bleu*…), keep `hp_rouge` in **Expensive states** for red peak hours only, and set **Tomorrow's tariff** to the sensor giving tomorrow's colour: the Schedule then knows a red day is coming.
- Works with thermostats, pilot wire radiators (by their presets), pellet stoves, and plain heaters on a smart plug.

> [!EXAMPLE]
> Your heating schedule says comfort from 06:30. Smart Comfort has learnt that the bedroom needs 40 minutes to go from 17 to 20 °C, so it starts heating at 05:50: the room is warm when you get up. At 08:30 everybody leaves: the radiators go to their away setpoint (16 °C) until someone comes home.

| Setting | Default | What it changes |
|---|---|---|
| Comfort / Eco / Frost / Away | 20 / 17 / 7 / 16 °C | The temperature of each mode |
| Schedule | none | The helper that says when it's comfort time |
| **Outside the schedule** | eco | Eco, or frost protection for a room unused then |
| **Off from (outdoors)** | 16 °C | Heating off while it's this warm outside |
| **Anticipate** | on | Start comfort early so the room is warm on time |

> [!NOTE]
> A guest room heated only when you have guests: give its heater an `input_boolean` as schedule (on when guests are here), and *frost* outside the schedule.

### When a window is open

**Frost protection when open for (min)** (**Settings → Device control → Heating → Windows and safety**, 5 minutes by default) is how long a window of the room stays open before its heating drops to frost protection. The heating resumes as soon as the window is closed. One radiator needs another delay? Set it in **Rooms → the room → the radiator → Advanced**.

> [!EXAMPLE]
> You air the bedroom for 3 minutes: the radiator carries on. You forget the window: after 5 minutes it goes to 7 °C, and back to 20 °C when you close it.

### A room that warms up slowly

A *Heating fault* alert means that a heater was on, the windows closed and the room at least 1 °C below its setpoint, without warming by 0.3 °C for **Fault after (min)** (same block, 180 minutes by default). Balanced radiators and underfloor heating can need longer: raise it for every room, or for one heater only under its *Advanced* settings. To do without the alert, turn **Heating fault** off in the **Alerts** tab.

> [!EXAMPLE]
> The underfloor heating of the living room takes 4 hours to be felt: with *Fault after* at 300 on its heater, no more alert each time it starts, and the other rooms keep 180.

### Not for a short errand

**Away after** (**Settings → Device control → Heating → Setpoints**, 0 by default) keeps the heating as usual for that long after the last person has left. Back in the meantime, nothing has changed. The vacation entity and a household mode you pick yourself don't wait.

> [!EXAMPLE]
> *Away after* at 45 minutes: you go to the bakery for 20 minutes, the living room stays at 20 °C. You leave for work at 08:30: it goes to 16 °C at 09:15.

### Someone is away, not everybody

Give a room its own **Persons** (Rooms → the room, under its name): its heating goes to the away setpoint as soon as none of them is home, while the other rooms carry on. The room's air conditioner follows too, when its program has an **Away** level. A person whose location is unknown counts as home.

> [!EXAMPLE]
> Paul is travelling for the week. His room has *Paul* as its person: it stays at 16 °C, the rest of the home follows its schedule. When he is back, his room does too.

> [!NOTE]
> Guests at home? Turn on the **Guests** entity (**Settings → Notifications**), or pick *Guests* as the [household mode](alerts.md#household-mode): no room goes away, whoever is out.

### A heater on a smart plug

A small heater with no thermostat, plugged into a smart plug, can be added as a heater too: pick the plug's switch. Smart Comfort then acts as its thermostat. It **turns the plug off when the room reaches the setpoint** of the current mode, and **back on once the room has cooled by the hysteresis** (0.5 °C). Everything above still applies: eco outside the schedule, away, off when a window stays open or when it's warm outside.

> [!EXAMPLE]
> A plug heater in a child's bedroom, comfort at 21 °C, hysteresis 1 °C. The room reaches 21.2 °C: the plug turns off. It turns back on at 20 °C. At night, outside the schedule, it holds 17 °C (eco) the same way.

- **Hysteresis (smart plug)**: how far the room must cool before the plug turns back on. Larger: fewer on/off cycles.
- **Power sensor (smart plug)**: the plug's power reading, if it has one (W or kW). Smart Comfort then knows whether the heater really heats (above 5 W). Without it, a plug that is on counts as heating, so a *Too cold* alert stays quiet. With it, a heater switched off on its own button or unplugged no longer hides the alert.

> [!WARNING]
> Without a temperature reading, the plug stays off. When you turn the heating family off, a plug Smart Comfort had turned on is turned off: it is never left running with nobody to stop it. Discover doesn't add plugs, since it can't know what is plugged in.

> [!NOTE]
> If you turn the plug on by hand, Smart Comfort leaves it alone for an hour (setting *Manual override*), like any device you change yourself, then takes over again: it turns it off once the room reaches the setpoint, and leaves it as you set it until then.

### Central heating: a valve, a boiler or a circulator

When your radiators share one hot-water supply, Smart Comfort can drive it: pick its switch in **Settings → Device control → Central heating** (a `switch` or an `input_boolean`: a valve relay, a boiler relay, a circulator pump). It turns it **on as soon as a heater really heats**, and **off once none has for 5 minutes**, so it doesn't toggle.

"Really heats" means what the heater does, not its mode: a thermostat that reports *heating* (or *preheating*), a plug heater switched on and drawing power. A radiator kept in heat mode at its eco or frost setpoint without heating doesn't count. For a heater that doesn't report whether it heats, the room's temperature decides: it calls for heat once the room is 0.5 °C below its setpoint (the hysteresis), until it reaches it.

> [!EXAMPLE]
> At 06:00 the bedroom's thermostat starts heating for comfort: the central valve opens. At 07:30 every radiator is at its setpoint and idle: five minutes later, the valve closes. In the activity: *Central heating on · Bedroom*, then *Central heating off*.

- **Off after no demand for**: how long without demand before it's turned off (5 min).
- **Hysteresis**: for heaters that don't report whether they heat (0.5 °C).

The Overview shows it as a pill: amber with the number of rooms calling for heat while it's on. The `binary_sensor.smart_comfort_heat_demand` entity tells the demand too, with the rooms in its attributes, even without a switch to drive: use it in your own automations.

> [!NOTE]
> Switched by hand, it's left alone for an hour (*Manual override*), like any device. While you turn the heating family off, it stays as it is. Don't pick a switch that is already a heater of a room (a plug heater): it stays the room's, and isn't driven as the central heating.

## Covers

**Shutters, blinds and awnings close while the sun is on their facade and it's warm, then go back to where they were.** This is solar protection: it keeps the heat out before it gets in.

- Tell each cover which way it faces (**Facing**: south, west…), so it only closes when the sun is on its side.
- With a window open behind, it only closes partway.
- Never moved during the quiet night (except to [close for the night](#closed-at-night-open-in-the-morning), if you ask for it), a nap, or while someone is in the room (with a presence sensor).
- An optional light sensor avoids closing under a cloudy sky.
- Awnings are retracted when the wind gets strong.

> [!EXAMPLE]
> A west-facing living room, 27 °C outside. At 15:00 the sun reaches the west facade: 10 minutes later, the shutters go down. At 19:30 the sun has moved on: they go back up to where they were.

| Setting | Default | What it changes |
|---|---|---|
| **Facing** | none | The facade it's on. Empty: it closes wherever the sun is |
| **Close from (outdoors)** / **Reopen below (outdoors)** | 24 / 23 °C | The outdoor temperatures that close and reopen it |
| Position | closed | How far it goes down for the sun (e.g. 20 % to let a little light in) |
| **Position, window open** | 50 % | No lower than this with a window open behind it |

### Limits and glare

**Lowest position** and **Highest position** keep a cover within a range whatever Smart Comfort does: 20 % keeps a gap for the plants on the sill. A **glare zone** lowers a cover when a low sun dazzles a TV or a desk, even on a cool day; it is set in YAML (see the README's cover options), as a sun azimuth range, the highest elevation and a position.

> [!EXAMPLE]
> The living room TV faces a south-west window. With a glare zone `azimuth: [200, 250]`, `max_elevation: 25`, `position: 30`, the blind goes down to 30 % on winter afternoons from 15:30, and back up when the sun has gone.

### Winter mode

In winter, shutters can heat and insulate the home for free. Set **Winter mode** to *Auto* (the heating season of the seasonal targets, or a day under 12 °C) or *On*: the cover opens while the sun is on its facade, closes after sunset, and stays closed out of the sun in **Hard cold** (0 °C by default). It opens again in the morning, and never closes on an open window. Awnings have no winter mode.

> [!EXAMPLE]
> January, 3 °C outside. The south shutters open at 10:00 when the sun reaches them, and the living room gains a degree by the afternoon. At 17:15, after sunset, they close for the night; at 08:30 they open again.

### The hours they may move in

**Don't move before** and **Don't move after** (each cover, under *Advanced*, or every cover in **Settings → Device control → Covers**) leave a cover where it is outside these hours. Only the wind and the weather warnings still move it. With an end and no start, it stays put until sunrise.

> [!EXAMPLE]
> The bedroom shutter: *Don't move before* 09:00. On a hot day it closes for the sun at 09:00 at the earliest, even if the sun is on it from 08:00.

### Closed at night, open in the morning

Turn on **Close at night** for the shutters you want closed at night (each cover, under *Advanced*); the others stay open. They close at sunset, all year, even in summer when the quiet night has already started, and open in the morning: after sunrise, once the quiet night is over, and not before **Don't move before**. A shutter never closes on an open window: it waits until you close it, or stays open after midnight. With a **Don't move after** earlier than sunset, it doesn't close that evening.

> [!EXAMPLE]
> The bedroom shutter has *Close at night* and *Don't move before* 09:00; the living room's doesn't. In July the bedroom's closes at 21:50, after sunset, and opens at 09:00. The living room's stays open.

### Only closing, only opening

**Moves allowed** says which way Smart Comfort may move a cover: *Open and close* (the default), *Close only* or *Open only*. The wind and the weather warnings still move it. Awnings don't have this setting.

- **Close only**: it closes for the sun or the night, and you open it again yourself.
- **Open only**: it never closes. With **Close at night**, it opens in the morning the shutter you closed in the evening.

> [!EXAMPLE]
> The kids' shutter on *Close only*, with *Close at night*: it closes at sunset, and stays closed in the morning until you open it.

### Preventive closing

On a hot or very hot day (from the forecast, see the [morning briefing](alerts.md)), **Preventive closing** shuts a cover that many minutes before the sun reaches its facade, so the heat never gets in. It then stays closed until the sun leaves the facade, even if the morning is still cool outside. It needs **Facing**.

> [!EXAMPLE]
> Preventive closing 60 min on the west shutters: on a 33 °C day they close at about 13:00, an hour before the sun gets round.

> [!EXAMPLE]
> 40 °C is forecast and it is 19 °C at 8:00. The shutters facing east and south close ahead of the sun and stay closed, although it is far below the 24 °C of **Close from (outdoors)**.

### Sunshine from your solar panels

No light sensor? Pick your solar production sensor in **Solar production**: below **Sunny from** (1000 W) it isn't sunny enough to close for the sun.

### Weather lock

Pick weather warning entities in **Weather lock** (a binary sensor or a boolean, or a warning level like orange or red). While a warning is on, the cover goes to its **Lock position** and stays there, even if someone moves it. Without a lock position, an awning is retracted and a shutter is left where it is. Afterwards, the cover goes back to its normal behaviour.

> [!EXAMPLE]
> A hail warning: with *Lock position* 0, the shutters close to protect the windows and stay closed until the warning ends.

## Indicator lights and screens

The little lights and screens of your devices (a purifier's ring, a fan's display) are turned off during the quiet night and the naps, then back on. One you turned off yourself stays off. Discover finds them.

> [!EXAMPLE]
> The bedroom purifier's blue ring keeps you awake: it goes dark at 22:00 and lights up again at 07:00.

## One device for several rooms

A ducted air conditioner, a ventilation unit or a purifier in a hall often serves more than one room. Put it in the room where it is, and list the others in **Also serves** (its **Advanced** settings; `serves:` in YAML). Smart Comfort sends it one command, for the room that needs it most: the warmest for an air conditioner or a fan, the most humid for a dehumidifier, the polluted one for a purifier. The windows that stop it are those of its own room, and the alerts of the rooms it serves count as handled while it works for them.

> [!EXAMPLE]
> The ducted unit sits in the living room and also serves the bedroom and the office. At 16:00 the living room is at 23 °C but the office at 26 °C: the unit cools, for the office. No "too hot" alert for the office while it does.
>
> ```yaml
> climate:
>   entity_id: climate.ducted
>   serves: [Bedroom, Office]
> ```

## A rest after a long run

Some devices shouldn't run for hours on end (a portable air conditioner that overheats, a dehumidifier with a small compressor). Set **Longest run (min)** and **Rest (min)** on an air conditioner, a fan or a dehumidifier: after running that long in a row on Smart Comfort's command, it's turned off for its rest, then what the room needs applies again. 0 (the default) means no limit. Set it in **Settings → Device control** for a whole family, or on one device.

> [!EXAMPLE]
> The bedroom's portable air conditioner with *Longest run* 120 and *Rest* 15: it cools from 14:00, rests from 16:00 to 16:15, then cools again if the room is still warm. The Activity tab shows "Off: resting after its longest run".

## Pause or boost for a while

Two actions take a device off Smart Comfort's hands for a while, then give it back. The quickest way is the mini card: the button on an alert, or its **Devices** menu (see [Dashboard cards](cards.md)). You can also call them from a script, an automation, a dashboard button or **Developer tools → Actions**.

- **`smart_comfort.pause_control`** leaves the devices alone, whatever the rooms need: nothing is sent to them until the pause is over (60 minutes by default).
- **`smart_comfort.boost`** runs the devices at full effect: the air conditioner cools (or heats, for one that also heats, during the heating season), a fan or a purifier goes to its window boost, a dehumidifier dries, a heater goes to comfort. When it's over, Smart Comfort applies what the room needs again — and turns the device back to rest if the room needs nothing. Covers have no boost, and a family you switched off isn't boosted.
- **`smart_comfort.resume_control`** ends the pauses and boosts now.

Give them `rooms`, `devices` or `families` (`climate`, `fans`, `purifiers`, `dehumidifiers`, `heating`, `covers`); without any, every room. Pauses and boosts survive a restart, and the room's comfort sensor shows them (`paused_until`, `boost_until`). A boost's commands are listed in the **Activity** tab; a pause sends nothing, so it isn't. With the device control off, there's no boost, and one already running still ends on time.

> [!EXAMPLE]
> Guests arrive in 45 minutes: boost the living room's air conditioner and fans for 45 minutes. When they ring, the room is cool; if it's still warm afterwards, the air conditioner keeps cooling for the room, else it turns off.
>
> ```yaml
> action: smart_comfort.boost
> data:
>   rooms: [Living room]
>   families: [climate, fans]
>   duration: 45
> ```

> [!TIP]
> A pause is the clean way to keep Smart Comfort off a device during a party, a repair or a film night, without touching its settings: `smart_comfort.pause_control` with `devices: [fan.bedroom]` and a `duration`.

## Back to normal at a set time

**Back to normal at** puts a device back to its normal state at a given time, even after a change by hand.

> [!EXAMPLE]
> During the day, the kids play with the bedroom purifier's buttons. With *Back to normal at 20:40*, it's back to Auto every evening before bedtime, whatever was done during the day.
