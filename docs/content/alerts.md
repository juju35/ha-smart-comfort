---
title: Alerts and notifications
order: 4
icon: mdiBellRingOutline
subtitle: How Smart Comfort decides when to notify you, and how to tune it.
---

> [!SUMMARY]
> An alert starts when a problem **lasts** (not at the first peak), you get **one** notification for it, a new one only if it gets **clearly worse**, and the notification **disappears by itself** once everything is back to normal. Each alert can be tuned: its temperature (or level), how urgent it is, how long to wait.

## The life of an alert

Take a bedroom whose "too hot" threshold is 27 °C:

1. **14:00** — the bedroom reaches 27.2 °C. The alert is *pending*: it waits for the condition to last (15 minutes by default) so a short peak doesn't bother you.
2. **14:15** — still above 27 °C: the alert becomes *active*. Smart Comfort waits 5 more minutes (the *digest window*) in case other problems come up, then, at 14:20, sends **one** notification listing everything that's wrong.
3. **Through the afternoon** — the bedroom stays between 27 and 28 °C. Nothing more is sent.
4. **16:30** — it reaches 28.3 °C, a full degree worse (the *escalation step*): a new notification replaces the previous one on your phone.
5. **19:00** — the room cools down. The alert ends only once the temperature is back below 26.5 °C (the threshold minus the *hysteresis*), so it doesn't flicker around 27 °C. When no notified problem is left, the notification is **removed from your phone**.

That's the whole idea: **one problem, one notification**, again only if it gets worse.

> [!TIP]
> The words in italics — *delay*, *digest window*, *escalation step*, *hysteresis* — are the settings you'll find under **Advanced** in each alert. The [glossary](glossary.md) explains each of them in one sentence.

## The alerts

| Alert | In plain words | Example (default values) |
|---|---|---|
| Too hot / Too cold | The room is above / below its temperature | The bedroom stays above 27 °C, or below 17 °C |
| Open the windows | It's warmer inside than outside: airing would cool the room | 25 °C inside, 21 °C outside, windows closed |
| Close the windows | A window is open while it's hotter outside | A window open, 30 °C outside, 26 °C inside |
| Window open in the cold | A window has been open a while and it's cold outside — off by default | The kitchen window open for 20 minutes at 5 °C outside |
| Window can be closed | You opened a window to air out the CO₂, it's back to normal and it's cold outside: you can close it | The office aired from 1400 ppm, back to 780 ppm at 9 °C outside |
| High CO₂ | The air is stale: time to air the room | The office above 1200 ppm after a long meeting |
| High TVOC | Volatile organic compounds in the air: paint, glue, new furniture, cleaning | The office above 1000 µg/m³ after painting |
| High formaldehyde | Formaldehyde in the air, from new furniture, paint or smoke | A bedroom above 100 µg/m³ with new furniture |
| Polluted air | Fine particles or air quality index too high | PM2.5 above 25 µg/m³ while cooking |
| High humidity | The air is too damp | The bathroom above 70 % |
| Condensation risk | The coldest wall is close to the dew point: risk of mould | A bedroom in winter, damp, with cold outer walls |
| Open the windows (drier outside) | The outdoor air would dry a damp room | A damp laundry room on a dry, sunny day |
| Tank full | A dehumidifier needs emptying | Its tank sensor turns on |
| Heating fault | A heater heats but the room doesn't warm up | The radiator heats for 90 minutes, the room stays cold |
| Low pellets | A pellet stove is running low | Its pellet level below 20 % |
| Noisy room | The sound level is too high | The living room above 60 dB |
| Close the windows (noisy / poor air outside) | A window is open while it's noisy or polluted outside | Roadworks in the street, the bedroom window open |

Each alert has a **severity**:

| Severity | On your phone |
|---|---|
| **Info** | Silent notification |
| **Warning** | Normal notification with sound |
| **Critical** | Breaks through silent mode and Focus, sent immediately, even during quiet hours |

The severity is also the alert's **priority**: the panel and the cards list the critical ones first, then the warnings, then the info alerts.

## Reminders until you acknowledge

A critical alert is reminded until you tap **Got it**: 15 minutes after the notification, then 30 minutes later, then every 60 minutes. Change the steps in **Settings → Notifications → Critical reminders** (`15, 30, 60`; the last one repeats), or empty the field to keep only the general **Reminder**.

> [!EXAMPLE]
> A leak sensor under the washing machine is critical. You miss the first notification: it comes back at 15 min, 45 min, 1 h 45, then every hour, until you tap **Got it** or the floor is dry.

## Flood guard

