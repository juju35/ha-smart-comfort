// The overview's room filter, in Node: the panel file is evaluated with a tiny DOM, no browser needed.
// Run by tests/test_frontend.py (pytest), or directly: node --test tests/js/
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";

const source = readFileSync(new URL("../../custom_components/smart_comfort/frontend/smart-comfort-panel.js", import.meta.url), "utf8");

// Just enough of the DOM for the overview: elements with classes, children, text and listeners.
class El {
  constructor(tag) {
    this.tagName = tag.toUpperCase();
    this.children = [];
    this.dataset = {};
    this.attrs = {};
    this.listeners = {};
    this.className = "";
    this._text = "";
    this.classList = { add: (c) => (this.className = `${this.className} ${c}`.trim()) };
    this.style = {};
  }
  append(...nodes) {
    for (const n of nodes) this.children.push(typeof n === "string" ? new Text(n) : n);
  }
  setAttribute(k, v) {
    this.attrs[k] = String(v);
  }
  addEventListener(type, fn) {
    this.listeners[type] = fn;
  }
  set textContent(v) {
    this._text = String(v);
  }
  get textContent() {
    return this._text + this.children.map((c) => c.textContent).join("");
  }
  all(pred) {
    return [this, ...this.children.flatMap((c) => (c instanceof El ? c.all(pred) : []))].filter(pred);
  }
}
class Text {
  constructor(t) {
    this.textContent = t;
  }
}

const context = {
  HTMLElement: class {},
  customElements: { get: () => undefined, define() {}, whenDefined: () => new Promise(() => {}) },
  window: {},
  console,
  document: { createElement: (tag) => new El(tag), createTextNode: (t) => new Text(t) },
  setTimeout() {},
  clearTimeout() {},
};
vm.createContext(context);
const ctx = vm.runInContext(`${source}\n;({ SmartComfortPanel, scYamlPlan, scYamlLines })`, context);
const { SmartComfortPanel } = ctx;

const alert = (room, room_name, kind, handled = false) => ({ room, room_name, kind, value: 27, since: "2026-10-24T11:38:00+00:00", handled });
const room = (room_id, name, alerts) => ({ room_id, name, alerts, devices: {}, lights: {} });
const STATUS = {
  alerts: [alert("living", "Living", "too_hot", true), alert("living", "Living", "polluted_air"), alert("office", "Office", "too_cold")],
  snoozes: {},
  outdoor_temperature: 22.4,
  night: false,
  rooms: [room("living", "Living", ["too_hot", "polluted_air"]), room("office", "Office", ["too_cold"]), ...["a", "b", "c", "d", "e", "f"].map((id) => room(id, `Room ${id}`, []))],
  outdoors: [],
};

const overview = (selected = "", status = STATUS) => {
  const p = Object.create(SmartComfortPanel.prototype);
  p._hass = { language: "en", states: {}, entities: {} };
  p._config = { options: { rooms: [{ name: "Living" }] } };
  p._status = status;
  p._room = selected;
  p._renderTab = () => {};
  const content = new El("div");
  p._renderOverview(content);
  return { p, content };
};

