// ── Climate tab ──
// Room by room: heating, airing, condensation, insulation and the sun. The home cut open (house.js), its rooms tinted by
// the measure picked; the room clicked in a sheet with its temperature over 24 hours; every room in a table. On a phone,
// a list of the rooms stands for the house and the table. Methods of SmartComfortPanel, copied onto its prototype at
// registration.
import { asList } from "./configuration.js";
import { intlLocale } from "./language.js";
import { hmFit, hmHouseSvg } from "./house.js";
import { roomKind } from "./room-kinds.js";

const CL_MEASURES = ["heating", "airing", "condensation", "insulation", "sun"];
const CL_ICONS = { heating: "mdi:radiator", airing: "mdi:window-open-variant", condensation: "mdi:water-percent", insulation: "mdi:home-thermometer-outline", sun: "mdi:white-balance-sunny" };
// Condensation margin (°C above the dew point): a risk below the first, fine from the second (the bar full).
const CL_MARGIN_RISK = 2;
const CL_MARGIN_FULL = 8;
// A room losing its warmth this many times faster than the best one is told so.
const CL_FASTER = 2;
const CL_HISTORY_MS = 10 * 60000;

export class SmartComfortPanelClimate {

  _renderClimate(content) {
    const s = this._status;
    if (!this._hasStatus(content)) return;
    const rooms = s.rooms || [];
    if (!rooms.length) {
      this._renderStart(content);
      return;
    }
    this._clMeasure ??= "heating";
    if (!rooms.some((r) => r.room_id === this._clRoom)) this._clRoom = this._clFirst(rooms).room_id;
    const grid = this._el("div", "clim");
    grid.append(this._clHouse(s, rooms), this._clSheet(s, rooms));
    content.append(grid, this._clTable(s, rooms));
  }

  /** The room shown first: the one with the most to say, else the first. */
  _clFirst(rooms) {
    const weight = (r) => CL_MEASURES.reduce((n, key) => n + ({ bad: 3, warn: 2, info: 1 }[this._clOf(r, key).tone] || 0), 0);
    return rooms.reduce((best, r) => (weight(r) > weight(best) ? r : best), rooms[0]);
  }

  _clDegrees(value, digits = 1) {
    return `${this._format(value, digits)} °C`;
  }

  /** A measure of a room: its text, a line under it, its tone and how full its bar is (0 to 100). */
  _clOf(r, key) {
    return { heating: () => this._clHeating(r), airing: () => this._clAiring(r), condensation: () => this._clCondensation(r), insulation: () => this._clInsulation(r), sun: () => this._clSun(r) }[key]();
  }

  _clHeating(r) {
    if (r.eta) {
      const text = this._t("cl_to", { t: this._clDegrees(r.eta.target), left: this._ovDuration(Math.max(1, r.eta.minutes)) });
      const gap = Math.abs(r.eta.target - r.temperature);
      return { text, sub: this._t(r.eta.mode === "cool" ? "cl_cools" : "cl_heats"), tone: r.eta.mode === "cool" ? "info" : "heat", fill: Math.max(5, 100 - gap * 25) };
    }
    if (!r.heated) return { text: this._t("cl_no_heater"), sub: "", tone: "idle", fill: 0 };
    if (typeof r.setpoint !== "number") return { text: this._t("cl_off"), sub: "", tone: "idle", fill: 0 };
    const set = this._t("cl_set", { t: this._clDegrees(r.setpoint) });
    if (r.heating_now) return { text: this._t("cl_heats"), sub: set, tone: "heat", fill: 80 };
    return { text: set, sub: this._t("cl_rests"), tone: "idle", fill: 100 };
  }

  _clAiring(r) {
    const co2 = typeof r.co2 === "number" ? `${this._format(r.co2, 0)} ppm` : "";
    if (!r.airing?.advice) return { text: "–", sub: co2, tone: "idle", fill: 0 };
    const why = r.airing.reason ? this._t(`cl_why_${r.airing.reason}`) : "";
    const tone = { open: "info", keep_open: "info", close: "warn" }[r.airing.advice] || "idle";
    return { text: this._t(`rm_advice_${r.airing.advice}`), sub: [why, co2].filter(Boolean).join(" · "), tone, fill: tone === "idle" ? 15 : 85 };
  }