When an alert keeps coming back in one room (CO₂ around its threshold while someone comes and goes, a door that opens and closes), Smart Comfort stops notifying it after **5 alerts in 30 minutes**. The room's new alerts stay in the panel, marked *quiet: flood guard*, and **one summary** goes out once the room settles (at the latest 2 hours later): "Bedroom: 6 alerts in 40 min". Only the kinds of alert that made the room restless stay quiet: another kind that starts meanwhile (a heating fault while the CO₂ comes and goes) is notified as usual. Change the limit in **Settings → Notifications → Flood guard**, or set it to 0 to turn it off.

## Household alerts

When at least **3 living spaces** are too hot (or too cold) at the same time, you get **one** alert, *Heat wave at home* (or *Cold spell at home*), listing the rooms and their temperatures, instead of one alert per room. Annexes don't count. Change the number in **Settings → Notifications → Household alerts: rooms**, or set it to 0 to keep the rooms' own alerts.

> [!EXAMPLE]
> A hot July afternoon: the living room is at 28.4 °C, the office at 27.6 °C and the bedroom at 29.1 °C. Your phone shows a single *Heat wave at home* notification with the three rooms, worst first.

## Airing: when to open, when to close

Each room with windows gets an **airing** sensor (`sensor.smart_comfort_<room>_airing`) that tells you what to do now: *Open the windows*, *Keep the windows open*, *Close the windows* or *Keep the windows closed*, and why (`reason`):

- **open** for stale air (CO₂ above 800 ppm), for a damp room when the outdoor air is drier, or to cool a warm room when it's cooler outside — a summer evening included;
- **close** when it's hotter outside, when the outdoor air is much more humid, or when it's cold (15 °C or less) and nothing calls for airing anymore.

A need wins over a cost: in winter, a short airing still clears the CO₂, then the sensor says to close.

While a window is open, its attributes show how well it airs the room: `drop` (ppm a minute), `ach` (air changes an hour) and `eta` (minutes left to 800 ppm). Once the CO₂ is back to 800 ppm and it's cold outside, the **Window can be closed** alert tells you once; it ends as soon as you close the window. Change its target and its cold limit in the **Alerts** tab (*Window can be closed*: threshold and *max outdoor*).

> [!EXAMPLE]
> January, 6 °C outside, the office at 1400 ppm after a meeting: the airing sensor says *Open the windows* (CO₂). You open; ten minutes later the CO₂ is at 780 ppm and you get *Office* — "CO₂ back to 780 ppm (6.0 air changes an hour), 6.0 °C outside — you can close Office window".