test("score: the ring and the counts, a bar per room group, the alerts by severity then by the points they'd win, the rooms by type with their score", () => {
  const status = {
    ...STATUS,
    alerts: [
      { ...alert("living", "Living", "too_hot", true), severity: "info" },
      { ...alert("office", "Office", "too_cold"), severity: "warning" },
      { ...alert("cellar", "Cellar", "condensation_risk"), severity: "critical" },
    ],
    rooms: [
      { ...room("living", "Living", ["too_hot"]), type: "living_space", score_penalty: 4, temperature: 27.8 },
      { ...room("office", "Office", ["too_cold"]), type: "living_space", families: ["heating"], temperature: 16.2 },
      { ...room("bed", "Bed", []), type: "bedroom" },
      { ...room("cellar", "Cellar", ["condensation_risk"]), type: "annex", is_annex: true },
    ],
    control_enabled: true,
    control_families: { heating: true },
    holds: [{ entity_id: "climate.office", room: "office", family: "heating", kind: "boost", until: new Date(Date.now() + 40 * 60000).toISOString() }],
  };
  const { content } = overview("", status);
  const kpis = content.all((e) => e.className.startsWith("kpi ")).map((e) => e.textContent);
  // Half the living spaces' mean, half the worst — living (100 − 4) × 0.81, office 100 × 0.56, bed 100 — the annex out
  assert.equal(content.all((e) => e.className === "ring-value")[0].textContent, "67/100");
  assert.equal(content.all((e) => e.className === "score-title")[0].textContent, "2 points to watch");
  assert.deepEqual(kpis, ["1 to watch", "1 info", "1 rooms OK"]);
  // A bar per group counted (the annex left out), with its score.
  assert.deepEqual(content.all((e) => e.className === "gbar-name").map((e) => e.textContent), ["Living spaces", "Bedrooms"]);
  assert.deepEqual(content.all((e) => e.className.startsWith("gbar-score")).map((e) => e.textContent), ["67", "100"]);
  const rows = content.all((e) => e.className.startsWith("prow "));
  assert.deepEqual(rows.map((r) => r.all((e) => e.className === "alert-title")[0].textContent), ["Cellar — condensation_risk", "Office — too_cold", "Living — too_hot"]);
  assert.deepEqual(rows.map((r) => r.all((e) => e.className === "gain").map((g) => g.textContent).join("")), ["", "+18 pts", "+3 pts"]);
  // The office's heating, boosted: the time left on its button
  const act = rows[1].all((e) => e.className.startsWith("act"))[0];
  assert.match(act.textContent, /^Boost · 40 min$/);
  const groups = content.all((e) => e.className === "group").map((g) => g.all((e) => e.className === "gname")[0].textContent);
  assert.deepEqual(groups, ["Living spaces", "Bedrooms", "Annexes · not counted"]);
  const scores = content.all((e) => e.className.startsWith("gscore")).map((e) => e.textContent);
  assert.deepEqual(scores, ["67/100", "100/100"]);
  assert.deepEqual(content.all((e) => e.className.startsWith("rhold")).map((e) => e.textContent), ["Boost · 40 min"]);
  // The annex's alert: listed, out of the score
  assert.match(rows[0].all((e) => e.className === "alert-meta")[0].textContent, / · not counted$/);
});

test("three critical alerts in a room: 2, not 0, and each alert shows what the score wins back", () => {
  const alerts = ["too_hot", "co2_high", "polluted_air"].map((kind) => ({ ...alert("living", "Living", kind), severity: "critical" }));
  const status = { ...STATUS, alerts, rooms: [{ ...room("living", "Living", alerts.map((a) => a.kind)), type: "living_space" }] };
  const { content } = overview("", status);
  // 100 × 0.25 × 0.25 × 0.25; once one is over, 6
  assert.equal(content.all((e) => e.className === "ring-value")[0].textContent, "2/100");
  assert.deepEqual(content.all((e) => e.className === "gain").map((g) => g.textContent), ["+5 pts", "+5 pts", "+5 pts"]);
});

test("a room's tile unfolds its devices (target, left alone until) and a link to its settings", () => {
  const status = {
    ...STATUS,
    rooms: [{ ...room("living", "Living", []), type: "living_space", devices: { "fan.living": { target: "boost", override_until: "2026-10-24T15:20:00+00:00" } } }],
  };
  const { p, content } = overview("", status);
  const tile = content.all((e) => e.className.startsWith("rtile"))[0];
  assert.equal(tile.attrs["aria-expanded"], "false");
  assert.equal(content.all((e) => e.className === "rdetail").length, 0);
  tile.listeners.click();
  const again = new El("div");
  p._renderOverview(again);
  const detail = again.all((e) => e.className === "rdetail")[0];
  assert.ok(detail, "unfolded");
  assert.match(detail.textContent, /fan\.living.*target .*manual until/);
  let tab;
  p._goTab = (t) => (tab = t);
  p._expanded = new Set();
  p._config.options.rooms = [{ name: "Living" }];
  detail.all((e) => e.className === "link")[0].listeners.click();
  assert.equal(tab, "rooms");
  assert.ok(p._expanded.has(0), "the room opened in the Rooms tab");
});