  _clCondensation(r) {
    if (typeof r.dew_margin !== "number") return { text: "–", sub: "", tone: "idle", fill: 0 };
    const tone = r.dew_margin <= 0 ? "bad" : r.dew_margin < CL_MARGIN_RISK ? "warn" : "good";
    const text = r.dew_margin <= 0 ? this._t("cl_condenses") : this._t("cl_margin", { t: this._clDegrees(r.dew_margin) });
    const sub = r.surface_measured ? this._t("cl_surface", { t: this._clDegrees(r.surface) }) : this._t("cl_dew", { t: this._clDegrees(r.dew_point) });
    return { text, sub, tone, fill: Math.min(100, Math.max(4, (r.dew_margin / CL_MARGIN_FULL) * 100)) };
  }

  _clInsulation(r) {
    if (!r.insulation) return { text: this._t(r.heated ? "cl_learning" : "cl_unknown"), sub: this._t(r.heated ? "cl_learning_sub" : "cl_no_heater"), tone: "idle", fill: 0 };
    const sub = typeof r.loss_now === "number" ? this._t("cl_loses", { t: `${this._format(r.loss_now, 2)} °C/h` }) : "";
    const tone = { good: "good", average: "plain", poor: "bad" }[r.insulation];
    // The loss at which the bar is empty: twice the limit of « average » (0.04 an hour).
    return { text: this._t(`cl_ins_${r.insulation}`), sub, tone, fill: Math.max(6, 100 - (r.loss / 0.08) * 100) };
  }

  _clSun(r) {
    if (!r.sun_known) return { text: "–", sub: this._t("cl_no_facade"), tone: "idle", fill: 0 };
    const now = r.sunlit ? this._t("cl_sun_now") : r.sun_minutes ? this._ovDuration(r.sun_minutes) : this._t("cl_sun_none");
    if (typeof r.sun_gain !== "number") return { text: r.sunlit || r.sun_minutes ? this._t("cl_sun_unknown") : "–", sub: now, tone: "idle", fill: 0 };
    return { text: `+${this._clDegrees(r.sun_gain)}`, sub: now, tone: r.sun_gain >= 0.5 ? "sun" : "idle", fill: Math.min(100, (r.sun_gain / 2) * 100) };
  }

  /** What to do for a room, in a sentence. */
  _clTip(r, rooms) {
    if (typeof r.dew_margin === "number" && r.dew_margin < CL_MARGIN_RISK) return this._t(r.airing?.advice === "open" ? "cl_tip_damp_air" : "cl_tip_damp");
    if (r.airing?.advice === "open") return this._t("cl_tip_open");
    if (r.airing?.advice === "close") return this._t("cl_tip_close");
    const known = rooms.filter((x) => typeof x.loss === "number" && x.loss > 0);
    const best = known.length > 1 ? known.reduce((a, b) => (b.loss < a.loss ? b : a)) : null;
    if (best && r.insulation === "poor" && r.loss / best.loss >= CL_FASTER) return this._t("cl_tip_loss", { n: this._format(r.loss / best.loss, 1), room: best.name });
    if (r.sunlit) return this._t("cl_tip_sun");
    return this._t("cl_tip_none");
  }

  _clPick(roomId) {
    this._clRoom = roomId;
    this._renderTab();
    // On a phone, or a narrow page, the sheet is under the list or the house
    const sheet = this.shadowRoot?.querySelector?.(".clim-sheet");
    if (sheet && this.clientWidth < 1000) sheet.scrollIntoView?.({ behavior: "smooth", block: "nearest" });
  }

  // The house.

  /** The levels, from top to bottom: Home Assistant's floors, else guessed (bedrooms and bathrooms upstairs, the
   *  annexes that are cellars under the ground). */
  _clFloors(rooms) {
    const conf = this._config.options.rooms || [];
    const levels = new Map();
    const floorOf = (r) => {
      const area = this._hass.areas?.[conf.find((c) => c.name === r.name)?.area];
      return area?.floor_id ? this._hass.floors?.[area.floor_id] : undefined;
    };
    const known = rooms.some(floorOf);
    for (const r of rooms) {
      const kind = roomKind(this, r);
      const upstairs = ["bedroom", "kids", "bathroom"].includes(kind) ? 1 : kind === "cellar" ? -1 : 0;
      const level = known ? (floorOf(r)?.level ?? 0) : upstairs;
      if (!levels.has(level)) levels.set(level, []);
      levels.get(level).push({ ...r, kind });
    }
    // Everything upstairs: that is the ground floor.
    if (!known && !levels.has(0) && levels.has(1)) {
      levels.set(0, levels.get(1));
      levels.delete(1);
    }
    return [...levels].sort((a, b) => b[0] - a[0]).map(([level, list]) => ({ under: level < 0, rooms: list }));
  }

