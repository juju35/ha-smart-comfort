// ── Outdoors tab ──
// The Outdoors tab: the outdoor places and the outdoor sensors in no place. Methods of SmartComfortPanel, copied
// onto its prototype at registration.
import { isEmpty, shifted } from "./configuration.js";
import { pick, text } from "./form.js";

export class SmartComfortPanelOutdoors {

  /** The header: whether airing helps and the readings outside, and the button to add a place. */
  _outdoorsHeader() {
    const s = this._status;
    const places = (this._draft.outdoors = this._draft.outdoors || []);
    const add = this._button(this._t("add_outdoor"), () => {
      let name = this._t("new_outdoor");
      let n = 2;
      while (places.some((p) => p.name === name)) name = `${this._t("new_outdoor")} ${n++}`;
      places.push({ name });
      this._expandedOutdoors.add(places.length - 1);
      this._changed();
      this._renderTab();
      // The new place is under the others, the button above them all.
      [...this.shadowRoot.querySelectorAll(".content > .card.room")].pop()?.scrollIntoView({ block: "center" });
    });
    return this._tabHeader("outdoors", { ...(s ? this._outdoorAiring(s) : {}), help: this._t("outdoors_help"), actions: [add], below: s ? this._outdoorReadings(s) : [] });
  }

  /** Outdoor places and the outdoor sensors in no place, together. */
  _renderOutdoors(content) {
    const s = this._status;
    const places = (this._draft.outdoors = this._draft.outdoors || []);
    content.append(this._outdoorsHeader());
    if (s) this._outdoorForecast(content, s);
    if (!places.length) content.append(this._el("div", "empty card", this._t("no_outdoors")));
    places.forEach((place, index) => {
      content.append(this._outdoorCard(place, index, places));
    });
    const other = this._card(this._t("other_outdoor"), "mdi:weather-partly-cloudy");
    other.append(this._el("div", "help", this._t("other_outdoor_help")));
    other.append(
      this._topForm([
        { name: "outdoor_temperature", selector: pick("outdoor_temperature", { multiple: true }) },
        { name: "outdoor_air_quality", selector: pick("air_quality", { multiple: true }) },
        { name: "outdoor_noise", selector: pick("noise", { multiple: true }) },
        { name: "outdoor_humidity", selector: pick("humidity", { multiple: true }) },
        { name: "outdoor_aggregate", selector: { select: { mode: "dropdown", options: this._options("outdoor_aggregate", this._config.aggregates) } } },
      ])
    );
    content.append(other);
  }

  _outdoorCard(place, index, places) {
    const card = this._el("div", "card room");
    const header = this._el("div", "card-header room-header");
    const open = this._expandedOutdoors.has(index);
    const toggle = this._el("button", "room-toggle");
    const chevron = document.createElement("ha-icon");
    chevron.icon = open ? "mdi:chevron-down" : "mdi:chevron-right";
    toggle.append(chevron, this._iconOf(this._roomIcon(place, true)), this._el("span", "", place.name || "—"));
    toggle.addEventListener("click", () => {
      if (open) this._expandedOutdoors.delete(index);
      else this._expandedOutdoors.add(index);
      this._renderTab();
    });
    const summary = this._summary(
      [
        ["mdi:thermometer", place.temperature],
        ["mdi:weather-hazy", place.air_quality],
        ["mdi:volume-medium", place.noise],
      ],
      this._discovered?.outdoorsAdded?.has(place.name),
      this._discovered?.outdoorsUpdated?.has(place.name),
      true
    );
    const tools = this._el("div", "row-actions");
    tools.append(
      this._iconButton("mdi:delete-outline", this._t("remove"), () => {
        places.splice(index, 1);
        this._expandedOutdoors = shifted(this._expandedOutdoors, index);
        this._changed();
        this._renderTab();
      })
    );
    header.append(toggle, summary, tools);
    card.append(header);
    if (!open) return card;
    const keys = ["name", "temperature", "air_quality", "noise", "humidity"];
    card.append(
      this._form(
        [
          { name: "name", required: true, selector: text },
          { name: "temperature", selector: pick("outdoor_temperature", { multiple: true }) },
          { name: "air_quality", selector: pick("air_quality", { multiple: true }) },
          { name: "noise", selector: pick("noise", { multiple: true }) },
          { name: "humidity", selector: pick("humidity", { multiple: true }) },
        ],
        Object.fromEntries(keys.filter((k) => k in place).map((k) => [k, place[k]])),
        (value) => {
          for (const key of keys) {
            if (isEmpty(value[key])) delete place[key];
            else place[key] = value[key];
          }
          toggle.lastChild.textContent = place.name || "—";
        },
        (f) => this._label("outdoor", f.name)
      )
    );
    return card;
  }