test("device control: one pill opening a switch per family set up, partial while one is off", () => {
  const status = { ...STATUS, control_enabled: true, control_families: { climate: false, fans: true } };
  const { content } = overview("", status);
  // The first menu is the household mode's.
  const menu = content.all((e) => e.className === "more ctl")[1];
  assert.ok(menu, "a menu instead of a plain pill");
  const pill = menu.children[0];
  assert.equal(pill.className, "pill part");
  assert.match(pill.textContent, /Device control partial/);
  const rows = menu.all((e) => e.className.startsWith("crow"));
  assert.deepEqual(
    rows.map((r) => [r.textContent, r.attrs["aria-checked"]]),
    [
      ["All devices", "true"],
      ["Air conditioners", "false"],
      ["Fans", "true"],
    ],
    "the general switch, then the families set up (no purifier here)"
  );
  // The general switch off: the families greyed out, their own state kept.
  const off = overview("", { ...status, control_enabled: false }).content;
  const famRows = off.all((e) => e.className === "more ctl")[1].all((e) => e.className.startsWith("crow")).slice(1);
  assert.ok(famRows.every((r) => r.disabled));
  // No family set up: the plain pill as before.
  const plain = overview("", { ...STATUS, control_enabled: true, control_families: {} }).content;
  assert.equal(plain.all((e) => e.className === "more ctl").length, 1, "the household mode's menu only");
});

test("central heating (#151): a pill with the rooms calling for heat, opening the switch's more-info", () => {
  const pillOf = (central, demand = []) =>
    overview("", { ...STATUS, heat_demand: demand, central_heating: central }).content.all(
      (e) => e.tagName === "BUTTON" && /Central heating/.test(e.textContent)
    )[0];
  const on = pillOf({ entity_id: "switch.valve", on: true, manual: false }, ["Living room", "Bedroom"]);
  assert.equal(on.className, "pill part", "amber while on");
  assert.match(on.textContent, /Central heating on · 2 rooms/);
  assert.equal(on.title, "Living room, Bedroom");
  const off = pillOf({ entity_id: "switch.valve", on: false, manual: true });
  assert.equal(off.className, "pill");
  assert.match(off.textContent, /Central heating off · manual/);
  assert.match(pillOf({ entity_id: "switch.valve", on: null, manual: false }).textContent, /Central heating unavailable/);
  assert.equal(pillOf(null), undefined, "no pill without a central heating switch");
});

test("the overview's card does not clip its popovers (device control menu, + N OK)", () => {
  // Every family switch must stay reachable: the card around the pills lets the menu open past it.
  const rule = source.match(/\.shtop \{([^}]*)\}/)?.[1] || "";
  assert.doesNotMatch(rule, /overflow:\s*(hidden|clip)/);
});

test("household alert: one row for the living spaces too hot at once; the household mode's menu", () => {
  const status = {
    ...STATUS,
    alerts: ["a", "b", "c"].map((r, i) => ({ ...alert(r, r.toUpperCase(), "too_hot"), value: 27 + i, severity: "warning" })),
    rooms: ["a", "b", "c"].map((r) => ({ ...room(r, r.toUpperCase(), ["too_hot"]), type: "living_space" })),
    household_alerts: [{ kind: "too_hot", rooms: ["c", "b", "a"] }],
    household_mode: "auto",
    mode: "away",
  };
  const { content } = overview("", status);
  const rows = content.all((e) => e.className.startsWith("prow "));
  assert.equal(rows.length, 1);
  assert.equal(rows[0].all((e) => e.className === "alert-title")[0].textContent, "Home — Heat wave");
  assert.equal(rows[0].all((e) => e.className === "alert-meta")[0].textContent, "C 29 °C · B 28 °C · A 27 °C · one alert for 3 rooms");
  const mode = content.all((e) => e.className === "more ctl")[0];
  assert.match(mode.children[0].textContent, /^Auto · Away/);
  assert.equal(mode.children[0].className, "pill part");
  assert.deepEqual(mode.all((e) => e.className.startsWith("crow")).map((e) => e.className), ["crow on", "crow", "crow", "crow", "crow"]);
});