  _clHouse(s, rooms) {
    const card = this._el("div", "card clim-house");
    const picks = this._el("div", "clim-picks");
    for (const key of CL_MEASURES) {
      const on = key === this._clMeasure;
      const b = this._el("button", `pill clim-pick${on ? " on" : ""}`);
      b.type = "button";
      b.setAttribute("aria-pressed", String(on));
      const i = document.createElement("ha-icon");
      i.icon = CL_ICONS[key];
      b.append(i, this._el("span", "", this._t(`cl_${key}`)));
      b.addEventListener("click", () => {
        this._clMeasure = key;
        this._renderTab();
      });
      picks.append(b);
    }
    card.append(picks);

    const water = s.water_heater;
    const urgent = (r) => ({ bad: 3, warn: 2, info: 1 })[this._clOf(r, this._clMeasure).tone] || (r.room_id === this._clRoom ? 0.5 : 0);
    const floors = this._clFloors(rooms).map((f) => ({ ...f, rooms: hmFit(f.rooms, urgent) }));
    if (water && !floors.some((f) => f.rooms.some((r) => r.kind === "cellar"))) floors.push({ under: true, rooms: [{ kind: "cellar", water: true }] });
    const lit = (r) => Object.keys(r.lights || {}).some((e) => this._hass.states?.[e]?.state === "on");
    const drawn = hmHouseSvg({
      floors: floors.map((f) => ({ under: f.under, rooms: f.rooms.map((r) => ({ ...r, type: r.type === "more" ? "more" : r.kind, on: r.water || lit(r), heat: r.water ? null : !!r.heating_now })) })),
      style: this._config.options.house || "country",
      night: Boolean(this._hass.themes?.darkMode),
      water: true,
      u: "cl",
      label: this._t("cl_house"),
    });
    const box = this._el("div", "clim-cut");
    box.innerHTML = drawn.svg;
    box.style.aspectRatio = String(drawn.ratio);
    const at = (el, p) => {
      for (const side of ["left", "top", "width", "height"]) el.style[side] = `${p[side]}%`;
      return el;
    };
    if (typeof s.outdoor_temperature === "number") {
      const out = this._el("div", "clim-tag clim-out");
      out.append(this._el("small", "", this._t("outdoor")), this._el("b", "", this._clDegrees(s.outdoor_temperature)));
      box.append(out);
    }
    let tank = null;
    for (const p of drawn.places) {
      if (p.room.type === "cellar") tank ??= p;
      if (p.room.water) continue;
      if (p.room.type === "more") {
        box.append(at(this._el("div", "clim-more", `+${p.room.n}`), p));
        continue;
      }
      const r = p.room;
      const m = this._clOf(r, this._clMeasure);
      const b = at(this._el("button", `clim-room t-${m.tone}${r.room_id === this._clRoom ? " on" : ""}`), p);
      b.type = "button";
      b.setAttribute("aria-pressed", String(r.room_id === this._clRoom));
      const tag = this._el("span", "clim-tag");
      const first = this._el("span", "clim-name", r.name);
      if (typeof r.temperature === "number") first.append(this._el("b", "", ` ${this._clDegrees(r.temperature)}`));
      tag.append(first, this._el("span", "clim-value", m.text));
      b.append(tag);
      b.addEventListener("click", () => this._clPick(r.room_id));
      box.append(b);
    }
    if (water && tank) box.append(at(this._clWater(water, "clim-water"), { left: tank.left + tank.width * 0.69, top: tank.top + 1, width: tank.width * 0.3, height: tank.height - 2 }));
    card.append(box, this._clList(s, rooms));
    return card;
  }

