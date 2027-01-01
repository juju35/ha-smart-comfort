# Changelog

## 4.22.0 - 2027-01-01

### Features
- **`animations: false`**: stops everything that moves in one card, its animations and its transitions, and keeps its states and its buttons. In YAML and in the visual editor, for the three cards. Nothing changes without it, and the reduced motion setting of the system still stops them everywhere.

## 4.21.3 - 2026-12-30

### Fixes
- The panel and the cards no longer stay in English on a page that has loaded many files: they find their language file from their own address, instead of looking for it in a list the browser stops filling at 250.

## 4.21.2 - 2026-12-30

### Performance
- The JavaScript files of the release are minified: they are about a quarter smaller, so dashboards download and read them faster.
- **Lighter panel**: it loads only the language shown, instead of carrying the 22 of them: about half less to download. On a slow connection, its first opening may show English for an instant.

## 4.21.1 - 2026-12-30

### Fixes
- **Activity**: a device or a light changed by hand has one line per pause, not one per change. A light that follows a screen (Ambilight) moves without end: it filled the list and the **by hand** figure

## 4.21.0 - 2026-12-30

### Features
- **Activity, Rooms, Outdoors, Alerts and Schedule** open with a header that says something, instead of a card with the name of the tab alone: today's figures, how many rooms to watch, the outdoor readings, the alerts under way with the household mode, the quiet window under way
- **Rooms**: the list shows each reading at the right and its alerts under the name. The sheet of a room starts with its alerts, its actions and its readings, the one an alert is about in its colour. Its name, type, area, persons and main facade moved to a sub-tab of their own, **Details**
- **Rooms**: a line per device and per shutter, with what it does now and why; a click unfolds its settings

### Fixes
- **Activity**: the lines of the devices are aligned with the others
- **Rooms, Outdoors and Alerts**: opened directly by their address, they no longer stay without the readings and the alerts, and their header follows each new status

## 4.20.2 - 2026-12-29

### Performance
- The panel opens faster the first time after an update, away from home above all: Home Assistant now sends its files compressed, 300 KB instead of 1.1 MB. The cards too
- A new status only writes again what changed in the panel: the picture of the banner no longer starts over with each reading, and the house of **Climate** stays in place

### Fixes
- **Climate**: the page no longer scrolls up by itself when it is refreshed
- **Overview**: the device control menu no longer closes at the next reading while it is open, and the focus of the keyboard is kept

## 4.20.1 - 2026-12-29

### Fixes
- **Discover**: only the overall index of Atmo France is added to the outdoor air quality. The levels of each pollutant and pollen, and tomorrow's, were added too: the worst of them counted as the air outside now. Those already added stay in your configuration: remove them from **Outdoor air quality**.

## 4.20.0 - 2026-12-29

### Features
- **Climate tab**: a new picture for a room that is a kitchen, a dining room and a living room in one, with its fridge, its oven and its hob, a table and a sofa. A room named *Open space*, *Pièce de vie*, *Wohnküche* or *Kitchen and living* gets it by itself; for the others, it is in the choice of illustrations.

## 4.19.0 - 2026-12-29

### Features
- **Limits of each room** in the attributes of its comfort sensor (`limits`: temperature, CO₂, volatile compounds, particles, humidity, noise), as its alerts watch them: a card can show the room with the same limits as Smart Comfort. House Card 1.8.0 does.

### Fixes
- **Climate**: the apartment building loses the floors of its neighbours as soon as the bottom of the house would be out of the screen, measured on the page and again when the window changes. It went by a fixed height of window, so it stayed whole on screens where it did not fit.

## 4.18.0 - 2026-12-29

### Features
- **Climate**: the apartment building fits the screen: on a computer too low for the whole of it, it is drawn without the floors of its neighbours. The rooms keep their size, and the floors are back in a taller window.

## 4.17.0 - 2026-12-28

