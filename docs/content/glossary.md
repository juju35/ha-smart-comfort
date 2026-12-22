---
title: Glossary
order: 10
icon: mdiAlphabeticalVariant
subtitle: The words of this manual and of the panel, in one sentence each.
---

> [!SUMMARY]
> Smart Comfort uses a few words of its own. Here they are in plain English, with an example each time.

## Rooms and places

| Word | Meaning | Example |
|---|---|---|
| **Room** | A Home Assistant area that Smart Comfort follows, with its sensors, windows, devices and lights. | The Living room, with its thermometer, its window sensor and its air conditioner |
| **Living space** | A room where people live: every alert applies, and it counts in the home's comfort score. | The bedroom, the kitchen, the office |
| **Bedroom, bathroom** | Living spaces with their own seasonal targets (see Seasonal targets). | The bedroom warns below 16 °C in winter, the bathroom below 22 °C |
| **Seasonal targets** | Too cold / too hot by season and room type, after the ADEME's guidance; off by default, in the **Alerts** tab. | 19 °C in the living room while heating, 18 °C in mid-season |
| **Annex** | A room you don't live in (cellar, garage, workshop, attic): only frost and mould are watched, and it stays out of the comfort score. | The garage warns you below 5 °C, so the pipes don't freeze |
| **Outdoor place** | A garden, terrace or balcony with its own sensors. Its readings decide the window advice. | The terrace, with its thermometer: when it's cooler there than inside, you're told to open the windows |
| **Main facade** | The side a room's main windows face; tells when the sun is on them. | The living room faces south: the **Climate** tab shows what the sun brings it |
| **Dew point** | The temperature at which the damp of the air turns into water. A wall colder than that gets wet. | 21 °C and 71 % in the bathroom: water settles on anything below 15.7 °C |
| **Discover** | The button that finds your rooms, sensors and devices from your areas. Running it again only adds what's new. | You add a CO₂ sensor to the office: run Discover again and it's added to the room, nothing else changes |

## Alerts

| Word | Meaning | Example |
|---|---|---|
| **Alert** | A comfort problem in a room: too hot, stale air, too humid, a window to close… | "Bedroom: too hot, 27.4 °C" |
| **Threshold** | The value from which there is a problem. | "too hot" from 27 °C |
| **Severity** | How urgent an alert is: **info** (silent), **warning** (with sound) or **critical** (breaks through silent mode, even at night). | "Tank full" as info, "too cold" in the cellar as critical |
| **Delay** | How long the problem must last before it counts, so a short peak doesn't bother you. | 15 minutes for "too hot": opening the oven for a minute won't trigger it |
| **Hysteresis** | How far back past the threshold the value must go for the alert to end, so it doesn't start and stop all the time. | "too hot" starts above 27 °C and ends below 26.5 °C |
| **Escalation step** | How much worse it must get to be notified again. 0: never. | Notified at 27.2 °C, then again only at 28.2 °C |
| **Digest window** | A few minutes (5 by default) Smart Comfort waits after a first alert, to send everything in one notification instead of several. | The bedroom gets too hot at 14:00, the office's CO₂ climbs at 14:02: at 14:05, one notification lists both |
| **Reminder** | Notify again a problem that is still going on after this many minutes. Off by default. | Set to 120: a room still too hot is notified again every 2 hours |
| **Snooze** | No notification for these problems for 4 hours. | You're cooking with the window shut on purpose: snooze the CO₂ alert |
| **Got it** | You know about it: no more reminders or escalations for these problems until they end. | The cellar is damp and you know it: tap Got it, no more reminders until it's dry |
| **Comfort score** | 100 % when everything is fine in a room, lower with each problem. The home's score is half the average of its living spaces, half the worst one. | The living room at 100 %, the bedroom at 80 % because it's a bit warm |

## Time windows

