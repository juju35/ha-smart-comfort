---
title: Getting started
order: 2
icon: mdiRocketLaunchOutline
subtitle: Install Smart Comfort, discover your rooms and receive your first notification.
---

> [!SUMMARY]
> Six steps, about ten minutes: install, add the integration, let **Discover** find your rooms, check them, choose your phone, save. No YAML.

## Before you begin

You need:

- **Home Assistant 2024.12** or newer
- **Areas** for your rooms (Settings → Areas, labels & zones), with your sensors and devices assigned to them — this is how Smart Comfort finds them
- At least a **temperature sensor** in the rooms you want to follow
- The **Home Assistant Companion app** on your phone, for the notification buttons (Snooze, Got it) and for notifications that clear themselves

Helpful but optional: door and window sensors, an outdoor temperature sensor (or a weather entity), humidity, CO₂, volatile organic compounds (TVOC) and formaldehyde sensors.

> [!TIP]
> If your devices aren't in areas yet, take a minute to assign them first: Discover will then do almost all the work.

> [!NOTE]
> This guide gives temperatures in °C. With Home Assistant set to °F (Settings → System → General), Smart Comfort shows and takes °F everywhere in its panel, cards and notifications.

## 1. Install

[![Add to the Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-smart-comfort&category=integration)

Click the button, then **Install**, and **restart Home Assistant**.

Without the button: **Settings → Marketplace → Add from link**, add `https://github.com/juju35/ha-smart-comfort` as an **Integration**, open **Smart Comfort**, click **Install**, then restart.

## 2. Add the integration

[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=smart_comfort)

Or **Settings → Devices & services → Add integration → Smart Comfort**. A **Smart Comfort** item appears in the sidebar (for administrators).

## 3. Discover your rooms

Open **Smart Comfort** in the sidebar. As nothing is set up yet, the Overview offers **Discover**: click it.

![Discover offered on the first visit](shot:panel-start|700)

Discover creates a room for each area that has something to follow, and fills it in: sensors, windows and doors, devices, lights. Garden, terrace or balcony areas become **outdoor places**. Cellars, garages and workshops are marked as **annexes** (they only watch for frost and mould).

> [!EXAMPLE]
> Your home has the areas *Living room*, *Bedroom*, *Bathroom*, *Garage* and *Garden*. Discover proposes:
>
> - **Living room** — its temperature and CO₂ sensors, the window sensor, the air conditioner and the ceiling light
> - **Bedroom** — its temperature sensor, the window, the purifier, the bedside lamp, and a *quiet morning* (dimmer lights after the night)
> - **Bathroom** — its humidity sensor and the extractor fan
> - **Garage** — as an **annex**: only frost and mould are watched
> - **Garden** — as an **outdoor place**, with its temperature sensor
>
> A hallway with only a door sensor is left out: there is nothing to follow in it.

Nothing is saved yet: you land on the **Rooms** tab to check the result.

## 4. Check the rooms

![Rooms found by Discover](shot:panel-discover|700)

For each room, have a quick look:

- **Sensors** — is it the right temperature sensor? (Discover prefers a weather station over a device's built-in sensor.)
- **Windows and doors** — are the right ones listed?
- **Devices** — do you want Smart Comfort to drive them? Remove those you'd rather keep manual.
- **Type** — living space, bedroom, bathroom or annex (bedrooms and bathrooms are living spaces, with their own seasonal targets).

A room you don't care about can be removed with its bin. You can run Discover again later: it only adds what's new and keeps your changes.

## 5. Choose where notifications go

In **Settings → Notifications**, pick your phone (`notify.mobile_app_…`) or a notify group to reach several phones.

While you're there, consider:

- **Quiet hours** (e.g. 22:30 – 08:00): only critical alerts at night
- **Presence** (e.g. `zone.home`): no non-critical alerts while nobody is home
- **Vacation** (e.g. `input_boolean.vacation`): the household mode switches to *Vacation* while it is on
- **Guests** (e.g. `input_boolean.guests`): while it is on, the heating stays on and alerts are sent as at home, even with all of you out

## 6. Save and test

Click **Save**. The integration reloads with your configuration.

To check that notifications reach you, press **Notify now** in the top bar: you receive a summary of the current problems. If there are none, nothing is sent — that's good news.

## What's next

- Let it run for a day, then look at the [Activity tab](panel.md#activity) to see what Smart Comfort did and why.
- Too many or too few notifications? See [Alerts and notifications](alerts.md#common-adjustments).
- Add a [card to your dashboard](cards.md).

> [!NOTE]
> Smart Comfort waits 10 minutes after each Home Assistant restart before sending anything, and an alert only starts once its condition has lasted for a while (15 minutes for "too hot", for example). Don't expect a notification the second you save.