test("today: the day's title, its facts, its gestures to do or automatic, the expensive hours", () => {
  const status = {
    ...STATUS,
    expensive: true,
    day: {
      type: "very_hot", title: "Very hot day · 31.0 °C", high: 31, low: 18, change: 4, tomorrow_high: 33,
      actions: [{ key: "air_morning", at: "10:00", auto: false, text: "10:00 Air the rooms now" }, { key: "shade", auto: true, text: "The shutters follow the sun" }],
    },
  };
  const { content } = overview("", status);
  const card = content.all((e) => e.className === "card today")[0];
  assert.ok(card, "a My day card");
  assert.equal(card.all((e) => e.className.startsWith("alert-title"))[0].textContent, "Very hot day · 31.0 °C");
  assert.equal(card.all((e) => e.className === "alert-meta")[0].textContent, "low 18 °C · 4 °C warmer than yesterday · tomorrow 33 °C");
  assert.deepEqual(card.all((e) => e.className.startsWith("today-row")).map((r) => r.textContent), ["10:00 Air the rooms nowto do", "The shutters follow the sunautomatic"]);
  assert.match(card.all((e) => e.className === "gain")[0].textContent, /Expensive hours/);
});

test("devices in action: each device at work with its reason, the switches under them; the rooms to watch only", () => {
  const status = {
    ...STATUS,
    simulation: true,
    rooms: [
      { ...room("living", "Living", ["too_hot"]), type: "living_space", devices: { "climate.ac": { target: "cool", reason: "Cooling: the room is too warm", reason_code: "cooling" }, "fan.f": { target: "off", reason: "Nothing to do", reason_code: "idle" } } },
      { ...room("bed", "Bed", []), type: "bedroom" },
    ],
  };
  const { p, content } = overview("", status);
  const rows = content.all((e) => e.className === "active-row").map((e) => e.textContent);
  assert.deepEqual(rows, ["climate.acCooling: the room is too warm"]);
  assert.ok(content.all((e) => e.tagName === "BUTTON" && /Simulation on/.test(e.textContent)).length, "the simulation pill");
  assert.equal(content.all((e) => e.className.startsWith("rtile")).length, 2);
  p._ovWatch = true;
  const again = new El("div");
  p._renderOverview(again);
  assert.deepEqual(again.all((e) => e.className === "rname").map((e) => e.textContent), ["Living"]);
});

test("outdoors: sunshine, solar and wind against the covers' thresholds, and whether airing helps", () => {
  const p = Object.create(SmartComfortPanel.prototype);
  p._hass = { language: "en", states: { "sensor.lux": { attributes: { friendly_name: "Light" } } } };
  const status = {
    outdoor_temperature: 31.2,
    rooms: [{ airing: { advice: "keep_closed" } }, { airing: { advice: "close" } }],
    outdoor_sensors: {
      illuminance: [{ entity_id: "sensor.lux", value: 32000, threshold: 20000 }],
      solar: [],
      wind: [{ entity_id: "sensor.wind", value: 12, threshold: 40 }],
    },
  };
  const content = new El("div");
  content.append(...p._outdoorReadings(status));
  const lines = content.all((e) => e.className.startsWith("od-line ")).map((e) => e.textContent);
  assert.deepEqual(lines, ["Light: sunny (from 20,000)", "sensor.wind: calm (up to 40)"]);
  assert.ok(content.all((e) => e.className === "act-kpi").some((k) => k.textContent === "12 km/hwind"));
  assert.equal(p._outdoorAiring(status).pill, "Airing doesn't help now");
  assert.equal(p._outdoorAiring({ rooms: [{ airing: { advice: "open" } }], outdoor_air: 5 }).tone, "warn", "polluted outside");
  assert.equal(p._outdoorAiring({ rooms: [] }).pill, "", "no advice: no pill");
});