  /** The water heater: its temperature and what it does; a click opens its more-info. */
  _clWater(water, cls) {
    const b = this._el("button", cls);
    b.type = "button";
    const tag = this._el("span", "clim-tag");
    const first = this._el("span", "clim-name", this._t("cl_water"));
    if (typeof water.temperature === "number") first.append(this._el("b", "", ` ${this._clDegrees(water.temperature, 0)}`));
    tag.append(first);
    const below = typeof water.target === "number" && typeof water.temperature === "number" && water.temperature < water.target - 5;
    const [text, tone] =
      water.state === "off" ? [this._t("cl_off"), "idle"]
      : water.state === "away" ? [this._t("cl_water_away"), "idle"]
      : water.state === "unavailable" ? [this._t("cl_unavailable"), "warn"]
      : typeof water.target !== "number" ? ["", "idle"]
      : [this._t("cl_set", { t: this._clDegrees(water.target, 0) }), below ? "heat" : "good"];
    if (text) tag.append(this._el("span", `clim-value t-${tone}`, text));
    b.append(tag);
    b.addEventListener("click", () => this._moreInfo(water.entity_id));
    return b;
  }

  /** The phone's list: a line per room with the measure picked, then the water heater. */
  _clList(s, rooms) {
    const list = this._el("div", "clim-list");
    for (const r of rooms) {
      const m = this._clOf(r, this._clMeasure);
      const b = this._el("button", `clim-line t-${m.tone}${r.room_id === this._clRoom ? " on" : ""}`);
      b.type = "button";
      const text = this._el("span", "clim-line-text");
      text.append(this._el("span", "clim-line-name", r.name), this._el("span", "clim-value", m.text));
      b.append(text);
      if (typeof r.temperature === "number") b.append(this._el("b", "", this._clDegrees(r.temperature)));
      b.addEventListener("click", () => this._clPick(r.room_id));
      list.append(b);
    }
    if (s.water_heater) list.append(this._clWater(s.water_heater, "clim-line"));
    return list;
  }

  // The room's sheet.

  _clSheet(s, rooms) {
    const r = rooms.find((x) => x.room_id === this._clRoom);
    const card = this._el("div", "card clim-sheet");
    const head = this._el("div", "clim-head");
    head.append(this._el("h2", "", r.name));
    if (typeof r.temperature === "number") head.append(this._el("b", "", this._clDegrees(r.temperature)));
    card.append(head);
    const values = [
      typeof r.humidity === "number" ? `${this._format(r.humidity, 0)} %` : "",
      typeof r.co2 === "number" ? `${this._format(r.co2, 0)} ppm` : "",
    ].filter(Boolean);
    if (values.length) card.append(this._el("div", "clim-sub", values.join(" · ")));
    for (const key of CL_MEASURES) {
      const m = this._clOf(r, key);
      const row = this._el("div", `clim-row t-${m.tone}`);
      const line = this._el("div", "clim-row-line");
      line.append(this._el("span", "", this._t(`cl_${key}`)), this._el("span", "clim-value", m.text));
      const bar = this._el("div", "clim-bar");
      const fill = this._el("i");
      fill.style.width = `${Math.round(m.fill)}%`;
      bar.append(fill);
      row.append(line, bar);
      if (m.sub) row.append(this._el("small", "", m.sub));
      card.append(row);
    }
    const entity = this._clSensor(r);
    if (entity) {
      card.append(this._el("div", "clim-title", this._t("cl_24h")));
      const chart = this._el("div", "clim-chart");
      card.append(chart);
      this._clChart(chart, entity);
    }
    card.append(this._el("div", "clim-tip", this._clTip(r, rooms)));
    const link = this._el("button", "link", this._t("ov_settings"));
    link.addEventListener("click", () => this._openRoom(r.name));
    card.append(link);
    return card;
  }

  _clSensor(r) {
    return asList((this._config.options.rooms || []).find((c) => c.name === r.name)?.temperature)[0];
  }

