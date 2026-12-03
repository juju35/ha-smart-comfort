---
title: Alerts and notifications
order: 4
icon: mdiBellRingOutline
subtitle: How Smart Comfort decides when to notify you, and how to tune it.
---

## The life of an alert

Take a bedroom whose "too hot" threshold is 27 °C:

1. **14:00** — the bedroom reaches 27.2 °C. The alert is *pending*: it waits for the condition to last (15 minutes by default) so a short peak doesn't bother you.
2. **14:15** — still above 27 °C: the alert becomes *active*. Smart Comfort waits 5 more minutes (the *digest window*) in case other problems come up, then, at 14:20, sends **one** notification listing everything that's wrong.
3. **Through the afternoon** — the bedroom stays between 27 and 28 °C. Nothing more is sent.
4. **16:30** — it reaches 28.3 °C, a full degree worse (the *escalation step*): a new notification replaces the previous one on your phone.
5. **19:00** — the room cools down. The alert ends only once the temperature is back below 26.5 °C (the threshold minus the *hysteresis*), so it doesn't flicker around 27 °C. When no notified problem is left, the notification is **removed from your phone**.

That's the whole idea: **one problem, one notification**, again only if it gets worse.

## The alerts

| Alert | In plain words |
|---|---|
| Too hot / Too cold | The room is above / below its threshold |
| Open the windows | It's warmer inside than outside: airing would cool the room |
| Close the windows | A window is open while it's hotter outside |
| Window open in the cold | A window has been open a while and it's cold outside (off by default) |
| High CO₂ | The air is stale: time to air the room |
| Polluted air | Fine particles or air quality index too high |
| High humidity | Above 70 % by default |
| Condensation risk | The coldest wall is close to the dew point: risk of mould |
| Open the windows (drier outside) | The outdoor air would dry a damp room |
| Tank full | A dehumidifier needs emptying |
| Heating fault | A heater heats but the room doesn't warm up |
| Low pellets | A pellet stove is running low |
| Noisy room | The sound level is too high |
| Close the windows (noisy / poor air outside) | A window is open while it's noisy or polluted outside |

Each alert has a **severity**:

| Severity | On your phone |
|---|---|
| **Info** | Silent notification |
| **Warning** | Normal notification with sound |
| **Critical** | Breaks through silent mode and Focus, sent immediately, even during quiet hours |

## On your phone

Each notification lists every current problem and offers two buttons:

- **Snooze 4 h** — no notification for these problems for 4 hours.
- **Got it** — you know; no reminder or escalation for these problems until they end.

The **Overview** of the panel offers the same buttons.

## When Smart Comfort stays quiet

- **Quiet hours** — only critical alerts are sent; the others wait for the end, and are dropped if the problem ended meanwhile.
- **Nobody home** (with the `presence` option) — same rule.
- **A device is already handling it** — a room being cooled by the air conditioner Smart Comfort turned on doesn't get a "too hot" alert. Same for a purifier boosted for polluted air, a dehumidifier drying, a heater heating.
- **After a restart** — nothing is sent for 10 minutes, and alerts already notified before the restart aren't sent again.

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

## The comfort score

Each room has a score from 0 to 100 %: 100 when everything is fine, lowered by each problem according to its severity. The home's score (in the top bar) is the average of the living spaces. Its history tells you how comfortable a room was over a day or a week.

## The alert calendar

Every alert is recorded as an event of the **Comfort alerts** calendar, from start to end, with its worst value. Open the Calendar of Home Assistant to see when each room was too hot, too humid or noisy over the past 90 days.