  /** Whether airing helps now (the rooms' airing advice), as the state of the header. */
  _outdoorAiring(s) {
    const airing = (s.rooms || []).map((r) => r.airing?.advice).filter(Boolean);
    const open = airing.filter((a) => a === "open" || a === "keep_open").length;
    const tone = typeof s.outdoor_air === "number" && s.outdoor_air >= 4 ? "warn" : open ? "good" : "idle";
    return { tone, pill: !airing.length ? "" : open ? this._t("od_air_yes", { n: open }) : this._t("od_air_no") };
  }

  /** Outdoors now: temperature, humidity, dew point, air quality, noise…, then the sunshine and the wind as the covers
   *  see them. */
  _outdoorReadings(s) {
    const sensors = s.outdoor_sensors || {};
    const kpis = this._kpis([
      ["od_temperature", s.outdoor_temperature, " °C", 1],
      ["od_humidity", s.outdoor_humidity, " %", 0],
      ["od_dew_point", s.outdoor_dew_point, " °C", 1],
      ["od_air", s.outdoor_air, "/6", 0],
      ["od_noise", s.outdoor_noise, " dB", 0],
      ["od_light", sensors.illuminance?.[0]?.value, " lx", 0],
      ["od_solar", sensors.solar?.[0]?.value, " W", 0],
      ["od_wind", sensors.wind?.[0]?.value, " km/h", 0],
    ]);
    const lines = this._el("div", "od-lines");
    for (const [key, icon, sunny] of [
      ["illuminance", "mdi:white-balance-sunny", (v, t) => v >= t],
      ["solar", "mdi:solar-power-variant", (v, t) => v >= t],
      ["wind", "mdi:weather-windy", (v, t) => v > t],
    ]) {
      for (const item of sensors[key] || []) {
        if (typeof item.value !== "number") continue;
        const over = sunny(item.value, item.threshold);
        const name = this._hass?.states?.[item.entity_id]?.attributes?.friendly_name || item.entity_id;
        const text = this._t(`od_${key}_${over ? "over" : "under"}`, { name, threshold: this._format(item.threshold, 0) });
        lines.append(this._outdoorLine(key === "wind" && over ? "bad" : over ? "warn" : "good", icon, text));
      }
    }
    return [kpis.children.length ? kpis : this._el("div", "empty", this._t("od_nothing")), ...(lines.children.length ? [lines] : [])];
  }

  /** The next days with their type, and the weather warnings the covers follow. */
  _outdoorForecast(content, s) {
    const row = this._el("div", "alb-top");
    const days = this._card(this._t("od_forecast"), "mdi:calendar-week");
    const list = this._el("div", "od-days");
    for (const d of s.forecast || []) {
      const day = this._el("div", `od-day ${["hot", "very_hot"].includes(d.type) ? "warn" : ["cold", "cool"].includes(d.type) ? "info" : "good"}`);
      const date = d.date ? new Date(d.date).toLocaleDateString(this._hass?.locale?.language || this._hass?.language, { weekday: "short" }) : "";
      day.append(this._el("b", "", date), this._el("span", "od-high", `${this._format(this._inShownUnit(d.high), 0)}°`), this._el("small", "", d.low != null ? `${this._format(this._inShownUnit(d.low), 0)}°` : ""));
      if (d.type) day.append(this._el("span", "od-type", this._t(`od_${d.type}`)));
      list.append(day);
    }
    days.append(list.children.length ? list : this._el("div", "empty", this._t("od_no_forecast")));
    const warnings = this._card(this._t("od_warnings"), "mdi:weather-lightning-rainy");
    const items = s.weather_warnings || [];
    if (!items.length) warnings.append(this._el("div", "empty", this._t("od_no_warnings")));
    for (const w of items) {
      const line = this._el("div", `prow ${w.on ? "bad" : "good"}`);
      const body = this._el("div", "alert-body");
      body.append(this._el("div", "alert-title", this._hass?.states?.[w.entity_id]?.attributes?.friendly_name || w.entity_id));
      body.append(this._el("div", "alert-meta", this._t(w.on ? "od_warning_on" : "od_warning_off")));
      line.append(body);
      warnings.append(line);
    }
    row.append(days, warnings);
    content.append(row);
  }

  /** One line of what outdoors means now: an icon in its tone, then the text. */
  _outdoorLine(tone, icon, text) {
    const line = this._el("div", `od-line ${tone}`);
    const i = document.createElement("ha-icon");
    i.icon = icon;
    line.append(i, this._el("span", "", text));
    return line;
  }
}