test("schedule: the week from the forecast with today's mode, the expensive hours as spans", () => {
  const p = Object.create(SmartComfortPanel.prototype);
  p._hass = { language: "en" };
  p._status = { mode: "guests", forecast: [{ date: "2026-12-21", high: 31, low: 18, type: "hot" }, { date: "2026-12-22", high: 22, type: "mild" }], expensive_ahead: [], tariff_tomorrow: { entity_id: "sensor.tomorrow", state: "Rouge", expensive: true } };
  const week = p._scheduleWeek();
  assert.equal(week.children.length, 2);
  assert.match(week.children[0].textContent, /Hot31° \/ 18°Guests/);
  assert.match(week.children[1].textContent, /AutoRouge$/, "ahead, unknown: presence decides; tomorrow's tariff");
  assert.equal(week.children[1].all((e) => e.className === "sched-tariff expensive").length, 1);
  const line = p._timeline([{ key: "tariff", group: "energy", icon: "mdi:cash-clock", spans: [["06:00", "08:00"], ["17:00", "20:00"]], ahead: [["21:00", "24:00"]] }]);
  const bar = line.all((e) => e.className === "tl-bar tariff")[0];
  assert.equal(bar.all((e) => e.className === "tl-seg").length, 2);
  assert.equal(bar.all((e) => e.className === "tl-seg ahead").length, 1, "the likely rest of today");
  assert.ok(line.all((e) => e.className === "tl-group")[0].textContent === "Energy");
});

test("tab header: its name, state and help, its controls, then what goes under them", () => {
  const p = Object.create(SmartComfortPanel.prototype);
  p._hass = { language: "en" };
  const figures = new El("div");
  figures.textContent = "22";
  const below = new El("div");
  const card = p._tabHeader("schedule", { pill: "Quiet night", help: "When", actions: [figures], below: [below] });
  assert.equal(card.className, "card tabhead");
  assert.equal(card.textContent, "ScheduleQuiet nightWhen22");
  assert.equal(card.children[1], below);
  assert.equal(p._tabHeader("activity").all((e) => e.className === "shpill").length, 0, "no state: no pill");
});

test("rooms header: how many rooms to watch and how many are fine, the annexes apart", () => {
  const p = Object.create(SmartComfortPanel.prototype);
  p._hass = { language: "en" };
  const state = (...rooms) => {
    p._status = { rooms };
    return p._roomsState();
  };
  assert.equal(state({ alerts: [] }, { alerts: ["co2_high"] }, { alerts: ["too_cold"], is_annex: true }).pill, "1 to watch · 1 rooms OK");
  assert.equal(state({ alerts: ["co2_high"] }).pill, "1 to watch");
  assert.deepEqual({ ...state({ alerts: [] }, { alerts: [] }) }, { tone: "good", pill: "2 rooms OK" });
  assert.equal(state().pill, undefined);
});

test("schedule header: the quiet window under way, over midnight too, the night first", () => {
  const p = Object.create(SmartComfortPanel.prototype);
  p._hass = { language: "en" };
  const at = (minutes) => {
    const t = (((new Date().getHours() * 60 + new Date().getMinutes() + minutes) % 1440) + 1440) % 1440;
    return `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}:00`;
  };
  const [start, end] = [at(-120), at(120)];
  const row = (key, from, to) => ({ key, start: from, end: to });
  assert.equal(p._scheduleNow([row("quiet", start, end), row("night", start, end)]).pill, `Quiet night · ${start.slice(0, 5)}–${end.slice(0, 5)}`);
  assert.deepEqual({ ...p._scheduleNow([row("quiet", at(60), at(120)), row("night", null, null)]) }, {});
});