### Features
- **Climate tab**: the car in a garage can be yours, one of the 456 cars of the catalogue, in a factory paint or any other colour (**Settings** → **Rooms and illustrations**, under the garage). The drawing is loaded from jsDelivr only when a car is chosen; without a choice nothing changes.
- **Covers**: **Close at night**, for each shutter: closed at sunset and opened in the morning, all year (#235).
- **Covers**: **Moves allowed**, for each shutter: open and close, close only, or open only (#235).

### Fixes
- **Panel**: saving, discarding or a change made elsewhere (the YAML, another window) no longer sends the page back to its top.
- **Heating fault**: the alert waits for 3 hours without warming instead of 90 minutes, too short for balanced radiators or underfloor heating. A **Fault after** you set yourself is kept (#231).
- **Heating**: the delay before frost protection when a window is open is easier to find: the **Safety** block is now **Windows and safety**, and the setting is explained. Both delays can also be set for one heater, under its **Advanced** settings (#231, #232).

## 4.16.1 - 2026-12-28

### Fixes
- **Room illustrations**: a room moved up by its handle no longer stops at the first room it passes, and **Escape** puts it back where it was.

## 4.16.0 - 2026-12-28

### Features
- **Air conditioners**: cool on the solar surplus only (**Solar surplus**, a power sensor or an on/off entity). Cooling starts once enough has been left for a while, and stops once nothing has been left for as long (#234).
- **Air conditioners**: **Forecast high from**, to cool only on the days forecast to be hot enough (#234).
- **Heating**: **Away after**, to wait after the last departure before the away setpoint (#233).
- **Covers**: **Don't move before** and **Don't move after**, the hours each cover may move in (#235).

### Fixes
- **Covers**: a cover shut by **Preventive closing** on a hot day stays closed while the sun is on its facade. It opened again as soon as the sun got there when the morning was still cooler than **Close from (outdoors)** (#235).

## 4.15.1 - 2026-12-27

### Fixes
- **House**: the car of the garage is a new, more detailed green one.
- With the classic header (`illustration: false`), a page scrolled to its end no longer moves up when the card is drawn again.
- When a value changes, only the parts of the card that show it are written again: the picture, hover, focus and animations of the others are kept.

## 4.15.0 - 2026-12-27

### Features
- **Rooms and illustrations**: drag a room by its handle to put it elsewhere on its floor; the arrows are still there.

### Fixes
- **Rooms**: the room that was open stays open when the order changes in **Rooms and illustrations**; its neighbour took its place.

## 4.14.0 - 2026-12-27

### Features
- **Rooms and illustrations**: **House**, **Basement** or **Outdoors**, chosen on the line of each room. Only the places such a room can have are offered: a living room stays in the house, a garden outside, a garage goes anywhere; a choice made before that is not one of them is ignored. The rooms left out are at the end of the list. A room drawn as a garden, a pool, a terrace or a house front goes outside by itself. What is outdoors is drawn on the grass under the house, still watched and heated.

### Fixes
- **Climate**: the car of the garage is drawn anew, with real proportions, wheel arches and its cable plugged in the nose.

## 4.13.1 - 2026-12-27

### Fixes
- **Climate**: the bedroom has its double bed, with a table and a lamp on each side; it was drawn as a child's room. The child's room gets the bed with the bear, and its shelf of toys and its wardrobe where there is space.

## 4.13.0 - 2026-12-26

### Features
- **Climate**: every room of the house is drawn anew, by day and by night, with 28 pictures instead of 10. New: lounge, dining room, games room, home cinema, gym, baby's, teenager's and guest rooms, laundry room, corridor, workshop, attic, house front, garden, pool, terrace, balcony and conservatory.
- **House in the Climate tab**: a new house, the **juju35 house**, with its attic open under the roof. It is now the default; pick **Country house** in **Settings** → **Climate** to get the previous one back. **Cabin** is now called **Mobile home**.
- **Attic**: the area of an attic is drawn under the roof of the juju35 house, the country house and the chalet, with its label and its state, and as a room over every floor in the other houses, whatever its floor in Home Assistant.
- **Settings → Rooms and illustrations**: the picture of each room, floor by floor, with how it was recognised, and a window to pick another one (`rooms[].illustration` in YAML).
- **Basement, order, rooms left out**: for each room, whether it is drawn **in the basement**, its place on its floor with the arrows, and whether it is in the house at all; one left out stays watched (`rooms[].basement`, `rooms[].hidden` and the order of `rooms` in YAML). A cellar on no floor in Home Assistant is drawn under the ground by itself.

### Fixes
- **Climate**: a room is recognised by its name in all the languages of the panel, before its area's icon.

## 4.12.3 - 2026-12-26

### Fixes
- **The toilet has its own picture** in the house, no longer the one of a bathroom. A bathroom that also has the toilet in its name stays a bathroom.

## 4.12.2 - 2026-12-26

### Fixes
- **The whole house is at night with a dark theme**, for the six types of house: the walls, the roof, the street and the rooms are darkened with the sky, as in the House tab of System Hub. Only the sky and what is behind the house were.

## 4.12.1 - 2026-12-25

### Fixes
- **Country house**: the chimney goes down into the roof, it no longer floats above the slope, and no sky shows between the tiles and the beam.

## 4.12.0 - 2026-12-25

### Features
- **Cards**: a round button at the top right of the header opens the panel: on Overview, or on Activity for the activity card. Only the administrators see it, like the panel.

## 4.11.0 - 2026-12-24

### Features
- **Fahrenheit**: with a Home Assistant set to °F, the panel, its settings, the cards, the notifications and the briefing show and take °F, with nothing to turn on. The options stay in °C in `smart_comfort.yaml`, so existing settings are unchanged (#213).

## 4.10.4 - 2026-12-24

### Fixes
- **Panel**: the illustrated header follows a switch between the light and dark modes at once, without reloading the page.

## 4.10.3 - 2026-12-24

### Fixes
- **Rooms tab on a tablet in portrait or a phone**: the list of rooms scrolls with the page, instead of staying over the room's sheet.
- The `get_config` and `reload` actions are for administrators; automations and scripts can still run them.
- `pause_control`, `boost` and `resume_control` need the right to control the devices they act on.

## 4.10.2 - 2026-12-22

### Fixes
- **An air conditioner heating a room without a heater** no longer stops Smart Comfort: while the room was well below its setpoint, no alert and no command went out for the whole home.
- **Options menu**: saving **General** no longer removes what it doesn't show (outdoor places, annex alerts, seasonal targets, lighting, outdoor humidity, `file_watch`, `file_write`), nor **Device control** the display hours and the settings of the families set in the panel or in YAML.
- **A CO₂, VOC, formaldehyde, humidity or noise sensor gone quiet** ends its alert, as a temperature sensor does, instead of keeping it on forever.
- **Boost** of an air conditioner in `both` heats during the heating season, instead of cooling.
- **Forecast**: a passing error of the weather entity keeps the last forecast, instead of losing the day's type for half an hour.
- **Indicator lights and displays** turned off by hand stay off: only the ones Smart Comfort turned off are turned back on. Those of a device family turned off are forgotten with it.
- **`smart_comfort.yaml` not encoded in UTF-8** is reported as invalid (repair), instead of preventing the start.
- **Simulation**: a boost is marked as simulated in the activity, and ends with the simulation.
- **Time to the setpoint** also shown for a room heated by its air conditioner alone.
- **A suggestion** accepted while Smart Comfort reloads says so, instead of an unknown error.

## 4.10.1 - 2026-12-22

### Fixes
- **Climate tab**: every room is drawn in the house. A floor with more than four rooms is spread over several rows, instead of hiding the others behind « +5 ».

## 4.10.0 - 2026-12-22

### Features
- **Climate tab**: the home cut open, its rooms on Home Assistant's floors and tinted by the measure picked — heating, airing, condensation, insulation or sun. A room opens its five measures, its temperature over 24 hours and what to do about it; a table compares every room. On a phone, a list of the rooms.
- **Insulation of each room**, learnt on cold nights with the heating off and the openings closed: good, average or poor, with what the room loses an hour now.
- **Solar gain of each room**, from its new **Main facade** (`facing`) or its covers' facades.
- **Water heater** (`water_heater`): its temperature and state in the Climate tab, read only.
- **House in the Climate tab** (`house`): country house, chalet, seaside house, modern house, apartment or cabin.
- **A top bar for each tab**: the same living room, more detailed and following the state of the home, with the tab's own piece in front of it.

### Fixes
- **Overview**: the page no longer goes back to its top each time the state is updated.

## 4.9.0 - 2026-12-22

### Features
- Add **Header on phones** to Settings: Tall gives phones a 118 px header, with the scene under the title and the buttons.
- Draw the header, the tabs and the folded bar up to the edges of the screen on phones with a status bar, a camera or a status capsule, their content staying clear of it.

## 4.8.0 - 2026-12-22

### Features
- Add detail to the garden in the illustrated header.

## 4.7.0 - 2026-12-21

### Features
- **Several air conditioners in a room** ([#193](https://github.com/juju35/ha-smart-comfort/issues/193)): `climate` takes a list, each unit on its own settings and program, from the room's temperature; none cools while another one heats the room. The panel adds them one by one, as the heaters (already several per room), and **Discover** adds every unit of an area, no longer the first one only.
- **Several temperature or humidity sensors in a room**: averaged, those unavailable or gone quiet left out. One sensor or one air conditioner alone stays written as before.

### Fixes
- **Panel**: a device added to a room and left without an entity no longer blocks **Save**; it is left out.
- **YAML**: a change of the file next to a list grown in the panel (one air conditioner or sensor in the file, several in the panel) is merged item by item, instead of replacing the list.

## 4.6.0 - 2026-12-21

### Features
- **Persons of a room** ([#194](https://github.com/juju35/ha-smart-comfort/issues/194)): the new `persons` option of a room (persons, groups, trackers or booleans; **Persons** under the room's name in the panel) sends its heaters to their away setpoint while none of them is home, the other rooms as usual. Its air conditioner too, when its program has an `away` level. An unknown person counts as home; a device serving several rooms goes away only when all of them are.
- **Guests entity** ([#195](https://github.com/juju35/ha-smart-comfort/issues/195)): with the new `guests` option (a boolean, calendar, schedule or binary sensor), the household mode on Auto is *Guests* while it is on, even with everyone away or on vacation: no heating goes away, notifications and the morning briefing go out as at home, and too hot and too cold come sooner (`guest_margin`).
- The `vacation` entity is followed as soon as it changes, no longer at the next check.

## 4.5.0 - 2026-12-20

### Features
- **Air conditioners — program** ([#190](https://github.com/juju35/ha-smart-comfort/issues/190)): by time slots and by presence, cooling or heating. `mode` (`cool`, `heat` for a reversible unit, or `both`: heat in the heating season, cool the rest of the year); `schedule` (a `schedule` helper: on = comfort) and `schedule_off` (`eco` or `off`); `eco_setpoint` (27 °C: the cooling thresholds move with it), `heat_comfort` / `heat_eco` (21 / 18 °C); `away` (`eco` or `off` while nobody is home); `presence` and `vacant_after` (eco once the room has been empty 30 minutes); `max_outdoor` (no heating from 16 °C outdoors). A schedule slot's data (`temperature`, `mode`) is used while it is on. Heating starts early for the next comfort slot (learnt warm-up rate), follows the expensive hours, only backs the room's heaters up (from 1 °C below its setpoint), heats for the coldest room when it serves several, and its warm-up rate is learnt. `both` follows the heating season's dates, seasonal targets on or not. Without a program, nothing changes. In the panel: a **Program** block on the air conditioner and in **Settings → Device control → Air conditioners**; the device shows *Cooling: eco · 27 °C*, *Heating: comfort · 21 °C*.

## 4.4.0 - 2026-12-20

### Features
- **Panel — YAML**: the tab laid out like System Hub's. A band with the state (**As saved**, **To check**, **Valid**, **Not valid**) and the lines changed, **Discard**, **Check** and **Apply** (confirmed first); **Copy**, **Export** and **Import**; beside the editor, the **Plan** of the top-level keys, with each room and outdoor place by its name (a click jumps to the line) and **Before applying** (each change path by path, or each error with its path). Without `smart_comfort.yaml`, every option is one editable document too. New websocket command `smart_comfort/yaml/check`.

## 4.3.0 - 2026-12-20

### Features
- **Panel — YAML**: the whole `smart_comfort.yaml` as written, edited in the tab: **Save** checks it first (an invalid or empty file is refused with the reason, nothing written), keeps `smart_comfort.yaml.bak` and applies it at once; a file changed meanwhile is a conflict (**Load the file** or **Overwrite**). New websocket commands `smart_comfort/yaml/get` and `smart_comfort/yaml/save`. The outline of the keys is gone.
- **Panel — Settings and YAML** laid out like House Rules': no header card nor side menu, cards with a round tinted icon and a bold title, each setting on a row (label and help on the left, its value on the right), device families as folded groups, the file in a bar (path, when it changed, **Reload**).

## 4.2.1 - 2026-12-20

### Fixes
- **Panel**: the **Settings** tab comes last, after **YAML**.

## 4.2.0 - 2026-12-19

### Features
- **A stricter comfort score** (#182): each problem weighs twice as much — a room keeps 81 % of its score for an *info* problem, 56 % for a *warning*, 25 % for a *critical* one — and what is short of an alert counts double (2 points per % of humidity out of 40–60 %, at most 20; 10 points per °C below the heating setpoint, at most 30). The home's score is now half the average of the living spaces, half the worst one: it still does not depend on how many rooms the home has, and a room in a bad way is no longer lost among the rooms that are fine.

## 4.1.0 - 2026-12-19

### Features
- **A fairer comfort score** (#182): the home's score is now the average of its living spaces' scores, so it no longer depends on how many rooms the home has (a few alerts spread over a big home used to pull it close to 0). In a room, each problem keeps a share of its score by its severity (90 % for *info*, 75 % for *warning*, 50 % for *critical*) instead of taking a fixed number of points off: one alert gives the same score as before, several no longer reach 0 so fast. The ring stays red while a critical alert is under way, and **To handle first** shows the points the home's score wins back once an alert is over.

## 4.0.1 - 2026-12-19

### Fixes
- **Flood guard**: the alerts it keeps quiet no longer go out inside another room's notification, and only the kinds of alert that made the room restless are held (another kind, a critical one included, is notified as usual).
- **Critical reminders**: a notification sent for another alert no longer pushes back a critical alert's next reminder; a household alert counts a reminder only for the rooms reminded.
- **Morning briefing**: waits for the end of the quiet hours when its time falls in them; not sent away or on vacation.
- **Suggestions**: alerts from before 4.0 (acknowledgement unknown) make none; an accepted suggestion is checked like a save from the panel.
- **Panel**: a room's **Pause 1 h** / **Boost 1 h** act on the saved room, and an error shows in the panel.

## 4.0.0 - 2026-12-19

### Breaking changes
- **Critical alerts are reminded until acknowledged**: 15, 30, then every 60 minutes by default (`critical_reminders`; `[]` keeps the previous behaviour).
- **Household alerts**: three living spaces too hot (or too cold) at once are now told as one *Heat wave at home* (*Cold spell at home*) alert (`household_min_rooms`; 0 keeps one alert per room).
- **Overview — the most severe alerts first**, then the points they would win back.

### Features
- **Flood guard**: past 5 alerts in 30 minutes for one room (`flood_guard_count`, `flood_guard_minutes`), its new alerts stay quiet and one summary goes out once the room settles (at the latest after 2 hours).
- **Household mode** (`select.smart_comfort_household_mode`): Auto, Home, Away, Vacation, Guests. Auto follows the new `vacation` entity (a boolean, calendar or schedule) and `presence`; Away and Vacation send only critical alerts; Guests make too hot and too cold come sooner by `guest_margin` (1 °C). Kept across restarts; a pill of the Overview opens the five choices.
- **Morning briefing** (`briefing_time`, `briefing_detail`): each morning one quiet notification with the day's type from the forecast (`forecast`, `day_cutoffs`: cold, cool, mild, hot, very hot), its high and low, the change since yesterday and tomorrow's high, and the gestures of the day (air now and close before…, the shutters follow the sun, pre-cooling, open in the evening for night cooling, the expensive hours). `sensor.smart_comfort_today`, `smart_comfort.send_briefing`, and a **Today** card in the Overview.
- **Electricity tariff** (`tariff`, `tariff_expensive`): during the expensive hours, the heaters' comfort and eco setpoints are lower (`tariff_reduce`, 1.5 °C) and the air conditioners start later (`tariff_cool_offset`, 1 °C).
- **Pre-cooling**: on a hot day, the air conditioners start sooner (`precool_margin`, 1 °C). Smart Comfort learns each room's cooling rate as it does the heating's; the rooms' status gives the time left to the setpoint (`eta`).
- **Airing advice** (`sensor.smart_comfort_<room>_airing`, rooms with openings): open, keep open, close or keep closed, and why (CO₂, drying a damp room, cooling with cooler outdoor air — a summer night included — or hotter, much more humid or cold outdoor air). While a window is open: the CO₂ drop, the air changes an hour and the minutes left to the target.
- **You can close it now** (`can_close` alert, info): a window opened while the CO₂ was above 800 ppm, now back to it, with 15 °C or less outside — told once, with the air changes an hour; it ends when the window closes, and *window open in the cold* stays quiet meanwhile.
- **Shared devices** (`serves`): an air conditioner, fan, purifier or dehumidifier that also serves other rooms runs for the one that needs it most (warmest, most humid, polluted); those rooms' alerts count as handled while it works for them.
- **Device safety**: `max_runtime` / `rest_time` on air conditioners, fans and dehumidifiers turn them off for a rest after a long run; a command the device doesn't show after 3 minutes is sent again (`confirm_tries`, 3), then the **Devices not responding** repair lists it and the Activity tab says *No response from the device*.
- **Covers**:
  - **Winter mode** (`winter`: `off`, `auto`, `on`; `frost_below`): opened while the sun is on the facade, closed after sunset and in hard cold, opened again in the morning. Auto follows the heating season, or a day below 12 °C.
  - **Preventive closing** (`preventive`): on a hot day, closed that many minutes before the sun reaches the facade.
  - **Sunshine from solar production** (`solar`, `min_solar`), with or instead of a light sensor.
  - **Weather lock** (`lock`, `lock_position`): a weather warning moves the covers to a safe position and holds them.
  - **Limits** (`min_position`, `max_position`) and **glare zones** (`glare`, YAML) that lower a cover while a low sun dazzles.
- **Panel — the Overview in two columns**: a score ring with a bar per room group, the alerts to handle with the household mode in their header, the rooms by group with a *To watch* filter; on the right *My day* as a timeline, the devices in action with their reason and the switches (simulation included), the last notification and the suggestions. The YAML banner repeated on every tab becomes a **YAML · synced** badge in the top bar (a click reloads it).
- **Panel — Activity**: Shutters and Simulated filters, the actions and notifications of each day, and beside the list today's figures and the most active devices. **Alerts**: the alerts under way and the household mode on top, the kinds of alert as a table (threshold, priority, delay, reminders, on) for the living spaces or the annexes, and cards for the household alerts, the flood guard and what each mode sends.
- **Panel — Outdoors**: outdoors now (with the humidity and the dew point), the forecast's next five days with their type, and the covers' weather warnings (`outdoor_humidity`, `outdoor_dew_point`, `forecast`, `weather_warnings` in the panel's status). **Schedule**: the timeline grouped (quiet, air and shutters, notifications) with tonight's night cooling and the morning briefing. **Settings**: a menu of its cards. **YAML**: an outline of the top-level keys, the new ones tagged.
- **Mini card**: each alert's priority, and in the full card its reminders and *quiet: flood guard*; the day's type after the outdoor temperature; on each room tile why a device works, or the airing advice; a **Simulation** switch beside the others.
- **Panel — finishing touches**: the flood guard card lists the rooms held back (unfold one: its kinds of alert, when its summary goes out); the Schedule gets an **Energy** group (today's expensive hours, read back from the tariff's history, and hatched the likely rest of the day: yesterday's changes told with today's Tempo colour, and with **Tomorrow's tariff** — `tariff_tomorrow`, new — after the day's colour change) and a **Week** view from the forecast with each day's household mode (vacation from the `vacation` calendar), and redraws with each status; Outdoors shows the covers' light, solar and wind sensors against their thresholds and whether airing helps; a room's sheet gets its **area**, **Pause 1 h** / **Boost 1 h**, and what each device or cover does now and why. The panel's status gives `expensive_spans`, `expensive_ahead`, each forecast day's `mode`, `tariff_tomorrow`, `outdoor_sensors`, and each flood's `kinds`, `severity` and `until`; the active alerts sensor gives `suggestions`, shown in the mini card's full view.
- **Panel — Rooms**: the rooms listed by type on the left, the room's sheet on the right (name, type, readings and airing advice) with one sub-tab at a time: sensors, windows and doors, devices, shutters (now apart from the devices), lighting and naps, alerts.
- **Reason per device**: each device of the room sensors' `devices` attribute (and the Overview's unfolded tiles) has a `reason` in plain words and its `reason_code`: what it does and why, or what holds it (a change by hand, a pause, a boost, a rest, no response).
- **Simulation mode** (`switch.smart_comfort_simulation`, `simulation_minutes`: 240): decided as usual, nothing sent, the Activity lines marked *Simulated*; off by itself, then the real state applied from scratch.
- **Learned suggestions**: alerts notified 5 times or more in two weeks without being acknowledged (threshold moved by a step, advice alerts turned off in the room), an air conditioner or fan changed by hand 5 times or more (started 1 °C later). Applied or dismissed from the Overview's **Suggestions** card (`smart_comfort/suggestion`); either way gone for 30 days.
- **Panel**: a household alert on one line for its rooms; *quiet: flood guard* and *reminder N* on the alerts concerned; the new options in **Settings → Notifications**; *Command re-sends*, *Longest run* and *Rest* in **Settings → Device control**, *Also serves* on a device; the new cover settings in **Settings → Device control → Covers** and on each cover. The panel's status gives `household_mode`, `mode`, `household_alerts` and `floods`.

## 3.1.2 - 2026-12-18

### Fixes
- Document the `stale_after` silence limit exemption for HomeKit indoor PM2.5, PM10, and air quality sensors in the README.

## 3.1.1 - 2026-12-17

### Fixes
- Stable HomeKit indoor PM2.5, PM10 and air quality readings no longer trigger a silent sensor repair. Smart Comfort ignores these readings when Home Assistant marks them unknown or unavailable.

## 3.1.0 - 2026-12-14

### Features
- **Panel — a new Overview with the comfort score**, laid out like the other dashboards of the series: the home's score out of 100 with the counts of critical, to watch and info alerts and the rooms that are fine; the rooms short of an alert and the points they cost; **To handle first**, every alert with the points it would win back, **Snooze** / **Got it** and a one-hour boost of the room's device (the time left while it runs, a click ends it); the rooms in columns by type (living spaces, bedrooms, bathrooms, annexes not counted) with each group's score and a tile per room, a click unfolding its devices and lights (state, target, left alone until…) with a link to its settings; the outdoor places last. The tiles replace the room filter and the room cards. The score's colour is the top bar's.

## 3.0.0 - 2026-12-14

### Breaking changes
- **Mini card and card — the Devices button opens a menu** instead of switching the device control at once: the switch is the menu's first line (two taps instead of one). Its other lines pause or boost every device for a while (below).

### Features
- **Pause and boost the device control**: `smart_comfort.pause_control` leaves devices alone for a while (60 min by default), whatever the rooms need; `smart_comfort.boost` runs them at full effect for a while — an air conditioner cooling, a fan or a purifier at its window boost, a dehumidifier drying, a heater at comfort — then hands them back: what the room needs is applied again, and a device the room doesn't need goes back to rest. `smart_comfort.resume_control` ends both now. By `rooms`, `devices` or `families`; kept across restarts; shown on the room's comfort sensor (`paused_until`, `boost_until`). No boost for covers, nor for a family or the device control switched off (a boost running when it's switched off still ends on time); an awning is still retracted in the wind while paused.
- **Repair — entities no longer exist**: an entity named in the configuration (sensor, device, outdoor entity, central heating…) that is gone once Home Assistant has settled is listed in a repair; **Fix** removes it from the configuration (a device with its settings), from `smart_comfort.yaml` too.
- **Sensors gone quiet** (`stale_after`, 240 min, in Settings → Notifications → advanced): a room or outdoor sensor that has reported nothing for that long has its last value left out, as if unavailable — its alerts end (outdoor ones once every outdoor sensor of the kind is quiet), the devices of its room are left as they are instead of running on a frozen reading — and a repair lists it until it reports again. 0: never. The room's comfort sensor lists them (`stale_sensors`).
- **`sensor.smart_comfort_<room>_alert_since`** and **`sensor.smart_comfort_<room>_open_since`** (rooms with openings): when the room's oldest current alert started, when an opening was opened; both kept across restarts.
- **Mini card and card — pause and boost**: an alert a device of its room can work on gets a button — *Cool* (too hot: air conditioner and fans), *Heat* (too cold), *Purify* (polluted air, VOC, formaldehyde), *Dry* (humidity, condensation risk) — that boosts those devices for `hold_duration` (60 min); while they run it shows the time left, a tap ends it. No button without such a device, nor while its family is switched off. An **On hold** list shows the pauses and boosts under way (× ends one), the room tiles a *Boost* / *Paused* badge. The **Devices** button now opens a menu: the device control switch, a duration (30 min, 1 h, 2 h and `hold_duration`), **Pause all** / **Boost all** (the card's rooms when `rooms` is set); amber while something is on hold.
- **`sensor.smart_comfort_active_alerts`**: a `holds` attribute (device, name, room, family, pause or boost, until); the room comfort sensors a `families` attribute (the families a boost can run there).

## 2.10.1 - 2026-12-13

### Fixes
- **YAML tab — Copy over plain HTTP**: with Home Assistant reached by its LAN address (no HTTPS), the browser has no Clipboard API, so the **Copy** button only selected the YAML. It now copies it through a hidden text field and shows *Copied*; the YAML is still selected, to copy by hand, if the browser refuses both.

## 2.10.0 - 2026-12-13

### Features
- New icon, in the shared style of the ha-* integrations: a rounded tile in the colour of its family, a white pictogram that says what it does and a round badge for the detail (mdi:home-thermometer + mdi:fan). The sidebar entry now shows `mdi:home-thermometer` (was `smart-comfort:comfort`), the same pictogram as the icon.

## 2.9.1 - 2026-12-13

### Fixes
- **Central heating**: a thermostat that reports `hvac_action: preheating` (anticipation) now calls for heat like one that reports `heating`, so the valve or boiler opens for it too.
- **Central heating**: a switch that is also a device of a room (a heater on a smart plug) is no longer driven by both: it stays the room's, and a warning in the log says the central heating is ignored.

## 2.9.0 - 2026-12-13

### Features
- **Central heating** (#151): `control.central_heating` drives a valve, a boiler relay or a circulator (`switch` or `input_boolean`) from the heaters' demand — on while at least one heater really heats (`hvac_action: heating`; a heater without `hvac_action` while its room is `hysteresis` below its setpoint, until it reaches it; a plug heater switched on and drawing power), off once none has for `off_delay` minutes (5). A heater held in heat mode at its eco or frost setpoint without heating doesn't count. Manual override, activity entries (*Central heating on · rooms* / *off*) and a **Central heating** section in Settings → Device control, like the other devices; left as it is while the heating family or the control is off. The Overview shows a **Central heating** pill (amber with the rooms calling for heat while on), opening the switch's more-info.
- **`binary_sensor.smart_comfort_heat_demand`**: on while a room calls for heat, with the `rooms` and the `central_heating` switch as attributes, for your own automations.

## 2.8.0 - 2026-12-12

### Features
- **TVOC and formaldehyde**: a room takes a `tvoc` sensor (total volatile organic compounds) and an `hcho` sensor (formaldehyde), set in the panel's room form or in YAML and found by Discover (TVOC by device class, formaldehyde by name). Two alerts come with them, `tvoc_high` (1000 µg/m³, the German UBA's RW I) and `hcho_high` (100 µg/m³, the WHO's 30-minute guideline), both warnings, off in the annexes. Readings in ppb, ppm or mg/m³ are converted to µg/m³ first (TVOC as toluene, at 25 °C). While one of them is on, a window open in the cold is no alert, as for CO₂. The panel's overview shows both readings on the room tiles, the mini card and the panel show the alerts in µg/m³.

## 2.7.0 - 2026-12-12

### Features
- **Seasonal targets (ADEME)**, off by default (Alerts tab, or `seasonal:` in YAML): too cold / too hot follow the season and the room type, after the ADEME's guidance (19 °C in living spaces, 16 °C in bedrooms, 22 °C in a bathroom while heating, lower in mid-season; too hot above 26–27 °C). The heating season (October 15 to April 15) and every target can be changed; a threshold set on a room still wins (#147).
- New room types **Bedroom** and **Bathroom**: living spaces with their own seasonal targets.

## 2.6.6 - 2026-12-10

### Fixes
- **The cards no longer stay in English on the first opening of the app**: only English ships in the card files, every other language is fetched when a card first needs it, and the cards are redrawn once it is in. That redraw only reached the cards attached to the page, while Home Assistant builds a view's cards before attaching them (one by one in the masonry view, a cached view keeps them detached): a card drawn in English meanwhile kept English until the page was reloaded. Every card configured so far is now redrawn, attached or not; the language picked in Home Assistant's profile is fetched at start-up even when the page does not show it yet; and a language file that fails to load (a cold start, a network hiccup) is fetched again a few times, with a growing delay.
- **Buttons follow the ha-* charter**: no filled button. The panel's buttons, its room filters and the Reload the YAML link, the mini card's switches and the activity card's filters are an outline on a see-through face; the active or main one shows by an accent outline, accent icon and text. The Activity tab's kind filter reads as tabs (the active one underlined) instead of a filled pill, and the overview tiles and the mini card's rooms take the 10 px tile radius.
- Folded top bar: the tab pills and the round buttons look as in the other ha-* panels — a thin grey outline at rest, the selected tab and the active button outlined in the accent (1.5 px) with the icon in the accent, without a tinted fill.

## 2.6.5 - 2026-12-10

### Fixes
- Status pill (mini card): placed again whenever the card's width changes, even by a fraction of a pixel. The width was rounded, so a card crossing a CSS breakpoint by a quarter of a pixel kept the old placement, the title cut beside the label.

## 2.6.4 - 2026-12-10

### Fixes
- **Sidebar**: the panel's icon is checked again when Home Assistant reconnects (restart, update, connection back), as the sidebar may be rebuilt without a page reload.

## 2.6.3 - 2026-12-09

### Fixes
- The page background a theme sets behind every page (`ha-panel-background`, e.g. the ha-christmas scenery) now really shows behind the panel: Home Assistant paints the custom panel's wrapper with the page color, which hid it; the panel makes that wrapper transparent.

## 2.6.2 - 2026-12-09

### Fixes
- The panel page is transparent, so the background a theme sets behind every page (`ha-panel-background`, Home Assistant 2026.12+, e.g. the ha-christmas scenery) shows behind the panel instead of being hidden by a flat color. Unchanged with themes that set no such background.

## 2.6.1 - 2026-12-09

### Fixes
- **Sidebar**: the panel's custom icon no longer stays blank until the page is reloaded. Home Assistant drew it in its legacy mode when the sidebar came before the icon set (first load, app resumed, panel added with the page open) and never left that mode; the icon set now fixes those icons whenever the sidebar is drawn or rebuilt, and when the page comes back to the foreground.

## 2.6.0 - 2026-12-06

### Features
- Heating: a plain heater on a smart plug (a `switch` entity, no thermostat) can be added to a room's heaters (#139). Smart Comfort drives it as an on/off thermostat around the setpoint of the current mode — off once the room reaches it, back on once the room is `hysteresis` below (0.5 °C by default) — with everything the other heaters follow: schedule, eco, away, frost protection when a window stays open, off when it's warm outside or while the air conditioner cools. An optional `power` sensor (W or kW) tells whether it really heats (above 5 W): a plug that is on while its heater draws no power doesn't hide the "too cold" alert. The plug is off while the room temperature is unknown, and turned off (never left on) when the heating family is turned off.

## 2.5.4 - 2026-12-05

### Fixes
- Fans and the air conditioner no longer cool a heated room: a heater of the room in heat mode is heating, or aims at least at the device's *Off below* temperature, whoever set it (by hand, its own schedule). A winter room a little above the fan's *On from* threshold kept its fan blowing. A device cooling on Smart Comfort's command stops then; one turned on by hand is left alone. A valve kept in heat mode at a low setpoint, or a heat pump in auto / heat_cool, doesn't block cooling.
- A device changed by someone (dashboard, app, Apple Home, a voice assistant, an automation) in the minutes after Home Assistant starts is now a manual override, instead of being undone by Smart Comfort.

## 2.5.3 - 2026-12-03

### Fixes
- Documentation: a user manual (https://juju35.github.io/ha-smart-comfort/) — getting started, the panel, alerts, devices, lighting, cards, YAML and troubleshooting — linked from the integration's Documentation link in Home Assistant and from the top of the README.

## 2.5.2 - 2026-12-03

### Fixes
- README rewritten to be easier to read: grouped features, a three-step quick start (add the integration, Discover, Save), the panel tabs at a glance, and the option reference folded by topic, device control split per family.

## 2.5.1 - 2026-11-29

### Fixes
- Contrast: the panel's cards stand out from the page with a deeper soft shadow (raised cards with a thin edge in a dark theme) and their rows from the cards, as in the other ha-* panels.

## 2.5.0 - 2026-11-29

### Features
- Covers (`covers:` of a room, `cover` entities: roller shutters, blinds, curtains, awnings): **solar protection**. Closed — or set to `position` (an awning deployed) — while the sun is on their facade (`facing`, or an `azimuth` range, from `sun.sun`) above `min_elevation` and it is warm: from `close_above` outdoors (24 °C) or `room_above` in the room, held until below `open_below` (23 °C) and the room threshold minus the same gap, each change after `delay` (10 min). Never set higher than they were before (a shutter closed by hand stays closed), and back to that position when the protection ends — tried again when that command fails or can't be sent; a cover Smart Comfort didn't close is never opened, one moved by hand is left alone for `manual_override`.
- Covers: only down to `open_position` (50 %) with an opening open behind them (`openings`, else the room's; empty: they don't move then); never moved during the quiet night, a nap of the room or while their `presence` entity is on; an optional `illuminance` sensor (from `min_illuminance`, 20000 lx: real sun, not clouds); an awning retracted from `max_wind` of its `wind` sensor, until 15 min after it drops, even after a change by hand and again if deployed meanwhile.
- Air conditioners and fans wait `wait_covers` minutes (15) after the room's covers closed for the sun before starting for the heat (0: no wait). Too hot is handled while the covers are closed (or an awning out) for the sun, partly too, but by the covers alone only below the too hot threshold plus its escalation step (*No alert when handled*): a room still warming behind them is notified.
- `switch.smart_comfort_cover_control`, in the panel's *Device control* menu and the mini card's *Devices* switch: turned off, the covers it closed go back to their position before.
- Discover: the covers of the shutter, blind, curtain, shade and awning classes (no garage door, gate or door), with the outdoor illuminance sensor, the outdoor wind sensor for the awnings and the occupancy sensor of a bedroom; those of an outdoor area (a terrace's awning) in an annex room of that area.
- Panel: a cover's form (its facade from a list, or custom angles), the covers' settings in *Settings → Device control*; Activity tab, activity card and Overview: *Closed for the sun · 20 % · 31 °C outdoors*, *Back to its position*, *Retracted: wind*. Translations in all 22 languages.
- Options flow: saving the device control form keeps the `wait_covers` set in the YAML or the panel.

## 2.4.1 - 2026-11-27

### Fixes
- Tiles have the 10 px corner radius shared by the ha-* cards.

## 2.4.0 - 2026-11-27

### Features
- Heating: `schedule_off` (`eco` or `frost`), the mode outside the schedule's slots — a room unused then at frost protection, or a guest room heated only while its `input_boolean` is on. Anticipation starts comfort early from frost protection too.
- Presence: several entities (nobody home when none of them says so), and calendars — a Google calendar of absences or holidays means away while one of its events is on (only critical alerts, the heaters at their away setpoint).

## 2.3.1 - 2026-11-27

### Fixes
- Panel and options: each entity picker lists only the entities that fit — sensors by their device class (an air quality index also in words or from an air quality service such as Atmo France), outdoor temperature sensors and weather entities, door / window / opening sensors, presence entities, `schedule` and `input_boolean` helpers for the schedules and naps, enum sensors for the EDF Tempo colours, `problem` sensors for a dehumidifier's tank, dehumidifiers by their device class (or a plug). Another entity still goes in the YAML.

## 2.3.0 - 2026-11-26

### Features
- Dehumidifiers (`dehumidifiers:` of a room, `humidifier` or `switch` entities): dry from `on_above` (65 %) to `off_below` (55 %), or while a condensation risk is under way; their `mode` / `target_humidity`, a quiet `night_mode` or `night_off`, off when an opening stays open (`off_on_open`), left alone while their `tank` sensor says it is full. With `prefer_airing`, they wait `airing_wait` minutes while opening the windows would dry the room, counted from when the room became damp (airing and closing again doesn't start the wait over).
- Shower boost: a humidity rise of `control.shower_rise` points (10) within 10 minutes boosts the room's dehumidifiers (`boost_mode`) and its fans with a `shower_percentage` / `shower_preset` for `control.shower_boost` minutes (30).
- Heating (`heating:` of a room, `climate` entities): comfort / eco from a `schedule` helper, the away setpoint while nobody is home (only when lower), frost protection in an annex and while an opening stays open, off from `max_outdoor` (16 °C) outdoors and while the room's air conditioner cools (which no longer cools while the room heats). Pilot wire radiators by their presets of each mode. Comfort anticipated from the room's learnt warm-up rate (`preheat`, `preheat_max`). EDF Tempo: setpoints lowered on red (`tempo_red`, 2 °C) and white days, raised (`tempo_preheat`) in the off-peak hours before a red day. Pellet stoves (`stove`, `pellets`) as the main source, with `backup` heaters kept at eco while one heats. A radiator driven by presets spends red Tempo days at eco, and gets its eco preset for away or frost protection, its comfort preset for eco, when it has no preset of their own (never a setpoint it may not take).
- New alerts: `condensation_risk` (its own wording once the walls reach the dew point; the coldest wall — a `surface_temperature` sensor, else estimated from the outdoor temperature — near the dew point), `air_to_dry` (a damp room whose windows are closed while the outdoor air is drier and at least 5 °C, from the new `outdoor_humidity` sensors), `tank_full`, `heating_fault` (heating on, the room at least 1 °C below the setpoint the device reports, that doesn't warm it for `fault_after` minutes) and `pellets_low`. High humidity, condensation risk and too cold are handled (and the *No alert when handled* help says so) while a dehumidifier dries or a heater heats.
- Device control per family: `switch.smart_comfort_dehumidifier_control` and `switch.smart_comfort_heating_control`, in the panel's *Device control* menu and the mini card's *Devices* switch; turned off, the dehumidifiers drying are turned off and the heaters set back to comfort (those off for the season stay off).
- Comfort score: a few points off short of an alert — a heated room below the setpoint its heater reports, humidity outside 40–60 % in a living space, not counted again while a too cold or high humidity alert is on (`score_penalty` of each room; the Overview takes the mean of the rooms', not their sum).
- Discover: dehumidifiers with their tank sensor and quiet mode, heaters (climate entities that heat but don't cool) with their pilot wire presets, pellet stoves with their pellet level, the humidity sensors of the outdoor places.
- Too cold, in a room Smart Comfort heats to a lower setpoint (eco at night, away, frost protection): only below that setpoint − 1 °C, so that the eco night is no alert.
- Activity card, Activity tab and Overview: the dehumidifier and heater commands in words (*Drying*, *Shower boost*, *Heating: eco · 17 °C*…) with their icons.
- The sensors and the panel use the readings of the last evaluation instead of reading every sensor again (the outdoor ones once per evaluation, not once per room); the panel gets the status only when it changed; a device whose measurements alone change (a thermostat's current temperature) no longer starts an evaluation; the calendar's state no longer goes through the whole history.
- Panel: the dehumidifiers and heaters of each room with their settings, their defaults and the shower boost in Settings, a wall temperature sensor per room, the outdoor humidity sensors.
- Panel, devices of a room: the essential settings first, the rest under *Advanced*; each device in a tile of its own, each empty field shows its default greyed, each switch its actual state; a dehumidifier's night as one choice (*As by day*, *Quiet mode*, *Off*). Settings: each device family with its icon and its thresholds side by side, the heating ones in sub-sections (setpoints, schedule and anticipation, EDF Tempo, safety).

### Fixes
- The room sensors' new attributes (dew point, score penalty, warm-up rate, shower) and the lighting ones are kept out of the recorder.
- A dehumidifier stopping as its tank fills is no longer taken for a change by hand: it dries again as soon as the tank is emptied. A heater offering no `heat` mode is turned on in `auto` (or its first mode).
- Setpoints in Home Assistant's unit: on a °F system, the air conditioner's and the heaters' setpoints are sent in °F, and the heaters' are read back in °C (a heater was set again at every evaluation).

## 2.2.4 - 2026-11-25

### Fixes
- Device commands: a light whose `light.turn_on` failed (such as *a coroutine was expected, got None*) was sent the command again at every evaluation, logging the same warning each time. A device whose command fails is now paused for 5 minutes (`FAILURE_PAUSE`): none of its commands are sent until then, its other commands of the same evaluation included, and it is tried again after. The warning says so and names the error type.
- No command is sent to an unavailable device (or to a purifier whose mode select is unavailable): it is skipped without a log line, and applied as soon as the device is back, without a retry delay.
- A command with no answer within the 15 s timeout (slow cloud devices, which often apply it anyway) is logged at debug level instead of a warning; the device is paused all the same.

## 2.2.3 - 2026-11-24

### Maintenance
- The frontend source is split into ES modules: `src/smart-comfort-panel/`, `src/smart-comfort-activity-card/` and `src/smart-comfort-mini-card/` (entry `src/<stem>/index.js`), cut by role (the panel's tabs each in their own module: their methods are copied onto the panel class at registration), with the translations in one file per language (`i18n/<lang>.js`). `scripts/build-frontend.mjs` assembles them, in their original order, into `custom_components/smart_comfort/frontend/`, no longer committed; the tests, the screenshots and the release build them first. The release zip is unchanged.

## 2.2.2 - 2026-11-24

### Fixes
- Air conditioners: no cooling while it is cool outdoors. With the default 23 °C threshold, a warm living room switched the air conditioner on in November with 8 °C outside, and again an hour after each turn-off by hand. New `climate.min_outdoor` option (default 18 °C, from the outdoor temperature sensors): below it Smart Comfort doesn't start cooling, and stops its own cooling once it gets 1 °C cooler still; a device cooled by hand is left alone. Empty it to cool whatever the outdoor temperature, as before.

## 2.2.1 - 2026-11-23

### Fixes
- Panel: the *Device control* menu of the overview was cut off by its card, hiding the fans and air purifiers switches (and part of the *+ N OK* menu). The card no longer clips them; the banner of the other tabs keeps its rounded corners.

## 2.2.0 - 2026-11-23

### Features
- Device control per family: the air conditioners, the fans and the air purifiers each have their own switch (`switch.smart_comfort_air_conditioner_control`, `…_fan_control`, `…_purifier_control`), under *Device control*. A family turned off is first put back to rest where Smart Comfort was driving it (the air conditioner it started cooling turned off, the fan it turned on off, the purifier it boosted back to normal — devices changed by hand left as they are), then left alone (no command, its indicator lights and displays untouched, no longer counted as handling an alert); the others are still controlled. Turned back on, it is applied again at once. The switches are restored after a restart.
- Panel: the *Device control* pill of the overview opens a menu with the general switch and one per family set up in a room; the pill shows *partial* while a family is off. The menu, like the *+ N OK* one, closes at a click elsewhere.
- Mini card: the *Devices* switch turns amber while a family is left alone, the families named in its title.
- A family left alone is skipped by the daily reset (`reset_at`) — no "back to normal" line in the activity for a device nothing is applied to. Its targets are dropped after any evaluation running when it was turned off, so a command sent at that moment is no longer counted as handling an alert.

## 2.1.4 - 2026-11-22

### Fixes
- Fans: a fan boosted for an open window is turned off again when it closes, even when a boost command failed (a cloud fan answering after the 15 s timeout, or a boost percentage the fan rounds, such as 95 % on a fan in steps of 25 %). The failed boost made Smart Comfort forget it had boosted the fan, so closing the window left it on.

## 2.1.3 - 2026-11-22

### Performance
- Card picker: the previews are back (`preview: true`), and light. Each card's preview is drawn only once it scrolls into view of Home Assistant's card picker, which otherwise builds the preview of every card at once: until then it holds Home Assistant's state (no render, no history request, no animation). On a dashboard or in the card editor the card is drawn as before.

## 2.1.2 - 2026-11-22

### Performance
- Card picker: the cards no longer ask Home Assistant for a live preview (`preview: false` in `window.customCards`). The picker drew every card at once (history requests, animations), which made the list slow to open; it now shows each card's description instead.

## 2.1.1 - 2026-11-21

### Fixes
- Panel: the icon of the top bar stays shown on a narrow screen (under 600 px), as on the other panels and the dashboards' illustrated headers.

## 2.1.0 - 2026-11-21

### Features
- Panel: past 24 px of scroll the top bar folds into one sticky bar, as on the dashboards' illustrated headers (ha-dashboard-header) — the icon, title and line, the tabs as round icon pills with their counts, the status pill and the round buttons; back at the top it unfolds. The content does not move. On a narrow panel the pills get a row of their own under the bar, the status turns to a dot and only the first round button is kept.

## 2.0.3 - 2026-11-20

### Fixes
- Sidebar: the panel's icon no longer stays blank on a page's first load (until a reload). Home Assistant draws an icon whose set is not registered yet in a legacy mode it never leaves; the icon module now clears it and draws the icon again once the sidebar is there.

## 2.0.2 - 2026-11-20

### Performance
- Dashboards' top bar module: its check every second is skipped while the page is in the background (a hidden tab, the companion app in the background), like the sidebar badge.

### Maintenance
- `brand/logo.png` (and `logo@2x.png`) in the common style, next to the icon, as in the other juju35 integrations.

## 2.0.1 - 2026-11-20

### Fixes
- `smart_comfort.yaml` rewritten from the panel: only the lines that change are written, the others stay as they
  were, byte for byte. ruamel used to redraw the whole file — another indentation (its guess read the sequence indent
  as the mapping one), `{ a: 1 }` becoming `{a: 1}`, blank lines after a changed list dropped.
- A key removed from the file no longer takes the comments written under it: they move to the key before (or the
  top of the file).

## 2.0.0 - 2026-11-20

### Breaking changes
- **Lights on presence moved to [House Rules](https://github.com/juju35/ha-house-rules)**: Smart Comfort no longer turns lights on and off with presence. A room's `presence:` is still read, so the configuration keeps working, but no longer applied; a repair lists the rooms and proposes the migration — House Rules (1.3.0 or later) imports them as they were from **Settings → Import → Analyze**, naps included. Then remove `presence:` from these rooms. The adaptive lighting, the naps (slots or a shared `schedule` helper) and the displays stay here.
- The panel shows a room's lights on presence as moved, with a button to remove them; the activity keeps the presence entries logged before.

### Fixes
- Panel: the unsaved changes (Discard / Save) leave the tabs bar, where they covered the tabs on a narrow screen, for a
  bar of their own sticky at the bottom of the page, as on System Hub.

## 1.30.0 - 2026-11-20

### Features
- **Presence slots during the naps**: `during_naps: true` instead of `start` / `end` makes a slot apply while a room of the house has its nap — a dimmer entrance during the nap — so its hours follow the naps (their slots or a `schedule` helper) instead of being written twice. In the panel: **During the naps** on a slot hides its hours.

## 1.29.0 - 2026-11-20

### Features
- **Nap entities**: a nap of `rooms[].naps` may also be an on/off entity — a nap while it is on. A core `schedule` helper is shared with House Rules, so the naps are defined once for both integrations; an `input_boolean` covers an unplanned nap. In the panel: room → Lighting → **Nap schedule**. The slots stay as they are.

## 1.28.0 - 2026-11-20

### Features
- **`smart_comfort.yaml`, kept in sync both ways**: while this file exists in the configuration folder, it is the configuration — nothing to add to `configuration.yaml`. What is saved in the panel is written to it, and changes made to it (or to the files it includes) are applied within seconds.
  - **Only what changed is rewritten**: comments, layout and the other settings stay as they are; the previous version of each rewritten file is kept as `.bak`. Times are quoted so Home Assistant reads them back as times.
  - **Included files**: `!include` and `!include_dir_merge_list` / `!include_dir_list` are followed — a room is rewritten in the file it comes from, a new room of an included folder gets its own file there. `!secret` stays while its value doesn't change.
  - **Settings → Configuration source**: the file, when it was modified, the number of rooms and the sync state, **Reload**, the included files, and two switches — **Editing in the panel** (`file_write`) and **File monitoring** (`file_watch`). Without the file, **Create smart_comfort.yaml** writes the configuration in use to it.
  - **The file changed while you were editing**: saving then shows what changed in the file next to the panel's values, with **Keep the file** / **Keep the panel**. An open panel without unsaved changes follows the file by itself.
  - An empty file is filled with the configuration in use; an invalid file is left alone (and not overwritten) with a repair until it is fixed.
  - A `smart_comfort:` block in `configuration.yaml` is left out while the file exists.
- The YAML tab shows the file's content when the configuration is kept in it. Translated in every language.

## 1.27.0 - 2026-11-20

### Features
- **YAML and UI together**: when the YAML changes, only what changed in it is applied to the options — the changes made in the panel to the other settings stay (they used to be all replaced). Rooms, outdoor places and devices are matched by room (name or id) and by entity, so a room added in the panel stays when the YAML changes another one. Where the YAML and the panel changed the same setting, the YAML wins and a repair lists the settings concerned. The YAML imported last is kept with the entry for that; an entry set up before keeps its panel changes and records its YAML at the first start, unless the YAML changed meanwhile (then it is replaced once, as before).
- **Reload the YAML without restarting**: action `smart_comfort.reload` (also in Developer tools → YAML), returning `applied` and `conflicts`, and a **Reload the YAML** button in the panel's YAML notice, which shows the result. Works with `!include` and packages. Translated in every language.

## 1.26.1 - 2026-11-19

### Fixes
- **Hide the top bar**: its choices read **No**, **For everyone** and **For non-admins**, as in the other ha-* panels, and its description says the panel's top bar goes too (its tabs stay), in every language.
- **Top bar status as a pill**: the points to watch (and each tab's status) show as a tinted pill with a coloured dot, as in the other ha-* panels; the banner's round badge takes the state's colour too.

### Maintenance
- **Screenshots**: the panel edge to edge, without Home Assistant's sidebar, as in the other ha-* repos; one shot (`panel-sidebar`) keeps the sidebar for the panel's item and its badge.

## 1.26.0 - 2026-11-19

### Features
- **Panel laid out like the ENT ONE panel**: the living room is the panel's top bar, across the page — Smart Comfort, the points to watch as a pill, the comfort score, the outdoor temperature and the quiet night, the picture showing the worst state, with Notify now and the integration as round buttons (the title bar is gone). The tabs sit under it on the page background, sticky, Alerts with the number of active alerts; Save / Discard at their right. *Hide the top bar* hides this banner too, the tabs staying. The other tabs keep a compact header without the picture.
- **Overview**: a room filter (rooms with alerts as chips, busiest first; the fine rooms behind **+ N OK**), the notifications / device control / adaptive lighting switches as pills, four tiles (alerts with how many are handled, outdoor temperature, outdoor air, noise), then **To handle** (the active alerts) and the rooms — both following the filter.
- Screenshots: a GIF of the panel's top bar per animated state (hot, cold, cooling, other alert), light and dark.

## 1.25.0 - 2026-11-19

### Features
- **Settings: "Hide the top bar"** of the dashboards, for everyone or for non-admins only (`hide_header: off | everyone | non_admins`): the title, the menu and the buttons go, the view tabs stay (a single-view dashboard loses the whole bar); the edit mode is left alone. A small module loaded on every page applies it for each user, admin or not; `?show_header` in a dashboard's address shows the bar anyway. The bar is hidden from the first frame: the style goes into the dashboard as soon as it is attached, before it is drawn, and the browser remembers whether the user is an administrator. Translated in every language.

## 1.24.0 - 2026-11-18

### Features
- **Panel: illustrated header on every tab**, like the cards: a Smart Comfort room per tab (living room for the overview, garden for the outdoors, office for the activity and the YAML, bedroom for the schedule…), animated, over its floor strip, with the tab's icon in a frosted badge, a title, a pill and a subtitle. The overview's header carries the comfort score ("Comfort 60 / 100"), the points to watch, the outdoor temperature and the quiet night, its wall tinted by the status; Alerts counts the active alerts, Rooms the rooms that are fine, Outdoors the outdoor air and noise. Night with a dark Home Assistant theme; reduced motion is honoured. It replaces the overview's former comfort block.
- **Panel: the charter look** of the cards — the header card gathers the tab's first blocks (summary tiles, help, discovery, the YAML notice); filled rounded tiles with a round tinted icon; uppercase section headers; icons centred everywhere.

### Maintenance
- Screenshots: the panel is drawn with the dark theme flag for the dark twins, and the icon stub lays icons out like Home Assistant.

## 1.23.0 - 2026-11-18

### Features
- **Illustrated header on the activity card**, as on the card and the mini card: the Smart Comfort room for the state of the home (hot, cold, cooling, an alert, all good), animated, over the parquet floor, the history icon in the colour of the status, a pill counting today's entries and the latest entry under the title. Night with a dark Home Assistant theme; `illustration_theme: day | night` forces it, `illustration: false` keeps the classic header. Both options are in the visual editor, translated in every language.

### Maintenance
- The illustration, the header's stylesheets, the pill placement and the entity discovery now live in the activity card's module, which the mini card already imports.

## 1.22.1 - 2026-11-18

### Fixes
- Illustrated header: `auto` now follows the Home Assistant theme alone — a light theme keeps the day picture after sunset, a dark theme still shows the night one.

## 1.22.0 - 2026-11-17

### Features
- Cards: an animated illustrated header, 90 px, on the card and the mini card — the room's wall with an air conditioner and a thermometer over a parquet floor strip. A green thermometer when all is well; the sun and a red thermometer when a room is too hot (heat waves at night); a snowflake and a low blue thermometer when it is too cold; an alert sign for any other problem; the air conditioner blowing and the thermometer going down while a device cools a room. The header icon's colour is the status (green all good, grey snoozed or handled only, blue cooling, amber an alert to deal with, red a critical one). Night when `sun.sun` is below the horizon or the Home Assistant theme is dark, forced with `illustration_theme: day | night`; `illustration: false` keeps the classic header with its status pill; reduced motion is honoured. Both options are in the visual editor, translated in every language.
- Cards: the status pill on every header, illustrated or classic — a dot and the status ("3 alerts", "All good") in the icon's colour, on the title row right after the title only when the whole title and its whole label fit there (measured, in every language); otherwise on its own line under the subtitle (then kept to one line), and only its dot when even that does not fit in the banner above the floor strip, beside the picture, or on a card 200 px wide or less. The subtitle keeps the outdoor temperature, in the other cards' size (13 px on the banner); the README pictures of the cards are drawn at the other cards' size and pixel density, so that their headers match side by side. The mini card's expand / collapse button sits in the banner's top right corner (24 px, frosted), like the other cards.
- Screenshots: the animated header states (too hot, too cold, cooling, alert) are recorded as GIFs, light and dark, shown in the README; the card screenshots are rendered in Home Assistant's dark mode (dark theme and `hass.themes.darkMode`).

### Fixes
- Cards: the body follows the common look of the other cards — 16 px padding, section titles (Alerts, Rooms, Activity) with their icon in small capitals, alert rows with a 40 px round icon lined up with the activity rows, room tiles on the secondary background with 12 px corners (an alerting room tinted), even row spacing.

## 1.21.2 - 2026-11-16

### Fixes
- Discovery: an appliance's temperature or humidity sensor is no longer taken as the room's — an air fryer, oven, dishwasher or other appliance (by its integration, a program / operation-state entity, or an appliance word in the id, device name or model) is left out of the room's temperature, humidity, CO₂ and noise, like its doors, lights and fans already were (#68). A countertop air fryer, kettle or coffee machine is recognised by name, so a VeSync humidifier of the same integration still provides the room's reading (#85).

## 1.21.1 - 2026-11-16

### Fixes
- Discovery: a purifier that also humidifies (a fan + humidifier + PM2.5 on one device, e.g. a Dyson Purifier Humidify+Cool) is kept as a purifier again — only a (de)humidifier's blower that is not a purifier is dropped from the room fans (#82).
- Discovery: a humidifier's or air conditioner's internal readings are now left out of the ambient fallback in every language, not only English — a French *température de l'eau* no longer becomes the room temperature (#82).
- Discovery: a room set back to living space in the form keeps that choice instead of being turned into an annex on the next discovery, and bedrooms or offices are no longer mistaken for annexes ("Chambre sous les combles", Spanish "Oficina") (#83).

### Features
- Room types: every room is now a **living space** (the default) or an **annex** — cellar, garage, workshop, laundry, attic. Annexes have their own alert defaults (frost at 5 °C and mould at 80 % only; too hot, ventilation, window, CO₂ and noise alerts off; polluted air kept on), so a cold, humid cellar no longer alerts all the time. Pick the type in each room's form; the annex defaults sit in the Alerts tab next to the living-space ones and can be tuned once for every annex, and any room can still override them. Discovery suggests the annex type from the area name (cellar, cave, garage, atelier, grenier, Keller, Werkstatt…). Annex rooms stay out of the home's Overview comfort score, so an unlived space never pulls it down.

## 1.20.4 - 2026-11-16

### Fixes
- Discovery now reads a room's air from its (de)humidifier or purifier when that device is the area's only sensor: their ambient temperature and humidity are used as a fallback (a standalone sensor still wins, and internal readings such as coil, tank or water are left out).
- A (de)humidifier's own `fan` entity (its blower) is no longer added as a room fan, so fan control can't switch the (de)humidifier by temperature — like the fans of air conditioners and appliances, it is skipped.

## 1.20.3 - 2026-11-16

### Fixes
- The Overview comfort score now weights each active alert by its severity (info 10, warning 25, critical 50), like the per-room comfort sensors, instead of a flat penalty per alert — so the ring agrees with the room scores. The ring and the sidebar badge turn red only when a critical alert is active and amber otherwise.

## 1.20.2 - 2026-11-15

### Maintenance
- The panel screenshots now show the sidebar badge (the active-alerts count) on the Smart Comfort item, so the README reflects it.

## 1.20.1 - 2026-11-15

### Fixes
- The sidebar icon no longer flickers and disappears when Home Assistant rebuilds the sidebar. The emblem is now a single path on the 24 grid, registered in both the current and the older frontend icon APIs (as the other integrations' sidebar icons are), so it resolves on every rebuild without a redraw loop.

## 1.20.0 - 2026-11-15

### Features
- **The integration's own emblem as the sidebar icon.** The Smart Comfort panel now uses a custom icon — a house with a thermometer and a bell, the integration's emblem — instead of a generic Material Design icon. It is a single monochrome shape that follows the sidebar's colour, and the active-alerts badge still sits over it.
- **A status header on the Overview.** The Overview now opens with a header, like System Hub's Status: a comfort score ring, the emblem tinted by the state (green, amber or red), and a title with a pill for each kind of active alert and the number of rooms that are fine. The score is 100 minus a fixed penalty per active alert. The header is hidden until something is set up.

## 1.19.1 - 2026-11-15

### Fixes
- Sidebar badge no longer pushes the panel label out of line. Home Assistant's recent sidebar places the collapsed badge over the icon with a `ha-svg-icon + .badge` rule, but a custom panel's sidebar icon is an `<ha-icon>`, so the rule did not match and the badge sat in the leading slot and shifted the "Smart Comfort" label to the right when the sidebar was expanded. The badge is now positioned over the icon by the integration itself, so the label stays aligned with the other panels.

## 1.19.0 - 2026-11-15

### Features
- **A count of the active alerts on the sidebar.** The Smart Comfort item in the sidebar now carries a badge with the number of active alerts, like the notifications count, coloured by the most serious one (red for a critical alert, amber for a warning, blue for an info one); it disappears when nothing is active. It is read from the Active alerts sensor for every administrator and kept up to date even with the panel closed. The sensor also gains a `severity` attribute (the most serious active alert).

## 1.18.3 - 2026-11-15

### Fixes
- Discovery no longer takes an appliance's own door, light or fan as a room's opening, lamp or fan. Fridge, freezer, dishwasher, oven, range-hood, washer and dryer parts are left out — by integration (Home Connect, Home Connect Local, Miele, LG ThinQ, SmartThings…), by name, or because the device also exposes a program / operation-state entity. This stops, for example, adaptive lighting dimming a fridge's interior light, an open fridge or dishwasher door counting as an open window, and a range hood being driven as a comfort fan ([#68](https://github.com/juju35/ha-smart-comfort/issues/68), reported by @FredM67). Appliances already added by hand stay; remove them once on this version.

## 1.18.2 - 2026-11-14

### Fixes
- Mini card visual editor: the `zoom` option (button to the full card) was missing; it is now offered, with its label and helper in every language. The full card's editor leaves it out, as it has no such button.

## 1.18.1 - 2026-11-13

### Fixes
- Folding back on a tap elsewhere now works on iOS (Safari and the companion app): a tap on something that is not clickable sent no click to the page, so the detailed view of the mini card stayed open. The press and the release are caught instead; a slider dragged out of the card and a scroll do not fold anything.
- Leaving the card (another dashboard view, a conditional card hidden) brings it back in its default state.
- Clicks lost under an update: Home Assistant updates the card several times a second, and an update that rewrote the card between the press and the release replaced the element pressed, so that the click landed on the card itself and did nothing. The card is no longer rewritten while a press is in progress; the pending update is drawn at the click, or right after the release.
- Focus ring after a mouse click: the focus was put back on the clicked element after each update, which drew the focus ring. It is now kept across updates only for the keyboard (and in a text field).

## 1.18.0 - 2026-11-13

### Improvements
- **Window open in the cold** (`window_open_cold`): no alert while the room airs out, that is while it has a too hot, high CO₂, polluted air or high humidity problem (pending or alerting). An alert already on ends, and the delay starts again once that problem is over.

## 1.17.0 - 2026-11-12

### Features
- `show_title` and `show_subtitle` options (also in the visual editor) hide the header's title and its subtitle separately on the card and mini card (the activity card gets `show_title`), for a card placed under a section heading of its own (asked in juju35/ha-vehicle-card#72).

## 1.16.1 - 2026-11-11

### Fixes
- **Discover**: no more deprecation warning `accesses ChildDeviceEntry.model` in the log (it would stop discovery from Home Assistant 2027.9) when a device is a sub-device: its model is read from its parent device (#58, #59, thanks @FredM67).

## 1.16.0 - 2026-11-10

### Improvements
- Panel, **Activity** tab: drawn by the panel itself instead of embedding the activity card, so it shows at the first opening. The lines by day with their time on the right, the filters on one line (all, devices, lights, notifications, by hand) and a new room filter.
- Panel shown at once: the release keeps its languages in the panel file instead of a separate file to wait for.

## 1.15.5 - 2026-11-10

### Fixes
- Panel empty on its first opening (fine when coming back to it): in the release, the panel is only defined once the page's language file has loaded, and Home Assistant had already handed it the connection, the address and the layout by then; they were lost and nothing was drawn. They are now taken up when the panel is defined.

## 1.15.4 - 2026-11-10

### Performance
- Panel opens faster: its files are cached by the browser (every URL is versioned, so a new release is still fetched), and the settings load alongside the translations instead of after them.

## 1.15.3 - 2026-11-09

### Improvements
- Panel: a failed load shows a **Retry** button next to its error (it is tried again on its own meanwhile).

## 1.15.2 - 2026-11-09

### Fixes
- Panel sometimes empty when opened: a load that failed (Home Assistant still starting after a restart or an update, the connection coming back after the app resumed) left the rooms, alerts and settings empty until the page was reloaded. It is now tried again after 2 s, 5 s, 15 s, then every 30 s while the panel is shown, and again as soon as the connection is back. The panel also no longer waits for Home Assistant's form component before drawing anything: opened before any page had loaded it, it stayed empty; the settings forms are drawn as soon as it is there.

## 1.15.1 - 2026-11-09

### Maintenance
- No code change: released again to check the installation from the Marketplace.

## 1.15.0 - 2026-11-09

### Features
- **Comfort score** per room (`sensor.smart_comfort_<room>_comfort_score`, 0 to 100 %): 100 with nothing wrong, minus 10, 25 or 50 for each problem under way by the severity set for its alert. A measurement with long-term statistics: a statistics card or graph gives the comfort of the day, the week or the month.

## 1.14.0 - 2026-11-09

### Performance
- **Translations load on demand**: in the release zip, the frontend files keep English only (`smart-comfort-activity-card.js` 54 KB → 26 KB, `smart-comfort-mini-card.js` 47 KB → 33 KB, `smart-comfort-panel.js` 277 KB → 107 KB) and each other language is its own `<file>.i18n.<lang>.js` file next to them, fetched the first time a card or the panel needs it. Home Assistant loads the card on every dashboard, so each page used to download and parse all 22 languages to use one. The cards and panel are defined once the page's language has arrived (a few milliseconds), so they render translated from the start.

### Maintenance
- The repository keeps every language in the sources: the release runs `scripts/split-frontend.mjs` before building the zip, and the Validate workflow checks the split on a copy (every table is rebuilt from the split files and compared).

## 1.13.0 - 2026-11-08

### What's new
- Indoor air quality: rooms take PM2.5, PM10 and air quality index sensors (lists, the worst counts), those of the air purifiers too, and Discover finds them in each area, on the purifiers as well.
- New **Polluted air** alert (`polluted_air`): PM2.5 above 25 µg/m³, PM10 above 50 µg/m³ or an air quality level above 3 of 6 for 10 minutes, over once back to 15 µg/m³, 30 µg/m³ or level 2; thresholds globally and per room, its value in the notification ("PM2.5 47 µg/m³, above 25 µg/m³").
- A HomeKit air quality index (1 excellent to 5 poor) is read as is, other indexes like the outdoor ones (European 1–6, US AQI by its bands).
- While a room's air is polluted, its purifiers are boosted with their window boost settings (mode, preset or speed), at any hour but quietly at night for those with night settings, and go back to their state before once the air is clean; a purifier changed by hand is left alone, and the alert counts as handled by a device while one is boosted.
- Panel, card, mini card and activity card: the new sensors in the room editor and in the Discover help, the thresholds in the Alerts tab (the PM2.5 one in the threshold help), PM2.5, PM10 and index chips, and the alert with its icon and value; translated in every language.

## 1.12.0 - 2026-11-08

### What's new
- Card `custom:smart-comfort-card`: the full view of the mini card as a card of its own — every alert, a tile per room, the switches and the latest activity — a whole section wide, with its visual editor; the mini card's button switches it to this same view.
- README: a Cards section (card, mini card, activity card) with screenshots of the card and of the activity card in light and dark mode.

## 1.11.1 - 2026-11-08

### Fixes
- A notification clear that no phone received, or that was waiting while the integration stopped, is now sent again instead of being lost.
- A clear that keeps failing is tried again after 1, 2, 4… minutes and given up after about an hour, with one warning in the log, and it no longer holds back the notification of a new alert.
- Less work in the background: the state is written to storage only when it changed, and the calendar no longer reads its whole history again at every update.

## 1.11.0 - 2026-11-07

### What's new
- Faster device control: the commands of different devices are sent at the same time (the lights first), so a slow or unreachable device no longer delays the others.
- Notifications are sent after the evaluation instead of during it, so a slow notifier no longer holds the next evaluations and device commands.

## 1.10.0 - 2026-11-07

### What's new
- Diagnostics: **Download diagnostics** on the integration gives the options and the current state (alerts, rooms, device targets, switches), with the notifiers and the notification link redacted.

## 1.9.0 - 2026-11-07

### What's new
- **Calendar of the alerts** (`calendar.smart_comfort_comfort_alerts`): every alert becomes an event, from when it started to when it ended, with the room as location, its kind in the summary (`🌡️ Bedroom: Too hot`) and its worst value in the description. The finished alerts are kept 90 days (at most 1000) across restarts; the ones going on are listed too, and the calendar is `on` while one lasts — usable as a trigger, and in the calendar view of Home Assistant to see when each room was too hot, too humid or noisy. Translated in every language of the integration.

## 1.8.2 - 2026-11-04

### Documentation
- README: images and links use absolute URLs, so the screenshots, icons, badges and links display in HACS (relative paths broke there).
- README: screenshots get a display size, so cards no longer show oversized in HACS and on GitHub.

## 1.8.1 - 2026-11-04

### What's new
- Added Romanian, Danish, Swedish, Bulgarian, Russian, Ukrainian, Hungarian, Slovak, Czech, Slovenian, Latvian and Greek translations (`ro`, `da`, `sv`, `bg`, `ru`, `uk`, `hu`, `sk`, `cs`, `sl`, `lv`, `el`): integration, notifications, panel, activity card and mini card (with the plural forms of each language for the alert count).

## 1.8.0 - 2026-11-04

### What's new
- Mini card (`custom:smart-comfort-mini-card`), added to the dashboards like the activity card: the alerts of the moment, the outdoor temperature and the notifications / device control / adaptive lighting switches (a tap turns them on or off). Its button at the top right switches it to the full card — every alert with since when and its state, a tile per room, the latest activity — and back, as does a click outside the card. Options: `title`, `rooms`, `alerts`, `activity`, `zoom`; visual editor in every language of the integration.
- Room comfort sensors: new `room_name` attribute (the room's name as set in Smart Comfort).

## 1.7.6 - 2026-11-02

### Fixes
- Activity card: on a dashboard it could stay "Custom element not found: smart-comfort-activity-card". It is now added to the dashboard resources (Settings → Dashboards → Resources), which a dashboard loads before building its cards; with resources in YAML it is still loaded on every page. Removing the integration removes the resource.

## 1.7.5 - 2026-11-01

### Fixes
- Discover: outdoor areas, bedrooms, air quality sensors, night lights, indicators and machines are now recognised by their names in Italian, Dutch, Portuguese, Polish and Serbian (Cyrillic and Latin), e.g. Giardino, Tuin, Jardim, Ogród, Bašta / Башта, Slaapkamer, Sypialnia, Spavaća soba. A garden was taken for an indoor room (with too hot / too cold alerts), and bedrooms didn't get their quiet morning.
- Discover: in Italian, the sensor of a bedroom ("camera") is no longer taken for a machine's and left out (the whole room was left out when it was its only sensor). A camera's own sensors are still left out, now by its device.
- Discover: Dutch back and front gardens (Achtertuin, Voortuin…) are outdoor places, an Italian room named just "Camera" or "Camera di …" / "Camera dei bambini" is a bedroom, and a German "ß" is read as "ss" (a sensor named "Außentemperatur" is an outdoor one).
- Activity card: giving the keyboard focus back to a line after a new entry no longer scrolls the page to the card.
- Activity card: no longer runs out of the card in narrow columns or on a long entity id; in a Sections view it is at least 6 columns wide.
- Activity card: its header now looks like the other cards' (a round tinted icon and the title), and its row icons are the same size.
- Activity card: follows a change of language, a renamed entity and the change of day without waiting for the next entry.
- Activity card editor: the kinds are listed by their translated names, and the room field explains what it expects.
- Panel on a phone: the header of a room or outdoor place no longer breaks over three lines; what it holds goes on its own line under its name.

## 1.7.4 - 2026-11-01

### What's new
- Added Italian, Dutch, European Portuguese and Polish translations (`it`, `nl`, `pt`, `pl`): integration, notifications, panel and activity card. Brazilian Portuguese: pt-BR uses the European Portuguese texts (integration, notifications, panel and activity card).

## 1.7.3 - 2026-11-01

### What's new
- **Serbian** translations, in Cyrillic (`sr`) and Latin (`sr-Latn`) script: integration, notifications, panel and activity card. Serbian translations by @cpmarexel2f (#12).

### Fixes
- Panel and activity card (and its editor): the language is matched on the full Home Assistant tag first (`sr-Latn`), then on its base (`fr-FR` → `fr`), then English.

## 1.7.2

### Fixes
- Activity tab: a light command that could not be sent is now under the **Lights** filter, not under Devices (an indicator light stays with the devices).
- Activity card and tab: a line that opens its entity can now be reached with Tab and opened with Enter or Space, and keeps the focus when a new entry comes in; the filters keep it too when one is chosen.
- Activity tab: the active filter is tinted like the other active states of the panel instead of a filled button, with text readable in light and dark themes.

## 1.7.1

### Fixes
- Activity card: on a dashboard, each new entry no longer shows up twice, and leaving the view now closes its live updates (one of them stayed open on the server every time the view was shown).
- Activity card and tab: a command that could not be sent now says which one in words (a presence light, an indicator, a brightness) instead of a raw key like `t_presence`.
- Snooze and acknowledge actions: **bad air outside** can now be picked in the kinds of the action editor.
- Lights on presence: the checks scheduled when a presence sensor changes are forgotten once done, instead of piling up in memory until the next reload.

## 1.7.0

### What's new
- Lights on presence: **`off_after` per slot** — the minutes with nobody before the lights are turned off while the slot applies (a bathroom off after 2 minutes by day, 22 from 17:00). Panel: on each slot.

## 1.6.0

### What's new
- **Activity** tab in the panel: what Smart Comfort did and why, live and by day — devices to their target (cooling, window boost, night mode, back to normal, turned back on…), lights (brightness of the moment, on with presence, off with nobody), indicator lights off and on, notifications sent and cleared, changes by hand that pause a device or a light, reset times, failed commands — with filters; a line opens its entity. The last 300 entries are kept across restarts.
- **Activity card** (`custom:smart-comfort-activity-card`), added to the dashboards by the integration: the latest entries, live, for any user, optionally for some kinds or one room.

## 1.5.2

### Fixes
- YAML: an unquoted `off: true` in a presence slot (read as a `false` key by YAML 1.1) no longer makes the configuration invalid.

## 1.5.1

### What's new
- Panel: a **YAML** tab with the configuration of Smart Comfort only, as it goes under `smart_comfort:` in `configuration.yaml`, and a **Copy** button.
- **`smart_comfort.get_config`** action: returns the options in use (rooms, alerts, control, lighting), to copy into the YAML or check what is set.

## 1.5.0

### What's new
- Lights on presence: **`transition`**, the seconds of the fade when the lights are turned on and off (10 s, like a presence automation).

### Fixes
- A light that is a presence light of two rooms (the hallway's, from the entrance and the hallway) is no longer turned off by one room while someone is in the other, and a light on because of the other room no longer stops a room from turning its own lights on.

## 1.4.0

### What's new
- **Indicator lights and displays** of the devices (`display` on a climate, fan or purifier item): an on/off indicator light or switch, a display brightness `number` (off: its minimum) or a brightness `select` (off: its off option, such as `Off` or `Fermer`). They are turned off in the `control.display_off` / `display_on` hours (the quiet night when unset) and during the naps of their room, and back on after, at the brightness or option they had. Smart Comfort acts only when these hours or naps start or end, like a timed automation: one turned back on by hand stays on until the next change. Discover finds them among the device's entities (settings entities included). Panel: on each device, and a **Displays off** line in the Schedule tab.
- **Back to normal at a set time** (`reset_at` on a device item): at this time the device goes back to its normal state (closed preset or mode, temperature control) and its manual pause ends — the purifier back to Auto at 20:40 even after it was set to Favorite by hand.
- Lights on presence: a **color** per slot (`color`, RGB: a blue night light), kept until the light is turned off, and **`on_after`**: the seconds a presence must last before the lights are turned on (someone passing by the sensor doesn't count).
- Panel: the presets, modes and fan modes are set on each device only (picked from the device's own list); the global ones are no longer in Settings, as they depend on the device. They stay valid in YAML.

## 1.3.0

### What's new
- **Lights on presence**, per room (`rooms[].presence`): its presence sensors turn its lights on when someone comes in — only when the room is dark enough with a light level sensor (`lux`, `max_lux`), at the brightness of the moment — and off after `off_after` minutes with nobody (2 by default). Any light can be added (the hallway's from the entrance). **Slots** keep some lights off (weekday mornings…) or turn them on at a set brightness (a dim entrance at night); `not_during_naps` lists the lights left off while a room of the house has its nap; night lights only at night and during the naps. A light already on is left as it is, and one turned off by hand while someone is there stays off until the room is empty. Never added by Discover. Panel: room → Lighting → Lights on presence; the presence of each room in the status.

## 1.2.1

### What's new
- Panel: the rooms and outdoor places show their icon — the icon of their Home Assistant area, or else one from their name (bedroom, living room, kitchen, bathroom, office, hallway, garden, terrace…, in English, French, German and Spanish) — in the Rooms and Outdoors tabs and on their cards in the overview, where it turns orange while the room has an alert.

## 1.2.0

### What's new
- **Simpler panel**, organized by subject: **Overview**, **Rooms**, **Outdoors**, **Alerts**, **Schedule**, **Settings**. Nothing is removed and the options are the same (no migration).
  - **Rooms**: each room folds into sections — Sensors, Windows and doors, Devices, Lighting (lights, quiet morning, naps), Alerts — each with a one-line summary. Only what the room has is shown; **+** buttons add the rest (a CO₂ sensor, a fan, a light, a nap…), and a room's alerts list only those it customizes, with a menu to customize another one. A light's night-light switch is folded with its other settings.
  - **Outdoors** (new tab): the outdoor places and the other outdoor sensors (moved from Notifications), together.
  - **Schedule** (new tab): the quiet hours, quiet night, quiet morning and window boost on one 24-hour line with the time now, and their times in one place (they were spread over three tabs).
  - **Settings**: notifications, device control and adaptive lighting, with the rarely changed settings under **Advanced**; the brightness of each moment on one row, the warmth values only when the warmth is on.
  - **Alerts**: one line per alert with its state, threshold and severity; hysteresis, delay and escalation under **Advanced**.
  - Shorter texts; the discovery is explained in one line, with the details on demand.

## 1.1.0

### What's new
- **Adaptive lighting**: the dimmable lights of a room (`rooms[].lights`) that are on get the brightness of the moment — day with the sun up (100 %), evening once it is down (60 %, a blend in between), night in the quiet night hours (15 %) — at once when turned on, then gradually (`transition`, 120 s). The warmth follows too (4000 / 2700 / 2200 K) for the lights that support it, and can be turned off (`warmth: false`). Smart Comfort never turns a light on or off; night lights (`night_only`) are only set at night; a light changed by hand is left alone until it is turned off (or for `manual_override`). Settings under `lighting:`, per room and per light; **Adaptive lighting** switch.
- **Quiet morning** for the bedrooms: their lights stay dimmer (40 %) from the end of the night until `morning_end` (09:30), set by Discover on the bedrooms (`lighting.quiet_morning`), and per room in the panel.
- **Naps** per room (`rooms[].naps`: start, end, optional days): the lights are dimmed (15 %) in these slots, night lights included. Never added by Discover; set in the panel (room → Lighting of this room) or in YAML.
- Discover adds the dimmable lights of each room (not the indicators of devices nor the floodlights of cameras; a light group stands for its members) and flags the night lights; a room with lights only is now worth following.
- Panel: lights in the rooms (with their own settings), an **Adaptive lighting** card in the Device control tab, the target of each light and an Adaptive lighting switch in the overview. Options flow: lights in the room form.

## 1.0.1

### Fixes
- Discover no longer adds the rooms with nothing to follow — no comfort sensor (temperature, CO₂, humidity, noise), air conditioner, fan nor purifier, such as a hallway with only its door — nor the outdoor areas without a sensor. Rooms already set up stay.
- Panel: the outdoor places appear in the overview with their values and each of their sensors, and the Notifications tab says which outdoor places add their sensors to the outdoor fields (empty once Discover has moved them to the places).
- Discover no longer takes the temperature of a machine for the room's: the sensors of NAS, internet boxes, servers, UPS, printers (by their integration), and those named CPU, disk, fridge, freezer, battery… are left out, in the rooms and outdoors.

## 1.0.0

### What's new
- **Outdoors**: outdoor places (`outdoors:` — garden, terrace…), each with its `temperature`, `air_quality` and `noise` sensors, shown in an **Outdoors** category below the rooms in the panel. Their sensors add up with the top-level outdoor options.
- **Outdoor air quality**: `outdoor_air_quality` sensors and those of the outdoor places, read as a level from 1 (good) to 6 (extremely poor) — European indexes (Atmo France, EAQI) as is, US AQI by its bands, text states — the worst one counts. A **close the windows (poor air outside)** alert (`bad_air_outside`, above level 3), and no suggestion to open the windows while the air is poor (`ventilate.max_outdoor_air`, 3). Shown in the overview and in the attributes of the active alerts sensor, with the outdoor noise.
- While nothing is set up (no room nor outdoor place), the overview of the panel offers **Discover**, which opens its result in the Rooms tab.
- Discover puts the outdoor areas in the Outdoors category instead of leaving them out, with their temperature, air quality and noise sensors (an outdoor module counts by the area of its device); their sensors leave the top-level options, where they would count twice. Outdoor sensors in no area are added to the top-level options: a sensor named outdoor, a city air quality index (Atmo France, WAQI, AirVisual…, not its forecast nor pollen), and the weather entity when there is no outdoor temperature sensor at all.

### Fixes
- Discover completes the outdoor sensors that are already set instead of skipping them as soon as one is there.
- Options flow: the noise alerts and the maximum outdoor noise show dB instead of °C.

## 0.4.0

### What's new
- **Noise alerts**: a room `noise` sensor (sound level, dB) and a **noisy room** alert (60 dB by default); outdoor noise sensors (`outdoor_noise`) with a **close the windows (noisy outside)** alert when an opening is open in the noise (65 dB), and no suggestion to open the windows while it is noisy outside (`ventilate.max_outdoor_noise`, 65 dB).
- **Quiet night**: between `night_start` and `night_end` (22:00–07:00 by default), devices with night settings run quieter — fans at `night_percentage` / `night_preset`, purifiers at `night_preset` / `night_percentage` / `night_mode` (mode select), air conditioners with `night_fan_mode` — and get no window boost. The day settings, or the state before the night, come back in the morning. An off purifier stays off at night.
- Discover fills in the room noise sensors, the outdoor noise sensors of the outdoor areas, and the night settings from the quiet presets and fan modes (sleep, silent…); devices already configured get the settings they don't have yet.
- Panel: noise in the overview (outdoor noise, quiet night, room noise) and in the forms.

### Fixes
- A purifier driven by a mode select gets its mode option back too when the state it had before a window boost is restored.

### Maintenance
- The panel subscription test no longer depends on the order of the unload and setup messages, which differs on Home Assistant 2024.12 (the minimum version job failed since 0.3.1).

## 0.3.1

### Fixes
- Panel: the overview no longer shows "Smart Comfort is not loaded" for up to 30 s after a reload (options saved, restart, integration reloaded): the status sent at the end of the setup is now taken into account, and the overview follows the live status instead of the state read when the panel opened.

## 0.3.0

### What's new
- **Discover** button in the Rooms tab of the panel: adds a room for every Home Assistant area except the outdoor ones and sets it up (sensors, windows and doors, air conditioner, fans and purifiers with their presets and modes); the outdoor areas give the outdoor temperature. What is already set is kept; the result is shown collapsed with a summary of each room and is saved with **Save**. WebSocket command `smart_comfort/discover`.
- Rooms remember the area they come from (`area`), so that discovering again completes them instead of adding them twice.

## 0.2.0

### What's new
- **Configuration panel** in the sidebar (administrators): overview of the active alerts, rooms and devices with snooze / acknowledge buttons and the notification and control switches; editing of the rooms (sensors, openings, air conditioner, fans and purifiers with their own settings, alert overrides), the alerts, the notifications and the device control, saved in one go. Each tab has its own address (`/smart-comfort/rooms`…).
- WebSocket commands `smart_comfort/config`, `smart_comfort/config/save` and `smart_comfort/subscribe`, used by the panel.

### Fixes
- Air conditioners are now switched to cooling with `climate.set_hvac_mode` followed by `climate.set_temperature`: some integrations (`generic_thermostat`…) ignored the mode given with the temperature and never started cooling.
- Device changes while Home Assistant starts (entities settling on their first state) no longer count as manual changes pausing their control.
- The `handled` flag of an alert in the attributes is now only set on the alerts a running device actually hides ("too hot"), not on every alert of its room.

## 0.1.4

### Fixes
- An air purifier driven by its mode select only (for example `closed_mode: auto` when the windows close) no longer pauses its own control for the manual override time when it answers the mode change by updating its preset or speed: the next window boost and "keep on" work again. Changing the purifier by hand still pauses its control.

## 0.1.3

### Fixes
- A device that ends up in the wanted state although its command failed (cloud air conditioner answering too slowly…) is now considered controlled right away instead of only after the retry delay (up to one hour): its room's "too hot" alert stays hidden while it cools, turning it off by hand pauses its control instead of having it turned back on, and the retry delay starts over from 5 minutes.

## 0.1.2

### Fixes
- Air purifiers go back to the speed or preset they had before the window boost even when the first try fails (device offline for a moment…), instead of staying at full speed.
- A device command that keeps failing (unsupported preset or mode…) is no longer sent again and logged every 30 seconds: it is tried again after 5 minutes, then 10, 20… up to one hour, and right away when the device needs something else.
- The ventilate, close windows and window open in the cold alerts end when every outdoor temperature entity is deleted, instead of staying active with reminders forever.

## 0.1.1

### Fixes
- A snoozed problem that is still going on is notified again when the snooze ends (or is cancelled), instead of staying silent: Snooze no longer behaves like Got it.
- Options: a field emptied in the form now stays empty instead of coming back to its default — fans driven by the windows only (no "On from" / "Off below"), purifiers boosted with a preset only (no speed), window boost all day (no hours), alerts without minimum / maximum temperature.
- Air purifiers go back to the preset or speed they had before the window boost when the windows close (unless a "windows closed" preset or mode is set), instead of staying at full speed.
- The problems of a sensor removed from a room, or of a deleted sensor entity, now end instead of staying active forever.
- `weather` entities used as outdoor temperature work: their temperature attribute is read. Temperatures in °F or K are converted to °C.
- A device command that fails is tried again at the next evaluation.
- Alerts are no longer lost when every notifier fails: they are sent again at the next evaluation.
- The "clear notification" message is sent to the Companion app notifiers and notify groups only: other notifiers (Telegram, e-mail…) no longer receive the text "clear_notification".
- The Snooze and Got it buttons of a notification only cover the alerts it showed, also after a restart.
- No duplicate notification when the options are changed while a notification is being sent.
- "Keep on" no longer turns a purifier back on right after it was turned off by hand: the manual override applies.
- An air conditioner is turned off when an opening stays open whatever its mode (heating included), not only when cooling.
- A window or door sensor unavailable for 10 minutes (dead battery…) is left out of its room instead of blocking its alerts and devices; listed in the `ignored_openings` attribute of the room sensor.
- Renaming a room created in the options keeps its sensor, its alerts and its snoozes; the sensor of a removed room is removed.
- The Notifications and Device control switches apply from the start, before their entities are restored.
- Window open in the cold: the escalation now triggers when it gets colder outside, not warmer.
- Quiet hours or window boost hours with the same start and end now mean all day instead of never.
- An invalid value in the options shows an error instead of failing.
- Removing the integration also forgets its alerts, snoozes and device targets.
- The release zip installed by HACS includes the integration icon.
- Texts: clearer descriptions (room overrides, "this cold or colder", snooze kinds, "no too hot alert" only for devices Smart Comfort turned on), German and Spanish wording fixes.

### Maintenance
- The readings, alerts and device attributes of the sensors are no longer stored in the recorder database at every evaluation.

## 0.1.0

### What's new
- First release.
- Seven comfort alerts per room — too hot, too cold, open the windows, close the windows, window open in the cold, high CO₂, high humidity — with threshold, hysteresis, delay, severity and escalation step, globally and per room.
- Problems tracked as episodes: notified once, again only when they get worse (or after an optional reminder delay).
- One grouped notification per digest window, replacing the previous one (notification tag), cleared when everything is back to normal.
- Quiet hours and presence: only critical alerts while they apply, the others sent at the end if still relevant.
- Snooze and Got it buttons in the notification; `snooze`, `unsnooze`, `acknowledge` and `notify_now` actions.
- Control of air conditioners, fans and air purifiers per room: temperature with hysteresis, window boost during the day, mode selects, keep on, pause after a manual change.
- Configuration in YAML (imported at startup, applied again only when it changes) or in the integration options.
- Sensors for the active alerts, the comfort of each room and the last notification; switches for the notifications and the device control; buttons.
- State kept across restarts: no notification sent again after a restart.
- English, French, German and Spanish.