> [!TIP]
> The sensor is a plain entity: show it on a dashboard, or use it in an automation (a light that turns green when it's time to open).

## On your phone

Each notification lists every current problem and offers two buttons:

- **Snooze 4 h** — no notification for these problems for 4 hours.
- **Got it** — you know; no reminder or escalation for these problems until they end.

The **Overview** of the panel offers the same buttons.

## When Smart Comfort stays quiet

- **Quiet hours** — only critical alerts are sent; the others wait for the end, and are dropped if the problem ended meanwhile.
- **Away or on vacation** (the household mode, below) — same rule.
- **A device is already handling it** — a room being cooled by the air conditioner Smart Comfort turned on doesn't get a "too hot" alert. Same for a purifier boosted for polluted air, a dehumidifier drying, a heater heating.
- **After a restart** — nothing is sent for 10 minutes, and alerts already notified before the restart aren't sent again.

## Morning briefing

Set a time in **Settings → Morning briefing and tariff** (e.g. 07:00) and each morning you get one quiet notification about the day: its type from the forecast (*Cold*, *Cool*, *Mild*, *Hot*, *Very hot* day), the high, the low, how it compares with yesterday, and the gestures of the day:

- on a hot day, air the rooms now and close them before it gets as warm outside as inside;
- the shutters follow the sun, the air conditioners pre-cool (done for you);
- open the windows in the evening once it's 2 °C cooler outside than inside;
- the expensive hours of your tariff, and how much lower the heating goes.

**Briefing detail**: *Summary* (the day only), *Normal* (with the gestures) or *Detailed* (each room's temperature too). The forecast comes from a weather entity (**Forecast**; the first weather entity of the outdoor temperature by default), and the day types from **Day types** (`7, 15, 24, 30`: under 7 °C cold… 30 °C and more very hot). The **Today** card of the Overview shows the same, and `smart_comfort.send_briefing` sends it at any time. When its time falls in the quiet hours, it goes out as they end (2 hours later at the latest); away or on vacation (household mode), none is sent.

> [!EXAMPLE]
> 07:00: *Very hot day · 31 °C* — "4 °C warmer than yesterday · low 18 °C · tomorrow 33 °C. 10:00 Air the rooms now, close them before 10:00. Pre-cooling: Living room. 19:00 Open the windows to cool the home for the night."

## Household mode

The **Household mode** pill of the Overview (and `select.smart_comfort_household_mode`) tells Smart Comfort who is home:

| Mode | What changes |
|---|---|
| **Auto** (default) | *Guests* while the `guests` entity is on, *Vacation* while the `vacation` entity is on, *Away* while nobody is home (`presence`), *Home* otherwise. The pill shows the mode in force, e.g. *Auto · Away* |
| **Home** | Everything as usual |
| **Away** / **Vacation** | Only critical alerts are sent; the heating goes to its away setpoint |
| **Guests** | Too hot and too cold come 1 °C sooner (the **Guest margin**), so the guest room is comfortable; no room's heating goes away, and every alert is sent as at home, even with all of you out |

Choose a mode to force it (it stays across restarts); choose **Auto** to go back to the automatic one. The vacation entity (a boolean, a calendar with your holidays, a schedule) is set in **Settings → Notifications → Vacation**, the guests one just below (**Guests**).

> [!EXAMPLE]
> You go out for the evening and leave your guests at home. `input_boolean.guests` is on: the household mode reads *Auto · Guests* and the heating stays on, although every person of the household is away.

## Common adjustments

### "I still get too many notifications"

- Raise the threshold of the noisy alert, globally (**Alerts** tab) or for one room (room → **Alerts** → Customize an alert).
- Lower its severity to **Info**: it still appears in the notification, but silently.
- Increase its **delay** (Advanced): the condition must last longer before it counts.
- Increase its **escalation** step, or set it to 0 so a worsening doesn't notify again.
- Turn off an alert you don't care about (e.g. *Open the windows* in a room you never air).

### "I want a reminder if nothing changes"

Set a **reminder** in **Settings → Notifications** (in minutes): a problem still going on is notified again after that time. It's off by default.

### "This one must never be missed"

Set its severity to **Critical**. For example, "close the windows" during a heatwave, or "too cold" in a cellar with water pipes.

### "The bedroom is warmer, and that's fine"

Customise the alert for that room only: room → **Alerts** → **Customize an alert** → Too hot → 28 °C. The other rooms keep the default.

### "My cellar keeps complaining"

Set its **Type** to **Annex**: it then only watches frost and mould, and stays out of the home's comfort score.

### "I want thresholds that follow the season"

Turn on **Seasonal targets (ADEME)** in the **Alerts** tab. Too cold and too hot then follow the season and the room's **Type** (living space, bedroom, bathroom, annex), after the ADEME's guidance:

| Room type | Too cold — heating season | Too cold — mid-season | Too hot |
|---|---|---|---|
| Living space | < 19 °C | < 18 °C | > 26 °C |
| Bedroom | < 16 °C | < 16 °C | > 26 °C |
| Bathroom | < 22 °C | < 20 °C | > 27 °C |
| Annex | < 5 °C | — | — |

The heating season runs from October 15 to April 15 (change the dates under the switch). Every value of the table can be changed; an empty cell keeps the alert's own threshold. A threshold you set on a room still wins.

> [!EXAMPLE]
> The bedroom's type is **Bedroom**: in January it warns below 16 °C, not 19 °C. The bathroom is heated to eco while nobody is in: the 22 °C target follows its lower setpoint, so an empty bathroom is no alert.

> [!NOTE]
> It's off by default: nothing changes until you turn it on. Set each room's **Type** in the **Rooms** tab first.

## The comfort score

Each room has a score from 0 to 100 %: 100 when everything is fine. A heated room below its setpoint or a humidity outside 40–60 % takes a few points off; then each problem keeps a share of the score according to its severity — 81 % for an *info*, 56 % for a *warning*, 25 % for a *critical* one. So a room only drops to 0 when nothing goes.

The home's score (in the top bar and the **Overview**) is **half the average of its living spaces, half the worst one**, annexes aside: a big home is not marked lower than a studio for the same problems, and a room in a bad way is not lost among the rooms that are fine. A critical alert turns the ring red, even when the score stays high. The Overview lists the alerts by the points the home would win back. Each room's history tells you how comfortable it was over a day or a week.

> [!EXAMPLE]
> Four living spaces: the living room is too hot (a warning, 56) and the three others are fine (100). The average is 89, the worst 56: the home reads 73, and the living room's alert shows **+28 pts**. Two warnings in the same room give it 31 (56 % of 56).

## The alert calendar

Every alert is recorded as an event of the **Comfort alerts** calendar, from start to end, with its worst value. Open the Calendar of Home Assistant to see when each room was too hot, too humid or noisy over the past 90 days.
