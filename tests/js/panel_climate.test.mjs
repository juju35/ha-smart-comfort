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
    this.classList = {
      add: (c) => (this.className = `${this.className} ${c}`.trim()),
      toggle: (c, on) => (this.className = [...this.className.split(" ").filter((x) => x && x !== c), ...(on ? [c] : [])].join(" ")),
    };
    this.style = {};
  }
  append(...nodes) {
    for (const n of nodes) {
      const child = typeof n === "string" ? new Text(n) : n;
      child.parent = this;
      this.children.push(child);
    }
  }
  remove() {
    this.parent.children.splice(this.parent.children.indexOf(this), 1);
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
const ctx = vm.runInContext(`${source}\n;({ SmartComfortPanel, hsScene, TABS, HOUSE_STYLES, IL_GROUPS, roomTold, STRINGS })`, context);
const { SmartComfortPanel } = ctx;
// The houses, the module the panel imports when the tab is opened
const houses = readFileSync(new URL("../../custom_components/smart_comfort/frontend/smart-comfort-houses.js", import.meta.url), "utf8");
const { hmHouseSvg, hmRoomSvg, hmYardSvg } = await import(`data:text/javascript,${encodeURIComponent(houses)}`);

const HOUSES = /HOUSES: Final = \(([^)]*)\)/;

const ROOM = { heated: true, learns: true, heating_now: false, setpoint: 20, temperature: 20, humidity: 45, dew_point: 8, dew_margin: 6, alerts: [], devices: {}, lights: {} };
const room = (name, values = {}) => ({ ...ROOM, room_id: name.toLowerCase(), name, ...values });