test("room devices: a line each with what it does now and why, its settings once unfolded", () => {
  const p = Object.create(SmartComfortPanel.prototype);
  p._hass = { language: "en", states: { "climate.ac": { attributes: { friendly_name: "AC" } } } };
  p._config = { defaults: { control: {} } };
  p._draft = {};
  p._openSections = new Set();
  p._renderTab = () => {};
  p._effectiveControl = () => ({});
  p._climateSchema = () => [];
  p._deviceForm = () => new El("ha-form");
  const list = () => {
    const body = new El("div");
    p._deviceList(body, { climate: ["climate.ac", { entity_id: "" }] }, "climate", 0, { devices: { "climate.ac": { reason: "Cooling: the room is too warm" } } });
    return body;
  };
  const body = list();
  assert.deepEqual(body.all((e) => e.className === "dev-head").map((e) => e.textContent), ["ACCooling: the room is too warm", "Air conditioner"]);
  assert.equal(body.all((e) => e.tagName === "HA-FORM").length, 1, "only the new device is unfolded");
  body.all((e) => e.className === "dev-head")[0].listeners.click();
  assert.equal(list().all((e) => e.tagName === "HA-FORM").length, 2);
});

test("settings rows: a row per field, grids unfolded, a section's values under its name", () => {
  const p = Object.create(SmartComfortPanel.prototype);
  p._hass = { language: "en" };
  p._forms = [];
  p._changed = () => {};
  let out;
  const schema = [
    { name: "enabled", selector: { boolean: {} } },
    { type: "grid", name: "", schema: [{ name: "a", selector: { number: {} } }, { name: "b", selector: { number: {} } }] },
    { type: "expandable", name: "climate", title: "Air conditioners", schema: [{ name: "cool_above", selector: { number: {} } }] },
    { type: "expandable", name: "", flatten: true, title: "Advanced", schema: [{ name: "url", selector: { text: {} } }] },
  ];
  const box = p._rows(schema, { enabled: true, climate: { cool_above: 26 } }, (v) => (out = v), (f) => f.title || f.name, () => "help");
  const rows = box.all((e) => e.className === "srow");
  assert.deepEqual(rows.map((r) => r.children[0].children[0].textContent), ["enabled", "a", "b", "cool_above", "url"]);
  assert.equal(box.all((e) => e.className === "sgroup").length, 2);
  const selectors = box.all((e) => e.tagName === "HA-SELECTOR");
  assert.equal(selectors[3].value, 26);
  selectors[3].listeners["value-changed"]({ stopPropagation() {}, detail: { value: 27 } });
  assert.deepEqual(JSON.parse(JSON.stringify(out)), { enabled: true, climate: { cool_above: 27 } });
  selectors[4].listeners["value-changed"]({ stopPropagation() {}, detail: { value: "/x" } });
  assert.equal(out.url, "/x", "flattened: at the top level");
  assert.equal(p._forms.length, 5, "their hass kept up to date");
  assert.equal(selectors[1].label, "a", "named inside the field (screen readers)");
  assert.equal(selectors[0].attrs["aria-label"], "enabled", "a switch by its aria-label");
  // Groups kept open by card: the same title in another card stays closed.
  const groups = box.all((e) => e.className === "sgroup");
  groups[1].open = true;
  groups[1].listeners.toggle();
  const other = p._rows([{ name: "x", selector: { text: {} } }, schema[3]], {}, () => {}, (f) => f.title || f.name);
  assert.equal(other.all((e) => e.className === "sgroup")[0].open, false);
  const same = p._rows(schema, {}, () => {}, (f) => f.title || f.name);
  assert.equal(same.all((e) => e.className === "sgroup")[1].open, true);
});