  /** The temperature over the last 24 hours, from the recorder; kept ten minutes. Nothing without a history. */
  async _clChart(box, entity) {
    this._clHistory ??= new Map();
    let kept = this._clHistory.get(entity);
    if (!kept || Date.now() - kept.at > CL_HISTORY_MS) {
      kept = { at: Date.now(), points: this._clFetch(entity).catch(() => []) };
      this._clHistory.set(entity, kept);
    }
    const points = await kept.points;
    if (points.length < 2) {
      box.textContent = this._t("cl_no_history");
      return;
    }
    const W = 320, H = 104, end = kept.at, start = end - 86400000;
    const values = points.map((p) => p[1]);
    const low = Math.floor(Math.min(...values) - 0.3), high = Math.ceil(Math.max(...values) + 0.3);
    const x = (t) => (((t - start) / 86400000) * W).toFixed(1);
    const y = (v) => (8 + ((high - v) / (high - low)) * (H - 28)).toFixed(1);
    const path = points.map(([t, v], i) => `${i ? "L" : "M"}${x(Math.max(t, start))} ${y(v)}`).join("");
    const hour = (t) => new Date(t).toLocaleTimeString(intlLocale(this._hass), { hour: "2-digit", minute: "2-digit" });
    const mid = (low + high) / 2;
    box.innerHTML = `<svg viewBox="0 0 ${W + 34} ${H}" role="img" aria-label="${this._t("cl_24h").replace(/[&<>"]/g, "")}"><g class="clim-grid">${[low, mid, high].map((v) => `<path d="M0 ${y(v)}H${W}"/><text x="${W + 5}" y="${Number(y(v)) + 4}">${this._format(v)}°</text>`).join("")}<text x="0" y="${H - 3}">${hour(start)}</text><text x="${W / 2}" y="${H - 3}" text-anchor="middle">${hour(start + 43200000)}</text><text x="${W}" y="${H - 3}" text-anchor="end">${hour(end)}</text></g><path class="clim-curve" d="${path}L${W} ${y(values.at(-1))}"/></svg>`;
  }

  async _clFetch(entity) {
    const result = await this._hass.callWS({
      type: "history/history_during_period",
      start_time: new Date(Date.now() - 86400000).toISOString(),
      entity_ids: [entity],
      minimal_response: true,
      no_attributes: true,
      significant_changes_only: false,
    });
    const fahrenheit = this._hass.states?.[entity]?.attributes?.unit_of_measurement === "°F";
    const points = (result?.[entity] || []).map((p) => [(p.lc ?? p.lu) * 1000, Number.parseFloat(p.s)]).filter(([t, v]) => Number.isFinite(t) && Number.isFinite(v));
    // At most a point every ten minutes: the curve is 320 px wide
    const out = [];
    for (const [t, v] of points) {
      const value = fahrenheit ? ((v - 32) * 5) / 9 : v;
      if (out.length && t - out.at(-1)[0] < 600000 && t !== points.at(-1)[0]) continue;
      out.push([t, value]);
    }
    return out;
  }

  // The table.

  _clTable(s, rooms) {
    const card = this._card(this._t("cl_table"), "mdi:floor-plan");
    card.classList.add("clim-table");
    const filter = this._el("span", "seg");
    for (const [key, on] of [["ov_all", !this._clWatch], ["ov_watch_only", !!this._clWatch]]) {
      const b = this._el("button", `pill${on ? " on" : ""}`, this._t(key));
      b.type = "button";
      b.setAttribute("aria-pressed", String(on));
      b.addEventListener("click", () => {
        this._clWatch = key === "ov_watch_only";
        this._renderTab();
      });
      filter.append(b);
    }
    card.children[0]?.append(this._el("span", "grow"), filter);
    const watch = (r) => CL_MEASURES.some((key) => ["bad", "warn", "info"].includes(this._clOf(r, key).tone));
    const shown = this._clWatch ? rooms.filter(watch) : rooms;
    if (!shown.length) {
      card.append(this._el("div", "help", this._t("ov_all_good")));
      return card;
    }
    const table = this._el("table");
    const head = this._el("tr");
    for (const label of ["cl_room", ...CL_MEASURES.map((k) => `cl_${k}`)]) {
      const th = this._el("th", "", this._t(label));
      th.setAttribute("scope", "col");
      head.append(th);
    }
    const thead = this._el("thead");
    thead.append(head);
    const body = this._el("tbody");
    for (const r of shown) {
      const row = this._el("tr", r.room_id === this._clRoom ? "on" : "");
      const th = this._el("th");
      th.setAttribute("scope", "row");
      const name = this._el("button", "clim-link", r.name);
      name.type = "button";
      th.append(name, this._el("small", "", [typeof r.temperature === "number" ? this._clDegrees(r.temperature) : "", typeof r.humidity === "number" ? `${this._format(r.humidity, 0)} %` : ""].filter(Boolean).join(" · ")));
      row.append(th);
      for (const key of CL_MEASURES) {
        const m = this._clOf(r, key);
        const td = this._el("td", `t-${m.tone}`);
        td.append(this._el("span", "clim-value", m.text), this._el("small", "", m.sub));
        row.append(td);
      }
      row.addEventListener("click", () => this._clPick(r.room_id));
      body.append(row);
    }
    table.append(thead, body);
    const scroll = this._el("div", "clim-scroll");
    scroll.append(table);
    card.append(scroll);
    return card;
  }
}
