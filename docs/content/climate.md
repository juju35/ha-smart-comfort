---
title: The climate of each room
order: 7
icon: mdiHomeThermometerOutline
subtitle: Heating, airing, condensation, insulation and sun, room by room, on a picture of your home.
---

> [!SUMMARY]
> The **Climate** tab shows your home cut open. Pick a measure, and each room takes the colour of its state. Click a room for its details and what to do about it. It works with the sensors you already have; two settings make it more complete: the **Main facade** of a room, and your **Water heater**.

## Read the house

![The Climate tab](shot:panel-climate|700)

Five buttons choose what the house shows:

| Measure | What it tells you | What it needs |
|---|---|---|
| **Heating** | The set temperature, or how long until the room reaches it | A heater, or an air conditioner that heats |
| **Airing** | Whether to open or close the window now, and why | A temperature or CO₂ sensor |
| **Condensation** | How far the coldest wall is from the point where water settles on it | Temperature and humidity sensors |
| **Insulation** | How well the room keeps its warmth: *Good*, *Average* or *Poor* | A heater or an air conditioner, a temperature sensor, and a few cold nights |
| **Sun** | How much the sun warmed the room today | The room's **Main facade** |

Click a room: its sheet shows the five measures at once, its temperature over the last 24 hours, and a sentence saying what to do. **Room settings** opens it in the **Rooms** tab. Under the house, **Room by room** compares every room; **To watch** keeps only those that need something: a window to open or close, a risk of condensation, a poor insulation.

The rooms are placed on the floors you set in Home Assistant (**Settings → Areas**), in the order of their levels, or of what their rooms are when a floor has no level. Without floors, the bedrooms and bathrooms are drawn upstairs. A floor with more than four rooms is drawn on several rows, so that every room shows. A floor shows four rooms at most, those to watch first; the others are counted (**+2**) and stay in the table.

On a phone, a list of the rooms replaces the house and the table.

> [!EXAMPLE]
> The office reads *20 °C in 50 min* under **Heating**, and *Poor* under **Insulation**. Its sheet says it loses its heat 3 times faster than the living room: time to check the window seals.

## Condensation

Damp air leaves water on cold surfaces: a window frame, a corner behind a cupboard. Mould follows. **Condensation** shows the margin left, in degrees: below 2 °C (the threshold of the **Condensation risk** alert, if you changed it) the room is to watch, at 0 °C water settles.

> [!EXAMPLE]
> After a shower, the bathroom shows *1.2 °C of margin*. The sheet says to air it for a few minutes; the margin is back to 5 °C a quarter of an hour later.

## Insulation

Smart Comfort measures it by itself: at night, with the heating off and the windows closed, it looks at how fast the room cools down. It needs at least 5 °C between inside and outside, so nothing is measured in summer, and the room says *Learning* until the first good night.

*Good* means about 0.3 °C an hour at most for a room at 20 °C with 5 °C outside; above 0.6 °C, it is *Poor*. *Loses … now* is the loss at today's outdoor temperature.

> [!WARNING]
> Without a window sensor, a room counts as closed: a window left ajar at night then makes it look badly insulated. Add its **Windows and doors** in the **Rooms** tab.

> [!NOTE]
> A room next to a colder one, or whose door stays open, loses more. Compare your rooms with each other rather than with a neighbour's.

## Sun

Tell Smart Comfort which way the room's main windows face: **Rooms** → the room → **Details** → **Main facade**. If its shutters already have a **Facing**, you have nothing to do.

*In the sun now* means the sun is on that facade, and that your weather entity (**Forecast**, in **Settings**) doesn't report clouds or rain. Without a weather entity, only the position of the sun counts. The degrees are what the sun added today, measured while the heating is off and the windows closed. *Not measured* means those conditions weren't met.

> [!EXAMPLE]
> The living room faces south and shows *+1.4 °C* at noon: on a sunny winter day, keep its shutters open.

## Water heater

Choose it in **Settings** → **Climate** → **Water heater**: a water heater entity, or just the temperature sensor of the tank. It appears in the cellar with its temperature and set temperature; a click opens its details.

> [!NOTE]
> It is shown, never driven: Smart Comfort doesn't turn your water heater on or off.

## Choose your house

**Settings** → **Climate** → **House in the Climate tab**: *juju35 house* (the default), *Country house*, *Chalet*, *Seaside house*, *Modern house*, *Apartment* or *Mobile home*. Only the drawing changes. On a computer, the apartment building is drawn without the floors of its neighbours when the whole of it does not fit in the height of the window. An attic is drawn under the roof in the juju35 house, the country house and the chalet, and as a room over every floor in the others, whatever its floor.

## Correct the picture of a room

Each room is drawn as what its name tells: a bed in *Bedroom*, a bath in *Bathroom*. When the name says nothing, its area's icon does, then its type. A room nothing tells is drawn as a living room.

**Settings** → **Rooms and illustrations** lists your rooms floor by floor, each with its picture; *Not recognised* marks one whose name and icon say nothing. Pick **change** under the name of a room, choose another picture, **Apply**, then **Save**. To go back, choose *Automatic* there.

On the line of each room, **House**, **Basement** and **Outdoors** say where it is. Only the places such a room can have are there: a bedroom goes in the basement, a garage anywhere; a living room or a garden has no choice to make. A room outdoors is drawn on the grass under the house, still watched and heated. Until you choose, or once you pick that place again, a room goes by its floor in Home Assistant; a cellar on no floor is in the basement, a garden, a pool or a terrace is outside.

> [!EXAMPLE]
> Your *Guest room* is drawn between the kitchen and the hall. Choose **Outdoors** on its line, then **Save**: it goes on the grass.

Drag a room by the handle on its left to put it elsewhere on its floor (Escape puts it back), or use the arrows: up is one place to the left in the house, down one to the right. It moves in your list of rooms too. The eye leaves the room out of the house: it stays in the list of the Climate tab, watched and heated as before.

![Rooms and illustrations](shot:panel-settings-rooms|700)

![Pick an illustration](shot:panel-settings-room-picker|700)

In a garage, the car can be yours. Under its line, **Change** opens the catalogue: search a model or pick a brand, then a factory paint or any other colour, and **Save**. **Default** gives the green car back. The drawing comes from the internet (jsDelivr), only once a car is chosen; without a connection, the garage keeps the green one. In YAML, keep the quotes around the paint: `paint: "#335688"`.

> [!EXAMPLE]
> Your *Suite* is drawn as a living room. In **Rooms and illustrations**, pick **change**, choose *Guest room*, **Apply**, then **Save**: the Climate tab shows a bed.