test("yaml tab: the band, the plan and the check, as System Hub", () => {
  const p = Object.create(SmartComfortPanel.prototype);
  p._hass = { language: "en" };
  p._config = { file: { name: "smart_comfort.yaml", mtime: 1 }, options: {} };
  p._draft = {};
  const text = "digest_window: 5\nrooms:\n  - name: Living room\n  - name: Office\n";
  p._yamlText = { text, original: text, hash: "h", path: "/config/smart_comfort.yaml", seen: 1 };
  let renders = 0;
  p._renderTab = () => (renders += 1);
  p.shadowRoot = {};
  const draw = () => {
    const content = new El("div");
    p._renderYaml(content);
    return content;
  };
  const buttons = (c) => Object.fromEntries(c.all((e) => e.tagName === "BUTTON").map((b) => [b.textContent, b]));
  let content = draw();
  const area = content.all((e) => e.tagName === "TEXTAREA")[0];
  assert.equal(area.value, text);
  assert.equal(area.readOnly, false);
  assert.match(content.all((e) => e.className === "grow shelp")[0].textContent, /The whole \/config\/smart_comfort\.yaml/);
  // The band: as saved, 0 lines; Discard off, Apply off until a valid check finds changes.
  const kpis = content.all((e) => e.className.startsWith("kpi ") || e.className === "kpi").map((e) => e.textContent);
  assert.deepEqual(kpis, ["As savednot checked yet", "0lines changed, not applied"]);
  let b = buttons(content);
  assert.equal(b.Discard.disabled, true);
  assert.equal(b.Apply.disabled, true);
  assert.ok(b.Copy && b.Export && b.Import && b.Check);
  // The plan: the top-level keys, a list with its count.
  assert.deepEqual(
    content.all((e) => e.tagName === "BUTTON" && e.className.startsWith("ykey")).map((e) => e.textContent),
    ["digest_window", "rooms · 2", "Living room", "Office"]
  );
  assert.match(content.textContent, /Check the document to see what it changes/);
  // Edited: to check, one line changed.
  area.value = text.replace("5", "8");
  area.listeners.input();
  assert.equal(renders, 1);
  content = draw();
  assert.match(content.textContent, /To checknot checked yet/);
  assert.match(content.textContent, /1lines changed/);
  // Checked: the changes beside the editor, Apply on; asked first.
  p._yamlText.check = { valid: true, errors: [], changes: [{ path: "digest_window", old: 5, new: 8 }], text: p._yamlText.text };
  content = draw();
  assert.match(content.textContent, /Validchecked/);
  assert.match(content.textContent, /digest_window5 → 8/);
  b = buttons(content);
  assert.equal(b.Apply.disabled, false);
  b.Apply.listeners.click();
  content = draw();
  assert.match(content.textContent, /Apply 1 changes\?/);
  // A comment only, with the file: nothing changes in the options, still written.
  p._yamlText.check = { valid: true, errors: [], changes: [], text: p._yamlText.text };
  p._yamlText.ask = false;
  content = draw();
  assert.equal(buttons(content).Apply.disabled, false);
  assert.match(content.textContent, /No option changes: Apply writes the file as it is/);
  // Typing again: the check is dropped once, then no redraw per key.
  const typed = content.all((e) => e.tagName === "TEXTAREA")[0];
  const before = renders;
  typed.value = `${p._yamlText.text}# a\n`;
  typed.listeners.input();
  assert.equal(p._yamlText.check, null);
  assert.equal(renders, before + 1);
  typed.value = `${typed.value}# b\n`;
  typed.listeners.input();
  assert.equal(renders, before + 1);
  // Not valid: the errors path by path, Apply off.
  p._yamlText.check = { valid: false, errors: [{ path: null, code: "syntax", detail: "3" }], changes: [], text: p._yamlText.text };
  p._yamlText.ask = false;
  content = draw();
  assert.match(content.textContent, /Not valid/);
  assert.match(content.textContent, /The documentNot valid YAML \(line 3\)/);
  assert.equal(buttons(content).Apply.disabled, true);
  // Unsaved panel changes: read only, they would be lost.
  p._draft = { digest_window: 9 };
  p._config.options = {};
  const again = draw();
  assert.equal(again.all((e) => e.tagName === "TEXTAREA")[0].readOnly, true);
  assert.equal(buttons(again).Check, undefined);
});