| Word | Meaning | Example |
|---|---|---|
| **Quiet hours** | Hours when only critical alerts are sent (e.g. 22:30 – 08:00). | No "open the windows" at 06:00, but a critical "too cold" in the cellar still goes out |
| **Quiet night** | Hours when devices run quieter and lights are at their night level (22:00 – 07:00 by default). | The air conditioner switches to its silent mode at 22:00 |
| **Quiet morning** | In bedrooms, lights stay dimmer after the night (until 09:30). | The bedroom light comes on at 40 % at 08:00 |
| **Nap** | A time slot when a room's lights go dim, its devices quiet down and its shutters don't move. | 13:30 – 15:30 at weekends in the kids' bedroom |
| **Window boost** | Hours when fans and purifiers run at full speed while a window is open (09:00 – 21:00). | You open the window at 10:00: the fan goes to full speed until you close it |

## Devices

| Word | Meaning | Example |
|---|---|---|
| **Device control** | Smart Comfort driving your devices. One switch for everything, and one per family (air conditioners, fans, purifiers, dehumidifiers, heating, covers). | Away for a week? Turn the air conditioners off, keep the dehumidifiers |
| **Manual override** | How long a device you changed by hand is left alone (60 minutes). | You turn the fan off at 15:00; Smart Comfort won't touch it before 16:00 |
| **Handled** | A problem a device is already dealing with on Smart Comfort's command: it isn't notified. | No "too hot" alert while the air conditioner cools the room |
| **Anticipation** | Heating starts early enough for the room to be warm at the start of comfort time. | Comfort from 06:30: the bedroom starts heating at 05:50 |
| **Solar protection** | Covers closed while the sun is on their facade and it's warm outside, then back to where they were. | West shutters down at 15:00 when the sun hits, back up at 19:30 |
| **Back to normal at** | A time when a device goes back to its normal state, even after a change by hand. | The purifier back to Auto at 20:40, every evening |
| **Flood guard** | An alert that keeps coming back in a room is no longer notified each time: one summary once the room settles. | CO₂ around 1,200 ppm all evening: one summary instead of six notifications |
| **Simulation** | Smart Comfort decides as usual but sends nothing; Activity shows what it would have done. | Try a new setup for an afternoon |
| **Suggestion** | A setting Smart Comfort proposes from your habits over two weeks. | An alert you never acknowledge: its threshold moved by a step |
| **Winter mode** | Covers that open for the winter sun and close for the night and the hard cold. | South shutters open at 10:00, closed after sunset |
| **Glare zone** | Where a low sun dazzles: the cover goes down that far while the sun is there. | The TV blind at 30 % on winter afternoons |
| **Weather lock** | A weather warning that moves the covers to a safe position and holds them there. | Shutters closed during a hail warning |
| **Airing advice** | What to do with a room's windows now: open, keep open, close or keep closed, and why. | *Open the windows*: the CO₂ is at 1300 ppm |
| **Air changes an hour** | How many times an hour an open window renews the room's air, measured from how fast the CO₂ drops. | 3.1 air changes an hour: the office aired in about 15 minutes |
| **Shared device** | A device that serves several rooms (*Also serves*): it runs for the one that needs it most. | A ducted unit cooling for the warmest of three rooms |
| **Longest run** | How long a device may run in a row before Smart Comfort gives it a rest. | 120 minutes, then 15 minutes off |
| **Household alert** | One alert for the living spaces too hot (or too cold) at the same time. | *Heat wave at home*: living room, office and bedroom |
| **Morning briefing** | One quiet notification each morning: the day's type from the forecast and its gestures. | *Hot day · 31 °C*: air now, the shutters follow the sun |
| **Pre-cooling** | On a hot day, the air conditioners start a little sooner. | Cooling from 22 °C instead of 23 °C |
| **Household mode** | Who is home: Auto, Home, Away, Vacation or Guests. | On vacation, only critical alerts reach your phone |
| **Persons** (of a room) | Whose room it is: its heating goes away with them. | Paul travels: only his room goes to 16 °C |
