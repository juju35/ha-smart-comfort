// The Climate tab and the top bar's scenes, in Node: the panel file is evaluated with a tiny DOM, no browser needed.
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
const ctx = vm.runInContext(`${source}\n;({ SmartComfortPanel, hsScene, TABS, HOUSE_STYLES })`, context);
const { SmartComfortPanel } = ctx;

const HOUSES = /HOUSES: Final = \(([^)]*)\)/;

const ROOM = { heated: true, heating_now: false, setpoint: 20, temperature: 20, humidity: 45, dew_point: 8, dew_margin: 6, alerts: [], devices: {}, lights: {} };
const room = (name, values = {}) => ({ ...ROOM, room_id: name.toLowerCase(), name, ...values });

const climate = (rooms, { hass = {}, options = {}, status = {} } = {}) => {
  const p = Object.create(SmartComfortPanel.prototype);
  p._hass = { language: "en", states: {}, entities: {}, areas: {}, ...hass };
  p._config = { options: { rooms: rooms.map((r) => ({ name: r.name, area: r.name.toLowerCase() })), ...options } };
  p._status = { alerts: [], outdoor_temperature: 4, rooms, ...status };
  p._renderTab = () => {};
  const content = new El("div");
  p._renderClimate(content);
  const texts = (cls) => content.all((e) => e.className.split(" ").includes(cls)).map((e) => e.textContent);
  return { p, content, texts };
};

test("each room is drawn once, the one with the most to say open in the sheet", () => {
  const { content, texts } = climate([room("Living"), room("Office", { insulation: "poor", loss: 0.06, loss_now: 0.9 }), room("Kitchen", { insulation: "good", loss: 0.015 })]);
  assert.equal(content.all((e) => /\bclim-room\b/.test(e.className)).length, 3);
  assert.match(texts("clim-sheet")[0], /^Office/);
  assert.match(texts("clim-tip")[0], /4 times faster than Kitchen/);
});

test("condensation: at risk under 2 °C of margin, condensing at 0", () => {
  const { p } = climate([room("Living")]);
  assert.equal(p._clOf(room("a", { dew_margin: 6 }), "condensation").tone, "good");
  assert.equal(p._clOf(room("a", { dew_margin: 1.9 }), "condensation").tone, "warn");
  const wet = p._clOf(room("a", { dew_margin: 0 }), "condensation");
  assert.deepEqual([wet.tone, wet.text], ["bad", "Condensing"]);
  assert.equal(p._clOf(room("a", { dew_margin: null }), "condensation").text, "–");
});

test("a room with nothing known shows no made-up value", () => {
  const bare = { room_id: "hall", name: "Hall", alerts: [], devices: {}, lights: {}, temperature: null };
  const { content } = climate([bare]);
  assert.doesNotMatch(content.textContent, /undefined|NaN|null/);
});

test("the floors are Home Assistant's, else the bedrooms and bathrooms upstairs", () => {
  const rooms = [room("Bedroom", { type: "bedroom" }), room("Living"), room("Cellar", { is_annex: true })];
  const levels = (p) => JSON.stringify(p._clFloors(p._status.rooms).map((f) => [f.under, ...f.rooms.map((r) => r.name)].join(" ")));
  assert.equal(levels(climate(rooms).p), JSON.stringify(["false Bedroom", "false Living", "true Cellar"]));
  const hass = { areas: { bedroom: { floor_id: "g" }, living: { floor_id: "u" }, cellar: { floor_id: "g" } }, floors: { g: { level: 0 }, u: { level: 1 } } };
  assert.equal(levels(climate(rooms, { hass }).p), JSON.stringify(["false Living", "false Bedroom Cellar"]));
});

test("the water heater: in a cellar drawn for it, its temperature and state", () => {
  const { content, texts } = climate([room("Living")], { status: { water_heater: { entity_id: "water_heater.tank", temperature: 54, target: 55, state: "on" } } });
  assert.match(texts("clim-water")[0], /Water heater 54 °CSet to 55 °C/);
  assert.equal(content.all((e) => /\bclim-room\b/.test(e.className)).length, 1);
  assert.equal(climate([room("Living")]).texts("clim-water").length, 0);
});

test("the curve: Fahrenheit converted, the holes of an unavailable sensor left out", async () => {
  const { p } = climate([room("Living")]);
  p._hass.states["sensor.t"] = { attributes: { unit_of_measurement: "°F" } };
  p._hass.callWS = async () => ({ "sensor.t": [{ s: "68", lu: 1000 }, { s: "unavailable", lu: 2000 }, { s: "50", lu: 3000 }] });
  assert.equal(JSON.stringify(await p._clFetch("sensor.t")), JSON.stringify([[1000000, 20], [3000000, 10]]));
});

test("the watch filter with every room fine says so", () => {
  const { p } = climate([room("Living")]);
  p._clWatch = true;
  assert.match(p._clTable(p._status, p._status.rooms).textContent, /All is well/);
});

test("every tab has its scene, day and night, whatever is known; the ids of two drawings differ", () => {
  const base = { scene: "ok", score: 100, c: "#43a047", lines: ["good", "warn", "bad"], hour: 0, minute: 0, time: "0:00" };
  for (const tab of ctx.TABS)
    for (const night of [false, true]) {
      const svg = ctx.hsScene(tab, base, night);
      assert.doesNotMatch(svg, /undefined|NaN/, tab);
      assert.equal((svg.match(/<g[ >]/g) || []).length, (svg.match(/<\/g>/g) || []).length, tab);
    }
  const id = (svg) => svg.match(/ id="([^"]+)"/)[1];
  assert.notEqual(id(ctx.hsScene("rooms", base, false)), id(ctx.hsScene("rooms", base, false)));
});

test("the panel offers the houses the integration accepts", () => {
  const python = readFileSync(new URL("../../custom_components/smart_comfort/const.py", import.meta.url), "utf8").match(HOUSES)[1];
  assert.equal(JSON.stringify([...python.matchAll(/"(\w+)"/g)].map((m) => m[1])), JSON.stringify(ctx.HOUSE_STYLES));
});