const climate = (rooms, { hass = {}, options = {}, status = {}, draw = hmHouseSvg } = {}) => {
  const p = Object.create(SmartComfortPanel.prototype);
  p._hass = { language: "en", states: {}, entities: {}, areas: {}, ...hass };
  p._config = { options: { rooms: rooms.map((r) => ({ name: r.name, area: r.name.toLowerCase() })), ...options } };
  p._status = { alerts: [], outdoor_temperature: 4, rooms, ...status };
  p._renderTab = () => {};
  p._clDraw = draw;
  p._clDrawYard = hmYardSvg;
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
  const levels = (p) => JSON.stringify(p._clPlaced(p._status.rooms).floors.map((f) => [f.under, ...f.rooms.map((r) => r.name)].join(" ")));
  assert.equal(levels(climate(rooms).p), JSON.stringify(["false Bedroom", "false Living", "true Cellar"]));
  const hass = { areas: { bedroom: { floor_id: "g" }, living: { floor_id: "u" }, cellar: { floor_id: "g" } }, floors: { g: { floor_id: "g", level: 0 }, u: { floor_id: "u", level: 1 } } };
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

test("each house is drawn with its rooms in it", () => {
  for (const house of ctx.HOUSE_STYLES) {
    const { content } = climate([room("Living"), room("Bedroom", { type: "bedroom" })], { options: { house } });
    assert.equal(content.all((e) => /\bclim-room\b/.test(e.className)).length, 2, house);
    const drawn = hmHouseSvg({ floors: [{ rooms: [{ type: "living" }] }], style: house, u: "t", label: "x" });
    assert.doesNotMatch(drawn.svg, /undefined|NaN/, house);
    for (const p of drawn.places) assert.ok(p.left > 0 && p.left + p.width < 100 && p.top > 0 && p.top + p.height < 100, house);
  }
});

test("until the houses are there the frame is empty; the list stands for them when they can't be had", () => {
  const { p, content } = climate([room("Living")], { draw: null });
  assert.equal(content.all((e) => /\bclim-room\b/.test(e.className)).length, 0);
  assert.equal(content.all((e) => /no-art/.test(e.className)).length, 0);
  p._clTries = 1;
  assert.match(p._clHouse(p._status, p._status.rooms).className, /no-art/);
});

test("to watch: a window to open or close, a risk; not cooling down, airing already or heating", () => {
  const names = (rooms) => {
    const { p } = climate(rooms);
    p._clWatch = true;
    return p._clTable(p._status, rooms).all((e) => e.className === "clim-link").map((e) => e.textContent).join();
  };
  assert.equal(names([
    room("Cooling", { eta: { mode: "cool", target: 18, minutes: 20 } }),
    room("Airing", { airing: { advice: "keep_open", reason: null } }),
    room("Heating", { eta: { mode: "heat", target: 21, minutes: 20 } }),
    room("Open", { airing: { advice: "open", reason: "co2" } }),
    room("Damp", { dew_margin: 1 }),
  ]), "Open,Damp");
});

test("condensation follows the threshold of the room's alert", () => {
  const { p } = climate([room("Living")]);
  assert.equal(p._clOf(room("a", { dew_margin: 2.5, dew_risk: 3 }), "condensation").tone, "warn");
  assert.equal(p._clOf(room("a", { dew_margin: 1.5, dew_risk: 1 }), "condensation").tone, "good");
});

test("the sun warms the room for free only when the weather or its gain says so", () => {
  const { p } = climate([room("Living")]);
  const tip = (values) => p._clTip(room("a", { sun_known: true, sunlit: true, ...values }), []);
  assert.doesNotMatch(tip({ sun_sure: false, sun_gain: null }), /free/);
  assert.match(tip({ sun_sure: true }), /free/);
  assert.match(tip({ sun_gain: 0.8 }), /free/);
});

test("floors without a level keep apart, in the order their rooms suggest; a room on none joins the one that suits it", () => {
  const rooms = [room("Living"), room("Bedroom", { type: "bedroom" }), room("Kitchen"), room("Bathroom", { type: "bathroom" })];
  const hass = { areas: { living: { floor_id: "a" }, bedroom: { floor_id: "b" }, kitchen: { floor_id: "a" } }, floors: { a: { floor_id: "a", level: null }, b: { floor_id: "b", level: null } } };
  const { p } = climate(rooms, { hass });
  assert.equal(JSON.stringify(p._clPlaced(rooms).floors.map((f) => f.rooms.map((r) => r.name))), JSON.stringify([["Bedroom", "Bathroom"], ["Living", "Kitchen"]]));
});

test("an attic is over every floor, whatever its own; under the roof of a house open there, else a room", () => {
  const rooms = [room("Living"), room("Attic"), room("Bedroom", { type: "bedroom" })];
  const names = (p) => JSON.stringify(p._clPlaced(rooms).floors.map((f) => f.rooms.map((r) => r.name)));
  const top = JSON.stringify([["Attic"], ["Bedroom"], ["Living"]]);
  assert.equal(names(climate(rooms).p), top);
  const hass = { areas: { living: { floor_id: "a" }, bedroom: { floor_id: "b" }, attic: { floor_id: "a" } }, floors: { a: { floor_id: "a", level: 0 }, b: { floor_id: "b", level: 1 } } };
  assert.equal(names(climate(rooms, { hass }).p), top);
  for (const [house, loft] of Object.entries({ juju35: true, country: true, chalet: true, coastal: false, modern: false, apartment: false, cabin: false })) {
    const drawn = climate(rooms, { options: { house } }).content.all((e) => /\bclim-room\b/.test(e.className));
    assert.equal(drawn.length, 3, house);
    assert.deepEqual(drawn.map((e) => /\bloft\b/.test(e.className)), [loft, false, false], house);
  }
  // Alone, it is the house
  assert.equal(climate([room("Attic")]).content.all((e) => /\bloft\b/.test(e.className)).length, 0);
});

test("a history that failed is asked again a minute later", async () => {
  const { p } = climate([room("Living")]);
  let asked = 0;
  p._hass.callWS = async () => {
    asked += 1;
    throw new Error("not yet");
  };
  const box = new El("div");
  await p._clChart(box, "sensor.t");
  await p._clChart(box, "sensor.t");
  assert.equal(asked, 1);
  p._clHistory.get("sensor.t").at -= 61000;
  await p._clChart(box, "sensor.t");
  assert.equal(asked, 2);
});

test("a floor with many rooms: every one is drawn, on rows of four at most", () => {
  const names = ["Living", "Parents", "Lea", "Baby", "Bath", "Toilet", "Entrance", "Corridor"];
  const hass = { floors: { g: { floor_id: "g", level: 0 } }, areas: Object.fromEntries(names.map((n) => [n, { floor_id: "g" }])) };
  const options = { house: "apartment", rooms: names.map((n) => ({ name: n, area: n })) };
  const { content } = climate(names.map((n) => room(n)), { hass, options });
  const drawn = content.all((e) => /\bclim-room\b/.test(e.className));
  assert.equal(drawn.length, 8);
  const rows = drawn.map((b) => b.style.top).reduce((n, top) => ({ ...n, [top]: (n[top] || 0) + 1 }), {});
  assert.deepEqual(Object.values(rows), [4, 4]);
});

test("with a dark theme, the house has its night colours; the radiators steam only in a room that heats", () => {
  const draw = (style, night, heat = false) => hmHouseSvg({ floors: [{ rooms: [{ type: "kids", on: true, heat }] }], style, night, u: "t", label: "" }).svg;
  for (const style of ctx.HOUSE_STYLES) assert.notEqual(draw(style, true), draw(style, false), style);
  // The walls and the roof of a house of the day are darkened too: no light wall left outside the rooms
  assert.match(draw("country", false), /#fff"|#ffffff"/);
  const outside = draw("apartment", true).replace(/<defs>.*?<\/defs>/gs, "").replace(/<svg x=.*<\/svg>(?=.*<\/svg>)/s, "");
  assert.doesNotMatch(outside, /#(?:f[0-9a-f]){3}"/i);
  assert.ok(draw("juju35", false, true).length > draw("juju35", false).length);
});

test("each illustration is drawn, as a picture of its own; the panel offers those the integration accepts", () => {
  const python = readFileSync(new URL("../../custom_components/smart_comfort/const.py", import.meta.url), "utf8").match(/ILLUSTRATIONS: Final = \(([^)]*)\)/)[1];
  const kinds = [...python.matchAll(/"(\w+)"/g)].map((m) => m[1]);
  assert.equal(JSON.stringify(Object.values(ctx.IL_GROUPS).flat()), JSON.stringify(kinds));
  const pictures = kinds.map((type) => hmRoomSvg({ type, on: true, w: 260, h: 156, u: "t" }));
  assert.equal(new Set(pictures).size, kinds.length);
  for (const [i, svg] of pictures.entries()) {
    assert.doesNotMatch(svg, /undefined|NaN/, kinds[i]);
    // Shown as an image: an attribute written twice would leave it blank
    for (const [tag] of svg.matchAll(/<\w[^>]*>/g)) {
      const names = [...tag.matchAll(/\s([\w:-]+)="/g)].map((m) => m[1]);
      assert.equal(new Set(names).size, names.length, tag);
    }
  }
});

test("a room shows the whole of its picture, narrow or wide: no piece of furniture is cut", () => {
  // The lounge is 548 wide and needs 260 of height, the bedroom 618 and 284
  for (const [type, wide, high] of [["lounge", 548, 260], ["bedroom", 618, 284], ["kids", 628, 284]])
    for (const w of [120, 182, 260, 400, 804]) {
      const scale = Number(hmRoomSvg({ type, on: true, w, h: 146, u: "t" }).match(/scale\(([\d.]+)\) translate/)[1]);
      assert.ok(Math.abs(scale - Math.min(146 / high, w / wide)) < 0.001, `${type} ${w}: ${scale}`);
    }
});

test("the name of an illustration, in every language, tells that illustration", () => {
  // The same word for two rooms in a language, or for a room of another language
  const shared = ["lounge living"];
  const wrong = [];
  for (const [language, texts] of Object.entries(ctx.STRINGS))
    for (const kind of Object.values(ctx.IL_GROUPS).flat()) {
      const told = ctx.roomTold(texts[`il_${kind}`], null, language);
      if (told !== kind && !shared.includes(`${kind} ${told}`)) wrong.push(`${language} ${texts[`il_${kind}`]}: ${told}`);
    }
  assert.deepEqual(wrong, []);
});

test("what is done in a room before where it is, its name before its icon", () => {
  const told = { "Salle de bain combles": "bathroom", "Chambre rue": "bedroom", "Bureau combles": "office", "Salon de jardin": "garden", Soveværelse: "bedroom", "Bad/WC": "bathroom", Suite: null };
  for (const [name, kind] of Object.entries(told)) assert.equal(ctx.roomTold(name), kind, name);
  for (const name of ["Pièce de vie", "Salon / cuisine", "Salon et cuisine", "Wohnküche", "Cozinha e sala de estar"]) assert.equal(ctx.roomTold(name), "open_plan", name);
  assert.equal(ctx.roomTold("Cozinha / sala de jantar"), "kitchen");
  assert.equal(ctx.roomTold("Blue", "mdi:bed"), "bedroom");
  assert.equal(ctx.roomTold("Chambre", "mdi:teddy-bear"), "kids");
  assert.equal(ctx.roomTold("Office", "mdi:bed"), "office");
});

test("settings: a room's illustration is picked, drawn in the house, then set back to automatic", () => {
  const { p } = climate([room("Suite"), room("Office")]);
  p._draft = structuredClone(p._config.options);
  p._changed = () => {};
  p._clLoad = () => {};
  const card = p._ilCard();
  const state = () => card.all((e) => e.className.startsWith("il-state")).length;
  assert.equal(state(), 1, "one is not recognised");
  const suite = p._draft.rooms[0];
  p._ilOpen(card, suite);
  const click = (test) => card.all(test).at(-1).listeners.click();
  click((e) => e.dataset.kind === "guest" && e.tagName === "BUTTON");
  assert.equal(suite.illustration, undefined);
  click((e) => e.className === "btn primary");
  assert.equal(suite.illustration, "guest");
  assert.equal(state(), 0);
  p._config.options = p._draft;
  assert.equal(p._clPlaced(p._status.rooms).floors.flatMap((f) => f.rooms).find((r) => r.name === "Suite").kind, "guest");
  p._ilSet(card, p._draft.rooms, "");
  assert.equal("illustration" in suite, false);
});

test("a cellar on no floor is in the basement; a room is put there or out of it, ordered and left out", () => {
  const names = ["Kitchen", "Living", "Cellar"];
  const hass = { floors: { g: { floor_id: "g", level: 0 } }, areas: { k: { floor_id: "g" }, l: { floor_id: "g" } } };
  const options = { rooms: [{ name: "Kitchen", area: "k" }, { name: "Living", area: "l" }, { name: "Cellar" }] };
  const { p } = climate(names.map((n) => room(n)), { hass, options });
  const drawn = () => p._clPlaced(p._status.rooms).floors.map((f) => `${f.under ? "_" : ""}${f.rooms.map((r) => r.name).join(" ")}`).join(" / ");
  assert.equal(drawn(), "Kitchen Living / _Cellar");
  p._draft = p._config.options;
  p._changed = () => {};
  p._clLoad = () => {};
  const card = p._ilCard();
  const button = (cls, name) => card.all((e) => e.className === "il-row" || e.className === "il-row out").find((r) => r.dataset.room === name).all((e) => new RegExp(`\\b${cls}\\b`).test(e.className))[0];
  const [kitchen, living, cellar] = p._draft.rooms;
  Object.assign(p, { _openSections: new Set(["0:devices"]), _shown: new Set() });
  assert.equal(button("il-left", "Kitchen").disabled, true);
  p._ilSwap(card, kitchen, living, true);
  assert.equal(drawn(), "Living Kitchen / _Cellar");
  assert.equal([...p._openSections].join(), "1:devices");
  p._ilPut(card, cellar, "inside");
  assert.equal(cellar.basement, false);
  assert.equal(drawn(), "Living Kitchen Cellar");
  p._ilPut(card, cellar, "basement");
  assert.equal("basement" in cellar, false, "what goes by itself is not written");
  p._ilPut(card, kitchen, "outside");
  assert.equal(kitchen.basement, "outside");
  assert.equal(drawn(), "Living / _Cellar");
  assert.equal(p._clPlaced(p._status.rooms).outside.map((r) => r.name).join(), "Kitchen");
  const yard = p._clHouse(p._status, p._status.rooms).all((e) => /\bclim-yard\b/.test(e.className))[0];
  assert.match(yard.all((e) => e.className === "clim-name").map((e) => e.textContent).join(), /^Kitchen/);
  assert.equal(button("il-left", "Kitchen").disabled, true, "still in the list of the settings");
  // Only the places such a room can have, no buttons with a single one; a choice it can't have is ignored
  const places = (name) => (button("il-place", name)?.all((e) => e.tagName === "BUTTON" || e.localName === "button") || []).map((b) => b.textContent).join();
  assert.deepEqual(["Kitchen", "Living", "Cellar"].map(places), ["House,Outdoors", "", "House,Basement"]);
  kitchen.basement = true;
  assert.equal(drawn(), "Living Kitchen / _Cellar");
  kitchen.illustration = "office";
  assert.equal(drawn(), "Living / _Kitchen Cellar");
  p._ilSet(card, [kitchen], "gym");
  assert.equal(kitchen.basement, true, "another picture keeps the place");
  assert.equal(drawn(), "Living / _Kitchen Cellar");
  living.hidden = true;
  assert.equal(drawn(), "_Kitchen Cellar");
  // With no cellar, the tank's goes beside what is in the basement
  p._status.rooms = p._status.rooms.filter((r) => r.name !== "Cellar");
  Object.assign(living, { hidden: false });
  p._clRooms(new El("div"), { ...p._status, water_heater: { temperature: 55 } }, p._status.rooms);
  assert.equal(JSON.stringify(JSON.parse(p._clArt.key).floors.map((f) => f.rooms.map((r) => r.type))), '[["living"],["gym","cellar"]]');
  p._status.rooms.push(room("Cellar"));
  // Left out, the cellar does not come back for the water heater
  Object.assign(living, { hidden: false });
  cellar.hidden = true;
  const box = new El("div");
  p._clRooms(box, { ...p._status, water_heater: { temperature: 55 } }, p._status.rooms);
  assert.equal(p._clArt.places.length, 2);
  for (const r of p._draft.rooms) r.hidden = true;
  assert.equal(drawn(), "");
  assert.doesNotThrow(() => p._clHouse(p._status, p._status.rooms));
});

test("a floor without a level stays where it is when some of its rooms are left out", () => {
  const names = ["Kitchen", "Laundry", "Living"];
  const hass = { floors: { g: { floor_id: "g", level: null } }, areas: { a: { floor_id: "g" } } };
  const under = (...hidden) => {
    const options = { rooms: names.map((name) => ({ name, area: "a", illustration: name === "Laundry" ? "cellar" : undefined, hidden: hidden.includes(name) })) };
    const { p } = climate(names.map((n) => room(n)), { hass, options });
    return p._clPlaced(p._status.rooms).floors.map((f) => f.under).join();
  };
  assert.equal(under(), "false");
  assert.equal(under("Kitchen", "Living"), "false");
});

test("the toilet has its own picture, a bathroom with its toilet stays a bathroom", () => {
  const areas = { t: { floor_id: "g", icon: "mdi:toilet" } };
  const options = { rooms: [{ name: "Toilettes", area: "t" }, { name: "WC" }, { name: "Salle de bain / WC" }] };
  const { p } = climate([room("Toilettes", { type: "bathroom" }), room("WC", { type: "bathroom" }), room("Salle de bain / WC", { type: "bathroom" })], { hass: { areas }, options });
  const kinds = Object.fromEntries(p._clPlaced(p._status.rooms).floors.flatMap((f) => f.rooms.map((r) => [r.name, r.kind])));
  assert.equal(JSON.stringify(kinds), JSON.stringify({ Toilettes: "toilet", WC: "toilet", "Salle de bain / WC": "bathroom" }));
  const drawn = (type) => hmHouseSvg({ floors: [{ rooms: [{ type }] }], style: "apartment", u: "t", label: "x" }).svg;
  assert.notEqual(drawn("toilet"), drawn("living"));
  assert.notEqual(drawn("toilet"), drawn("bathroom"));
});

// Where each kind of room can really be, on every floor and with every setting, against the table written out here
const TABLE = {
  "living lounge open_plan dining baby hall attic balcony veranda": ["inside"],
  "bedroom kids teen games cinema bathroom laundry corridor cellar": ["inside", "basement"],
  kitchen: ["inside", "outside"],
  "office guest gym toilet garage workshop pool": ["inside", "basement", "outside"],
  "facade garden terrace": ["outside"],
  // A room nothing tells
  "": ["inside", "basement", "outside"],
};
const SAYS = { inside: false, basement: true, outside: "outside" };
/** Runs `check` for each case: the levels of the floors, the one the room is on (null: none), its kind, what the settings say, where it can be. */
const everyPlace = (check) => {
  let n = 0;
  for (const levels of [[], [0], [1, 0], [0, -1], [-1]])
    for (const on of [...levels.keys(), null])
      for (const [kinds, can] of Object.entries(TABLE))
        for (const kind of kinds.split(" "))
          for (const said of [undefined, false, true, "outside"]) {
            const at = `floors ${levels}, on ${on}, ${kind || "unknown"}, said ${said}`;
            check({ levels, on, kind, said, at, can, told: can.find((to) => SAYS[to] === said) });
            n++;
          }
  assert.equal(n, 1320);
};
/** The places offered: those of the table and the one it goes to by itself, no choice with a single one. */
const offered = (can, auto) => {
  const all = Object.keys(SAYS).filter((to) => can.includes(to) || to === auto);
  return all.length > 1 ? all : [];
};

test("a room goes only where such a room can be, whatever its floor and the settings", () => {
  const { p } = climate([room("Zorg"), room("Living")]);
  Object.assign(p, { _changed() {}, _clLoad() {}, _ilDone() {} });
  everyPlace(({ levels, on, kind, said, at, can, told }) => {
    Object.assign(p._hass, { floors: Object.fromEntries(levels.map((level, i) => [`f${i}`, { floor_id: `f${i}`, name: `F${i}`, level }])), areas: { x: { floor_id: on === null ? null : `f${on}` }, o: { floor_id: levels.length ? "f0" : null } } });
    const own = { name: "Zorg", area: "x", ...(kind && { illustration: kind }), ...(said !== undefined && { basement: said }) };
    p._draft = p._config.options = { rooms: [own, { name: "Living", area: "o" }] };
    const autos = p._ilLevels(true);
    const auto = p._ilWhere(own, autos);
    const now = p._ilWhere(own);
    assert.equal(now, told || auto, at);
    assert.equal(p._clPlaced(p._status.rooms).outside.some((r) => r.name === "Zorg"), now === "outside", at);
    const [where] = p._ilTools(null, own, null, null, now, autos);
    assert.equal(where.className === "il-place" ? where.children.length : 0, offered(can, auto).length, at);
    for (const to of offered(can, auto)) {
      p._ilPut(null, own, to);
      assert.equal(p._ilWhere(own), to, at);
    }
  });
});

test("a room dragged by its handle: its new order in the list of the rooms, its open sections with it", () => {
  const names = ["Kitchen", "Living", "Garden", "Office"];
  const { p } = climate(names.map((n) => room(n)));
  let changed = 0;
  Object.assign(p, { _draft: p._config.options, _changed: () => changed++, _clLoad() {}, _openSections: new Set(["0:devices", "3:more"]), _shown: new Set(), _roomSel: 3 });
  const card = p._ilCard();
  const rows = () => card.all((e) => e.className === "il-row");
  assert.equal(rows().filter((r) => r.children[0].className === "rgrip").length, 4);
  p._ilDrop(card, ["Kitchen", "Living", "Office"]);
  assert.equal(changed, 0, "put back where it was");
  p._ilDrop(card, ["Office", "Kitchen", "Living"]);
  assert.equal(p._draft.rooms.map((r) => r.name).join(), "Office,Kitchen,Garden,Living");
  assert.equal([...p._openSections].sort().join(), "0:more,1:devices");
  assert.equal(p._roomSel, 0, "the room open in the Rooms tab stays the same");
  assert.equal(changed, 1);
  assert.equal(rows().map((r) => r.dataset.room).join(), "Office,Kitchen,Living,Garden");
});

/** Rows laid out by hand (100 px and a gap of 6), to drag without a browser. */
const dragged = (names, start, ROW, held = 0) => {
  let scroll = 0;
  const list = { children: [], moved: [], insertBefore(el, ref) {
    this.moved.push(el);
    this.children = this.children.filter((x) => x !== el);
    this.children.splice(ref ? this.children.indexOf(ref) : this.children.length, 0, el);
  } };
  const target = () => Object.assign(new EventTarget(), { setPointerCapture() {} });
  for (const name of names) {
    const at = () => list.children.indexOf(el);
    const el = { dataset: { room: name }, style: {}, parentElement: list, classList: { add() {}, remove() {} }, scrollIntoView() {},
      get previousElementSibling() { return list.children[at() - 1] || null; },
      get nextElementSibling() { return list.children[at() + 1] || null; },
      getBoundingClientRect() {
        const top = at() * 106 - scroll + Number(/-?[\d.]+/.exec(el.style.transform || "")?.[0] || 0);
        return { top, bottom: top + 100, height: 100 };
      } };
    list.children.push(el);
  }
  const item = list.children[held];
  const grip = Object.assign(target(), { closest: (sel) => (sel === ROW ? item : grip) });
  const page = target();
  context.window = page;
  const got = [];
  const took = start({ target: grip, button: 0, clientY: 20 + held * 106, pointerId: 1, preventDefault() {} }, (rows) => got.push(rows.map((r) => r.dataset?.room ?? r).join()));
  const fire = (on, type, more) => on.dispatchEvent(Object.assign(new Event(type), more));
  return { got, took, item, list, move: (clientY) => fire(grip, "pointermove", { clientY }), drop: () => fire(grip, "lostpointercapture"), cancel: () => fire(grip, "pointercancel"), key: (key) => fire(page, "keydown", { key }), scroll: (by) => { scroll += by; fire(page, "scroll"); } };
};
test("a room dragged: past every row it crosses, under the pointer when the page scrolls, Escape to give up", () => {
  const { window } = context;
  Object.assign(context, { AbortController });
  const start = (held) => dragged(["a", "b", "c", "d"], (ev, done) => vm.runInContext("clDragRow", context)(ev, ".il-row", done), ".il-row", held);
  let d = start();
  assert.equal(d.took, true);
  d.move(330);
  d.drop();
  assert.deepEqual(d.got, ["b,c,d,a"], "in one move, past every row");
  d.move(20);
  assert.equal(d.got.length, 1, "put down: it follows no more");
  d = start();
  d.move(130);
  d.scroll(200);
  assert.equal(d.item.getBoundingClientRect().top, 110, "under the pointer though the page scrolled");
  d.drop();
  assert.deepEqual(d.got, ["b,c,d,a"]);
  for (const end of ["key", "cancel"]) {
    d = start();
    d.move(330);
    d.key("a");
    assert.equal(d.got.length, 0);
    d[end]("Escape");
    assert.deepEqual(d.got, ["a,b,c,d"], "back where it was");
    assert.equal(d.item.style.transform, "");
  }
  // The row held is never moved in the page, or the browser takes the pointer from it: its neighbours are
  for (const [held, y, wanted] of [[3, 20, "d,a,b,c"], [0, 330, "b,c,d,a"]]) {
    for (const end of ["drop", "cancel"]) {
      d = start(held);
      d.move(y);
      d[end]();
      assert.deepEqual(d.got, [end === "drop" ? wanted : "a,b,c,d"]);
      assert.ok(d.list.moved.length && !d.list.moved.includes(d.item));
    }
  }
  context.window = window;
});

test("a garage: the car chosen is drawn in it, any other room is left as it is", () => {
  const rooms = [{ name: "Garage", model: "renault-espace" }, { name: "Kitchen", model: "renault-espace" }];
  const { p } = climate(rooms.map((r) => room(r.name)), { options: { rooms } });
  const car = (name) => p._clPlaced(p._status.rooms).floors.flatMap((f) => f.rooms).find((r) => r.name === name).car;
  assert.match(car("Garage"), /<image[^>]*renault-espace\.svg/);
  assert.equal(car("Kitchen"), undefined);
  const draw = (own) => hmHouseSvg({ floors: [{ rooms: [{ type: "garage", car: own }] }], u: "t", label: "x" }).svg;
  assert.match(draw(car("Garage")), /renault-espace\.svg/);
  assert.match(draw(undefined), /car-cut/);
});

test("settings: the car picker of a garage is kept while the rows are drawn again", () => {
  const { p } = climate([room("Garage"), room("Kitchen"), room("Office")]);
  p._draft = structuredClone(p._config.options);
  p._changed = () => {};
  p._clLoad = () => {};
  Object.assign(p, { _openSections: new Set(), _shown: new Set() });
  const card = p._ilCard();
  const picker = () => card.all((e) => e.className === "il-car")[0];
  const before = picker();
  assert.ok(before);
  p._ilSwap(card, p._draft.rooms[1], p._draft.rooms[2], true);
  assert.equal(picker(), before);
});

test("the page keeps its height while the same tab is drawn again, not when another one opens", () => {
  const p = Object.create(SmartComfortPanel.prototype);
  const seen = [];
  let heads = 0;
  const root = { innerHTML: "", querySelector: () => new El("div") };
  Object.defineProperty(p, "shadowRoot", { value: root });
  Object.assign(p, { style: { minHeight: "" }, offsetHeight: 3000, _tab: "settings", _config: {}, _hass: { language: "en" }, _attachFold() {}, _renderToolbar() {}, _renderHead: () => heads++ });
  p._renderTab = () => {
    p._renderHead();
    seen.push(p.style.minHeight);
  };
  p._render();
  p._render();
  p._tab = "alerts";
  p._render();
  assert.deepEqual(seen, ["", "3000px", ""]);
  assert.equal(p.style.minHeight, "");
  assert.equal(heads, 3, "the top bar once each time");
  p._config = null;
  p._renderTab = () => {};
  p._render();
  assert.equal(heads, 4, "and while the settings load");
});

test("a garage keeps its car picker when the rooms are drawn again, for the room being edited", () => {
  const p = Object.create(SmartComfortPanel.prototype);
  let changed = 0;
  Object.assign(p, { _hass: { language: "en" }, _changed: () => changed++ });
  const before = { name: "Garage" };
  const after = { name: "Garage", model: "renault-espace", paint: "#335688" };
  const picker = p._ilCar(before);
  assert.equal(p._ilCar(after), picker);
  assert.notEqual(p._ilCar({ name: "Carport" }), picker);
  picker.listeners["car-changed"]({ stopPropagation() {}, detail: { value: { car: "renault-clio" } } });
  assert.deepEqual([before, after], [{ name: "Garage" }, { name: "Garage", model: "renault-clio" }]);
  assert.equal(changed, 1);
});

test("a short building has the same rooms, without the floors of the neighbours", () => {
  const draw = (style, short) => hmHouseSvg({ floors: [{ rooms: [{ type: "living" }, { type: "kitchen" }] }, { rooms: [{ type: "bedroom" }] }], style, short, w: 1040, u: "t", label: "" });
  const room = (d) => d.places.map((p) => [p.left, p.width, (p.height * 1040) / d.ratio].map((v) => v.toFixed(1)));
  const [full, short] = [draw("apartment", false), draw("apartment", true)];
  assert.ok(1040 / full.ratio - 1040 / short.ratio > 200);
  assert.ok(Math.abs(full.spare - (1 / full.ratio - 1 / short.ratio)) < 1e-9, "what it saves, for house-fit.js");
  assert.deepEqual(room(short), room(full));
  assert.equal(draw("chalet", true).svg, draw("chalet", false).svg, "the other houses have none");
});

test("the building goes without its neighbours' floors when the whole of it does not fit on the screen", () => {
  const tooTall = vm.runInContext("clTooTall", context);
  const kept = [context.innerWidth, context.innerHeight];
  // 800 px wide, 160 px more when whole; the garden under it ends 100 px lower
  const box = (bottom) => ({ getBoundingClientRect: () => ({ width: 800, bottom }) });
  const at = (width, height, short, spare = 0.2) => {
    Object.assign(context, { innerWidth: width, innerHeight: height });
    const bottom = short ? 740 : 900;
    return tooTall(box(bottom), box(bottom + 100), { short, spare });
  };
  try {
    assert.equal(at(1440, 1000, false), false, "it fits");
    assert.equal(at(1440, 999, false), true, "the garden would be out");
    assert.equal(at(1440, 1010, true), true, "not back for a scrollbar");
    assert.equal(at(1440, 1024, true), false);
    assert.equal(at(390, 700, false), false, "a phone keeps it whole");
    assert.equal(at(1440, 700, false, 0), false, "the other houses have nothing to lose");
  } finally {
    Object.assign(context, { innerWidth: kept[0], innerHeight: kept[1] });
  }
});
