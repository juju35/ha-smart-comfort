// ── Climate tab ──
// Room by room: heating, airing, condensation, insulation and the sun. The home cut open (house.js), its rooms tinted by
// the measure picked; the room clicked in a sheet with its temperature over 24 hours; every room in a table. On a phone,
// a list of the rooms stands for the house and the table. Methods of SmartComfortPanel, copied onto its prototype at
// registration.
import { ccCarImage, ccCarOf } from "./catalogue.js";
import { DOMAIN } from "./constants.js";
import { clTooTall } from "./house-fit.js";
import { asList } from "./configuration.js";
import { intlLocale } from "./language.js";
import { roomKind, roomKnown } from "./room-kinds.js";
import { clPlace, clSaid } from "./room-places.js";

const CL_MEASURES = ["heating", "airing", "condensation", "insulation", "sun"];
const CL_ICONS = { heating: "mdi:radiator", airing: "mdi:window-open-variant", condensation: "mdi:water-percent", insulation: "mdi:home-thermometer-outline", sun: "mdi:white-balance-sunny" };
// Condensation margin (°C above the dew point): the bar full from here. At risk below the threshold of its alert.
const CL_MARGIN_FULL = 8;
// A room losing its warmth this many times faster than the best one is told so.
const CL_FASTER = 2;
const CL_HISTORY_MS = 10 * 60000;
// A failed history, or the houses' file, is asked again after this long.
const CL_RETRY_MS = 60000;
// Drawn upstairs, under the ground, else on the ground floor, when Home Assistant doesn't say.
const CL_LEVELS = { bedroom: 1, baby: 1, kids: 1, teen: 1, guest: 1, bathroom: 1, toilet: 1, cellar: -1 };
// The shape of a room under the roof.
const CL_ROOF = '<svg class="roof" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="M50 0L100 100H0Z"/></svg>';
const HM_ROOMS_A_LEVEL = 4;
/** A crowded level spread over rows of at most four rooms, in their order: every room is drawn, wide enough for its label. */
const hmRows = (floor) => {
  const rows = Math.ceil(floor.rooms.length / HM_ROOMS_A_LEVEL);
  const cut = (k) => Math.round((k * floor.rooms.length) / rows);
  return Array.from({ length: rows }, (_, k) => ({ ...floor, rooms: floor.rooms.slice(cut(k), cut(k + 1)) }));
};
// A measure that calls for something: a tone to watch, or a window to open. Cooling down or airing already is not.
const clUrgency = (m) => (m.tone === "bad" ? 3 : m.tone === "warn" ? 2 : m.act ? 1 : 0);
const clWatch = (m) => m.tone === "bad" || m.tone === "warn" || !!m.act;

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
    this._clFit = () => {
      const [house, yard] = this._clBoxes;
      const short = clTooTall(house, yard, { short: !!this._clShort, spare: this._clArt?.spare });
      if (!house?.isConnected || short === !!this._clShort) return;
      this._clShort = short;
      house.replaceChildren();
      this._clRooms(house, s, rooms);
    };
    this._clFit();
  }

  /** Drawn aside and brought to the page (keep-drawn.js): the house measured there, its drawing in its place. */
  _clSettle(content) {
    for (const held of content.querySelectorAll(".clim-held")) held.replaceWith(held.scNode);
    this._clBoxes = [content.querySelector(".clim-cut:not(.clim-yard)"), content.querySelector(".clim-yard")];
    this._clFit?.();
  }

  /** The room shown first: the one with the most to say, else the first. */
  _clFirst(rooms) {
    const weight = (r) => CL_MEASURES.reduce((n, key) => n + clUrgency(this._clOf(r, key)), 0);
    return rooms.reduce((best, r) => (weight(r) > weight(best) ? r : best), rooms[0]);
  }

  _clDegrees(value, digits = 1, difference = false) {
    return this._degrees(value, digits, difference);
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
    return { text: this._t(`rm_advice_${r.airing.advice}`), sub: [why, co2].filter(Boolean).join(" · "), tone, act: r.airing.advice === "open", fill: tone === "idle" ? 15 : 85 };
  }

  /** The margin under which condensation is a risk in a room: its alert's threshold. */
  _clRisk(r) {
    return typeof r.dew_risk === "number" ? r.dew_risk : 2;
  }

  _clCondensation(r) {
    if (typeof r.dew_margin !== "number") return { text: "–", sub: "", tone: "idle", fill: 0 };
    const tone = r.dew_margin <= 0 ? "bad" : r.dew_margin < this._clRisk(r) ? "warn" : "good";
    const text = r.dew_margin <= 0 ? this._t("cl_condenses") : this._t("cl_margin", { t: this._clDegrees(r.dew_margin, 1, true) });
    const sub = r.surface_measured ? this._t("cl_surface", { t: this._clDegrees(r.surface) }) : this._t("cl_dew", { t: this._clDegrees(r.dew_point) });
    return { text, sub, tone, fill: Math.min(100, Math.max(4, (r.dew_margin / CL_MARGIN_FULL) * 100)) };
  }

  _clInsulation(r) {
    // Learnt in a room whose heater or air conditioner tells when it rests
    if (!r.insulation) return { text: this._t(r.learns ? "cl_learning" : "cl_unknown"), sub: this._t(r.learns ? "cl_learning_sub" : "cl_no_heater"), tone: "idle", fill: 0 };
    const sub = typeof r.loss_now === "number" ? this._t("cl_loses", { t: `${this._clDegrees(r.loss_now, 2, true)}/h` }) : "";
    const tone = { good: "good", average: "plain", poor: "bad" }[r.insulation];
    // The loss at which the bar is empty: twice the limit of « average » (0.04 an hour).
    return { text: this._t(`cl_ins_${r.insulation}`), sub, tone, fill: Math.max(6, 100 - (r.loss / 0.08) * 100) };
  }

  _clSun(r) {
    if (!r.sun_known) return { text: "–", sub: this._t("cl_no_facade"), tone: "idle", fill: 0 };
    const now = r.sunlit ? this._t("cl_sun_now") : r.sun_minutes ? this._ovDuration(r.sun_minutes) : this._t("cl_sun_none");
    if (typeof r.sun_gain !== "number") return { text: r.sunlit || r.sun_minutes ? this._t("cl_sun_unknown") : "–", sub: now, tone: "idle", fill: 0 };
    return { text: `+${this._clDegrees(r.sun_gain, 1, true)}`, sub: now, tone: r.sun_gain >= 0.5 ? "sun" : "idle", fill: Math.min(100, (r.sun_gain / 2) * 100) };
  }

  /** What to do for a room, in a sentence. */
  _clTip(r, rooms) {
    if (typeof r.dew_margin === "number" && r.dew_margin < this._clRisk(r)) return this._t(r.airing?.advice === "open" ? "cl_tip_damp_air" : "cl_tip_damp");
    if (r.airing?.advice === "open") return this._t("cl_tip_open");
    if (r.airing?.advice === "close") return this._t("cl_tip_close");
    const known = rooms.filter((x) => typeof x.loss === "number" && x.loss > 0);
    const best = known.length > 1 ? known.reduce((a, b) => (b.loss < a.loss ? b : a)) : null;
    if (best && r.insulation === "poor" && r.loss / best.loss >= CL_FASTER) return this._t("cl_tip_loss", { n: this._format(r.loss / best.loss, 1), room: best.name });
    // The sun on the facade is worth a word when the weather or the room's own gain confirms it
    if (r.sunlit && (r.sun_sure || r.sun_gain >= 0.5)) return this._t("cl_tip_sun");
    return this._t("cl_tip_none");
  }

  _clPick(roomId) {
    this._clRoom = roomId;
    this._renderTab();
    // The sheet brought into view when it isn't: under the house or the list on a narrow page, above the table
    const sheet = this.shadowRoot?.querySelector?.(".clim-sheet");
    const top = sheet?.getBoundingClientRect?.().top;
    if (top !== undefined && (top < 60 || top > globalThis.innerHeight * 0.6)) sheet.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // The house.

  /** The levels, from top to bottom: Home Assistant's floors, by their level (optional there: else by what their rooms
   *  are). Without floors, the bedrooms and bathrooms upstairs, the annexes that are cellars under the ground.
   *  `rooms`: { name, area, kind, known (is it told, or picked), basement }, in the order of the settings. */
  _clLevels(rooms) {
    const guess = (r) => CL_LEVELS[r.kind] ?? 0;
    const floors = new Map();
    const loose = [];
    for (const r of rooms) {
      const floor = this._hass.floors?.[this._hass.areas?.[r.area]?.floor_id];
      if (!floor) loose.push(r);
      else if (floors.has(floor.floor_id)) floors.get(floor.floor_id).rooms.push(r);
      else floors.set(floor.floor_id, { name: floor.name || "", level: floor.level, rooms: [r] });
    }
    const levels = [...floors.values()];
    for (const f of levels) f.level ??= f.rooms.reduce((sum, r) => sum + guess(r), 0) / f.rooms.length;
    // A room on no floor goes on the one that suits it, else on the closest to the ground
    const known = levels.length > 0;
    for (const r of loose) {
      let f = levels.find((x) => Math.round(x.level) === guess(r));
      if (!f && known) f = levels.reduce((a, b) => (Math.abs(b.level) < Math.abs(a.level) ? b : a));
      if (f) f.rooms.push(r);
      else levels.push({ name: "", level: guess(r), rooms: [r] });
    }
    // Everything upstairs: that is the ground floor.
    if (!known && !levels.some((f) => f.level === 0)) for (const f of levels) if (f.level === 1) f.level = 0;
    return clPlace(
      levels.sort((a, b) => b.level - a.level).map((f) => ({ name: f.name, under: f.level <= -0.5, rooms: f.rooms })),
      rooms.map((r) => r.name),
      (r) => ({ id: r.name, kind: r.kind, loose: loose.includes(r), basement: clSaid(r.known && r.kind, r.basement) })
    );
  }

  /** The rooms of the status in the house, by level, and outside; those left out go once placed (a floor stays where it is). */
  _clPlaced(rooms) {
    const conf = this._config.options.rooms || [];
    const at = (r) => conf.findIndex((c) => c.name === r.name);
    const placed = rooms
      .map((room) => ({ ...room, kind: roomKind(this, room), known: roomKnown(this, room), area: conf[at(room)]?.area, basement: conf[at(room)]?.basement, hidden: conf[at(room)]?.hidden, car: this._garageCar(roomKind(this, room), conf[at(room)]) }))
      .sort((a, b) => at(a) - at(b));
    const { levels, outside } = this._clLevels(placed);
    const shown = (own) => own.filter((r) => !r.hidden);
    return { floors: levels.map(({ under, rooms: own }) => ({ under, rooms: shown(own) })).filter((f) => f.rooms.length), outside: shown(outside) };
  }

  /** The houses' drawings, a file of their own (src/smart-comfort-houses): fetched when the tab, or the settings,
   *  is first opened, next to the panel's and with its version. Until then an empty frame; the list of the rooms when it can't be had. */
  _clLoad() {
    if (this._clDraw || this._clLoading) return;
    this._clLoading = true;
    const panel = this.panel?.config?._panel_custom?.module_url || `/${DOMAIN}_static/smart-comfort-panel.js`;
    const tries = this._clTries || 0;
    const url = panel.replace("smart-comfort-panel.js", "smart-comfort-houses.js") + (tries ? `${panel.includes("?") ? "&" : "?"}retry=${tries}` : "");
    const drawn = () => {
      if (this._tab === "climate_tab") this._renderTab();
      // The settings keep their forms as they are: only the pictures come in
      else if (this._tab === "settings") this._ilPaint(this.shadowRoot);
    };
    import(url).then(
      (houses) => {
        this._clDraw = houses.hmHouseSvg;
        this._clDrawRoom = houses.hmRoomSvg;
        this._clDrawYard = houses.hmYardSvg;
        drawn();
      },
      () => {
        this._clTries = tries + 1;
        setTimeout(() => {
          this._clLoading = false;
          this._clLoad();
        }, CL_RETRY_MS);
        drawn();
      }
    );
  }

  _clHouse(s, rooms) {
    this._clLoad();
    const card = this._el("div", `card clim-house${!this._clDraw && this._clTries ? " no-art" : ""}`);
    const picks = this._el("div", "clim-picks");
    for (const key of CL_MEASURES) {
      const on = key === this._clMeasure;
      const b = this._el("button", `pill clim-pick${on ? " on" : ""}`);
      b.type = "button";
      b.setAttribute("aria-pressed", String(on));
      b.dataset.focus = `measure-${key}`;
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

    const box = this._el("div", "clim-cut");
    card.append(box);
    if (this._clDraw) this._clRooms(box, s, rooms);
    this._clBoxes = [box, null];
    const { outside } = this._clPlaced(rooms);
    if (outside.length && this._clDrawYard) {
      const yard = this._el("div", "clim-cut clim-yard");
      this._clYard(yard, outside);
      this._clBoxes[1] = yard;
      card.append(this._el("h3", "clim-outside", this._t("il_out")), yard);
    }
    card.append(this._clList(s, rooms));
    return card;
  }

  /** The house in its frame, a button over each room, the water heater in its cellar. */
  _clRooms(box, s, rooms) {
    const water = s.water_heater;
    const floors = this._clPlaced(rooms).floors.flatMap(hmRows);
    // A cellar left out of the house does not come back for its tank
    if (water && !rooms.some((r) => roomKind(this, r) === "cellar")) {
      // Beside what is in the basement already, where a place is left
      const tank = { kind: "cellar", water: true };
      const low = floors.findLast((f) => f.under && f.rooms.length < HM_ROOMS_A_LEVEL);
      if (low) low.rooms.push(tank);
      else floors.push({ under: true, rooms: [tank] });
    }
    // Every room left out: the list alone
    if (!floors.length) {
      box.remove?.();
      return;
    }
    const look = this._config.options.house || "juju35";
    const spec = {
      floors: floors.map((f) => ({ under: f.under, rooms: f.rooms.map((r) => ({ type: r.kind, on: Boolean(r.water || this._clLit(r)), heat: !r.water && !!r.heating_now, car: r.car })) })),
      style: look,
      // Wide enough for four rooms; an apartment block has neighbours, no garden
      ...(look === "apartment" ? { x0: 70, x1: 970 } : { x0: 112, x1: 928 }),
      short: !!this._clShort,
      rh: 156,
      night: Boolean(this._hass.themes?.darkMode),
      u: "cl",
      label: this._t("cl_house").replace(/[&<>"]/g, ""),
    };
    this._clArt = this._clPut(box, this._clArt, spec, this._clDraw);
    const drawn = this._clArt;
    const all = floors.flatMap((f) => f.rooms);
    if (typeof s.outdoor_temperature === "number") {
      const out = this._el("div", "clim-tag clim-out");
      out.append(this._el("small", "", this._t("outdoor")), this._el("b", "", this._clDegrees(s.outdoor_temperature)));
      box.append(out);
    }
    let tank = null;
    for (const [i, p] of drawn.places.entries()) {
      const r = all[i];
      if (p.tank) tank ??= p;
      if (r.water) continue;
      box.append(this._clSpot(r, p));
    }
    if (water && tank) box.append(this._clAt(this._clWater(water, "clim-water"), this._clTank(tank)));
  }

  /** The car of a garage, already drawn in its place: undefined, the one of the drawing. `o`: its model and paint. */
  _garageCar(kind, o) {
    return kind === "garage" && o?.model ? ccCarImage({ ...ccCarOf(o), redraw: this._carDrawn }, 835, 279, 296) : undefined;
  }

  _clLit(r) {
    return Object.keys(r.lights || {}).some((e) => this._hass.states?.[e]?.state === "on");
  }

  /** A drawing in its frame. The same one keeps its element from one status to the next: parsed again only when it changes. */
  _clPut(box, last, spec, draw) {
    const key = JSON.stringify(spec);
    const art = last?.key === key ? last : { key, ...draw(spec) };
    if (art.node?.isConnected) {
      // In the page already: it stays there, this one only says so
      const held = this._el("i", "clim-held");
      Object.assign(held, { scLook: key, scNode: art.node });
      box.append(held);
    } else if (art.node) box.append(art.node);
    else {
      box.innerHTML = art.svg;
      art.node = box.firstElementChild;
      if (art.node) art.node.scLook = key;
    }
    box.style.aspectRatio = String(art.ratio);
    return art;
  }

  /** What is outside, on the grass under the house. */
  _clYard(box, rooms) {
    const spec = { rooms: rooms.map((r) => ({ type: r.kind, on: this._clLit(r), heat: !!r.heating_now, car: r.car })), night: Boolean(this._hass.themes?.darkMode), u: "cy", label: this._t("il_out").replace(/[&<>"]/g, "") };
    this._clYardArt = this._clPut(box, this._clYardArt, spec, this._clDrawYard);
    for (const [i, p] of this._clYardArt.places.entries()) box.append(this._clSpot(rooms[i], p));
  }

  _clAt(el, p) {
    for (const side of ["left", "top", "width", "height"]) el.style[side] = `${p[side]}%`;
    return el;
  }

  /** The button over a room of a drawing. */
  _clSpot(r, p) {
    const m = this._clOf(r, this._clMeasure);
    const b = this._clAt(this._el("button", `clim-room t-${m.tone}${r.room_id === this._clRoom ? " on" : ""}${p.loft ? " loft" : ""}`), p);
    if (p.loft) b.innerHTML = CL_ROOF;
    b.type = "button";
    b.setAttribute("aria-pressed", String(r.room_id === this._clRoom));
    const tag = this._el("span", "clim-tag");
    if (p.loft) tag.style.top = `${p.loft * 100}%`;
    const temperature = typeof r.temperature === "number" ? this._clDegrees(r.temperature) : "";
    tag.append(this._clName(r.name, temperature), this._el("span", "clim-value", m.text));
    b.title = [`${r.name} ${temperature}`.trim(), m.text].join(" · ");
    b.dataset.focus = `room-${r.room_id}`;
    b.append(tag);
    b.addEventListener("click", () => this._clPick(r.room_id));
    return b;
  }

  /** The water heater's button, over the tank of its cellar and wide enough for its label, inside the room. */
  _clTank(p) {
    const width = Math.max(p.tank.width, 0.3);
    const left = Math.min(1 - width, Math.max(0, p.tank.left + (p.tank.width - width) / 2));
    return { left: p.left + p.width * left, top: p.top + 1, width: p.width * width, height: p.height - 2 };
  }

  /** A room's name and temperature on a line: the name is what gives way when it is short. */
  _clName(name, temperature) {
    const line = this._el("span", "clim-name");
    line.append(this._el("span", "", name));
    if (temperature) line.append(this._el("b", "", ` ${temperature}`));
    return line;
  }

  /** The water heater: its temperature and what it does; a click opens its more-info. */
  _clWater(water, cls) {
    const b = this._el("button", cls);
    b.type = "button";
    b.dataset.focus = cls;
    b.dataset.entity = water.entity_id;
    const tag = this._el("span", "clim-tag");
    tag.append(this._clName(this._t("cl_water"), typeof water.temperature === "number" ? this._clDegrees(water.temperature, 0) : ""));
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

  /** A room in a line, with the measure picked. */
  _clLine(r) {
    const m = this._clOf(r, this._clMeasure);
    const b = this._el("button", `clim-line t-${m.tone}${r.room_id === this._clRoom ? " on" : ""}`);
    b.type = "button";
    b.dataset.focus = `line-${r.room_id}`;
    const text = this._el("span", "clim-line-text");
    text.append(this._el("span", "clim-line-name", r.name), this._el("span", "clim-value", m.text));
    b.append(text);
    if (typeof r.temperature === "number") b.append(this._el("b", "", this._clDegrees(r.temperature)));
    b.addEventListener("click", () => this._clPick(r.room_id));
    return b;
  }

  /** The phone's list: a line per room with the measure picked, then the water heater. */
  _clList(s, rooms) {
    const list = this._el("div", "clim-list");
    list.append(...rooms.map((r) => this._clLine(r)));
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
    link.dataset.focus = "sheet";
    link.dataset.room = r.name;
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
    const last = kept?.svg;
    if (!kept || Date.now() - kept.at > CL_HISTORY_MS) {
      const entry = { at: Date.now() };
      // Not had (the recorder isn't up yet, the connection dropped): asked again a minute later, not ten.
      entry.points = this._clFetch(entity).catch(() => {
        entry.at -= CL_HISTORY_MS - CL_RETRY_MS;
        return [];
      });
      kept = entry;
      this._clHistory.set(entity, kept);
    }
    // The curve of another reading: another chart (keep-drawn.js), showing the last one until it is there
    box.scLook = `${entity} ${kept.at}`;
    if (last) box.innerHTML = last;
    const points = (await kept.points).map(([t, v]) => [t, this._inShownUnit(v)]);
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
    box.innerHTML = kept.svg = `<svg viewBox="0 0 ${W + 34} ${H}" role="img" aria-label="${this._t("cl_24h").replace(/[&<>"]/g, "")}"><g class="clim-grid">${[low, mid, high].map((v) => `<path d="M0 ${y(v)}H${W}"/><text x="${W + 5}" y="${Number(y(v)) + 4}">${this._format(v)}°</text>`).join("")}<text x="0" y="${H - 3}">${hour(start)}</text><text x="${W / 2}" y="${H - 3}" text-anchor="middle">${hour(start + 43200000)}</text><text x="${W}" y="${H - 3}" text-anchor="end">${hour(end)}</text></g><path class="clim-curve" d="${path}L${W} ${y(values.at(-1))}"/></svg>`;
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
      b.dataset.focus = `table-${key}`;
      b.addEventListener("click", () => {
        this._clWatch = key === "ov_watch_only";
        this._renderTab();
      });
      filter.append(b);
    }
    card.children[0]?.append(this._el("span", "grow"), filter);
    const watch = (r) => CL_MEASURES.some((key) => clWatch(this._clOf(r, key)));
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
      name.dataset.focus = `row-${r.room_id}`;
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