test("yaml tab: without the file, every option as one document, editable", () => {
  const p = Object.create(SmartComfortPanel.prototype);
  p._hass = { language: "en" };
  p._config = { file: null, options: { digest_window: 5 } };
  p._draft = { digest_window: 5 };
  p._yamlText = { mode: "storage", text: "digest_window: 5\n", original: "digest_window: 5\n", hash: "h", seen: JSON.stringify({ digest_window: 5 }) };
  p.shadowRoot = {};
  const content = new El("div");
  p._renderYaml(content);
  assert.equal(content.all((e) => e.tagName === "TEXTAREA")[0].readOnly, false);
  assert.match(content.textContent, /Every option of Smart Comfort as one YAML document/);
  assert.match(content.textContent, /Create smart_comfort\.yaml/);
  // Storage: valid but nothing changes, Apply stays off.
  p._yamlText.check = { valid: true, errors: [], changes: [], text: p._yamlText.text };
  const checked = new El("div");
  p._renderYaml(checked);
  assert.equal(checked.all((e) => e.tagName === "BUTTON" && e.textContent === "Apply")[0].disabled, true);
  // From configuration.yaml: read only, no Before applying card.
  p._config.yaml = true;
  const ro = new El("div");
  p._renderYaml(ro);
  assert.equal(ro.all((e) => e.tagName === "TEXTAREA")[0].readOnly, true);
  assert.doesNotMatch(ro.textContent, /Before applying/);
});

test("yaml plan and lines changed", () => {
  assert.deepEqual(JSON.parse(JSON.stringify(ctx.scYamlPlan("a: 1\nb: [x, y]\nc:\n  - 1\n  - 2\n  - 3\nd:\n  e: 1\n"))), [
    { key: "a", line: 0, count: null, items: [] },
    { key: "b", line: 1, count: 2, items: [] },
    { key: "c", line: 2, count: 3, items: [] },
    { key: "d", line: 6, count: null, items: [] },
  ]);
  assert.equal(ctx.scYamlLines("a\nb\nc", "a\nB\nc\nd"), 2);
});

test("yaml plan under smart_comfort: alone", () => {
  assert.deepEqual(
    JSON.parse(JSON.stringify(ctx.scYamlPlan("smart_comfort:\n  rooms:\n    - name: A\n      covers:\n        - name: Shutter\n      co2: sensor.a\n    - temperature: sensor.b\n      name: \"B\"\n  digest_window: 5\n"))),
    [
      { key: "rooms", line: 1, count: 2, items: [{ name: "A", line: 2 }, { name: "B", line: 7 }] },
      { key: "digest_window", line: 8, count: null, items: [] },
    ]
  );
});

test("light / dark: the overview is drawn again, a tab with a form only gets its headers", () => {
  const hass = (darkMode) => ({ language: "en", themes: { darkMode } });
  for (const [tab, expected] of [["overview", ["tab"]], ["rooms", ["head", "night true"]]]) {
    const drawn = [];
    const banner = { classList: { toggle: (c, on) => drawn.push(`${c} ${on}`) } };
    const p = Object.assign(Object.create(SmartComfortPanel.prototype), {
      _hass: hass(false),
      _config: {},
      _forms: [],
      _tab: tab,
      _renderTab: () => drawn.push("tab"),
      _renderHead: () => drawn.push("head"),
      classList: { toggle() {} },
      shadowRoot: { querySelectorAll: () => [banner] },
    });
    p.hass = hass(false);
    assert.deepEqual(drawn, []);
    p.hass = hass(true);
    assert.deepEqual(drawn, expected);
  }
});
