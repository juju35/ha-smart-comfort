// Mini card, in Node with a minimal DOM: what it reads from the entities, its zoom and its switches.
// Run by tests/test_frontend.py (pytest), or directly: node --test tests/js/
import assert from "node:assert/strict";
import { test } from "node:test";

class FakeNode {
  constructor(tag) {
    this.tagName = tag;
    this.localName = tag;
    this.children = [];
    this.className = "";
    this.textContent = "";
    this.attributes = {};
    this.dataset = {};
    this.listeners = {};
    this.style = { props: {}, setProperty: (k, v) => (this.style.props[k] = v) };
    const classes = () => this.className.split(/\s+/).filter(Boolean);
    this.classList = {
      add: (c) => (this.className = [...classes(), c].join(" ")),
      contains: (c) => classes().includes(c),
      toggle: (c, on) => (this.className = [...classes().filter((x) => x !== c), ...(on ? [c] : [])].join(" ")),
    };
  }
  append(...nodes) {
    for (const node of nodes) node.parent = this;
    this.children.push(...nodes);
  }
  replaceChildren(...nodes) {
    for (const child of this.children) child.parent = null;
    this.children = [];
    this.append(...nodes);
  }
  contains(node) {
    for (let n = node; n; n = n.parent) if (n === this) return true;
    return false;
  }
  setAttribute(name, value) {
    this.attributes[name] = String(value);
  }
  addEventListener(type, listener) {
    (this.listeners[type] ||= []).push(listener);
  }
  fire(type, init = {}) {
    const event = { type, stopPropagation() {}, preventDefault() {}, ...init };
    for (const listener of this.listeners[type] || []) listener(event);
  }
  focus() {}
}

class FakeShadowRoot extends FakeNode {
  set innerHTML(_html) {
    this.children = [];
  }
  get activeElement() {
    return null;
  }
  querySelector() {
    return null;
  }
}

const documentListeners = {};
// A tap: the press and the release (iOS sends no click for a tap on something that is not clickable).
const tap = (ev) => {
  for (const type of ["pointerdown", "pointerup"]) for (const fn of documentListeners[type] || []) fn(ev);
};
globalThis.window = globalThis;
globalThis.HTMLElement = class {
  attachShadow() {
    this.shadowRoot = new FakeShadowRoot("#shadow-root");
    return this.shadowRoot;
  }
  dispatchEvent(event) {
    (this.events ||= []).push(event);
  }
};
const registry = new Map();
globalThis.customElements = {
  get: (name) => registry.get(name),
  define: (name, cls) => registry.set(name, cls),
  whenDefined: async (name) => registry.get(name),
};
/** A custom element when its tag is defined (the activity card), else a plain node. */
function createElement(tag) {
  const Element = registry.get(tag);
  if (!Element) return new FakeNode(tag);
  const el = new Element();
  const style = { props: {}, setProperty: (k, v) => (style.props[k] = v) };
  return Object.assign(el, { tagName: tag, localName: tag, style });
}
globalThis.document = {
  createElement,
  querySelector: () => null,
  addEventListener: (type, fn) => ((documentListeners[type] ||= []).push(fn)),
  removeEventListener: (type, fn) => (documentListeners[type] = (documentListeners[type] || []).filter((f) => f !== fn)),
};

await import("../../custom_components/smart_comfort/frontend/smart-comfort-activity-card.js");
await import("../../custom_components/smart_comfort/frontend/smart-comfort-mini-card.js");
const Mini = customElements.get("smart-comfort-mini-card");

const LABELS = { too_hot: "Too hot", co2_high: "High CO₂", ventilate: "Open the windows (cooler outside)" };

function fakeHass({ alerts = [], switches = { notifications: "on", control: "on", lighting: "off" }, loaded = true } = {}) {
  const calls = [];
  const states = {};
  const entities = {};
  const add = (entity_id, translation_key, state, attributes = {}) => {
    states[entity_id] = { entity_id, state, attributes, last_updated: "2026-10-24T11:45:00Z" };
    entities[entity_id] = { entity_id, platform: "smart_comfort", translation_key };
  };
  if (loaded) {
    add("sensor.smart_comfort_active_alerts", "alerts", String(alerts.length), { alerts, outdoor_temperature: 18.46 });
    add("sensor.smart_comfort_living_room", "room", alerts.some((a) => a.room_name === "Living room") ? "too_hot" : "ok", {
      room_name: "Living room",
      temperature: 27.8,
      co2: 1380,
    });
    add("sensor.smart_comfort_bathroom", "room", "ok", { room_name: "Bathroom", humidity: 61 });
    for (const [key, state] of Object.entries(switches)) add(`switch.smart_comfort_${key}`, key, state);
  }
  // Another integration's entity with the same translation key: never picked.
  entities["sensor.other_alerts"] = { entity_id: "sensor.other_alerts", platform: "other", translation_key: "alerts" };
  return {
    calls,
    hass: {
      language: "en",
      states,
      entities,
      localize: (key) => LABELS[key.split(".").pop()] || "",
      callService: (domain, service, data) => calls.push([domain, service, data]),
      connection: { subscribeMessage: () => new Promise(() => {}) },
    },
  };
}

function walk(node, out = []) {
  out.push(node);
  for (const child of node.children || []) walk(child, out);
  return out;
}
const byClass = (card, cls) => walk(card.shadowRoot).filter((n) => String(n.className || "").split(" ").includes(cls));
const text = (card, cls) => byClass(card, cls).map((n) => n.textContent);

const ALERTS = [
  { room_name: "Bedroom", kind: "co2_high", value: 1250, since: "2026-10-24T10:05:00Z", snoozed: true },
  { room_name: "Living room", kind: "too_hot", value: 27.8, since: "2026-10-24T11:00:00Z" },
  { room_name: "Office", kind: "ventilate", value: 4.1, temperature: 24.2, outdoor: 20.1, since: "2026-10-24T11:30:00Z" },
];

function make(config = {}, options = {}) {
  const fake = fakeHass(options);
  const card = new Mini();
  card.setConfig(config);
  card.hass = fake.hass;
  card.connectedCallback();
  return { card, fake };
}

test("compact: status, outdoor temperature, the alerts to deal with first, then the snoozed ones", () => {
  const { card } = make({ alerts: 2, illustration: false }, { alerts: ALERTS });
  // The state in the pill right after the title (in the icon's colour), the outdoor temperature in the subtitle.
  assert.deepEqual(text(card, "hsub"), ["Outside 18.5 °C"]);
  const pill = byClass(card, "pill")[0];
  assert.deepEqual(text(card, "ptxt"), ["3 alerts"]);
  assert.equal(pill.title, "3 alerts");
  assert.equal(pill.parent, byClass(card, "trow")[0]);
  assert.equal(byClass(card, "trow")[0].parent, byClass(card, "titles")[0]);
  assert.ok(pill.classList.contains("warning"));
  assert.deepEqual(text(card, "awhat"), ["Living room — Too hot", "Office — Open the windows (cooler outside)"]);
  assert.deepEqual(text(card, "avalue"), ["27.8 °C", "24.2 °C · outside 20.1 °C"]);
  assert.deepEqual(text(card, "more"), ["+1"]);
  // No since-when nor rooms in the compact view.
  assert.equal(byClass(card, "ameta").length, 0);
  assert.equal(byClass(card, "rooms").length, 0);
  assert.deepEqual(card.getGridOptions(), { columns: 6, min_columns: 6 });
});

test("no alert: OK; only snoozed or handled ones: a quiet pill", () => {
  let { card } = make({ illustration: false });
  assert.deepEqual(text(card, "hsub"), ["Outside 18.5 °C"]);
  assert.deepEqual(text(card, "ptxt"), ["All good"]);
  assert.ok(byClass(card, "pill")[0].classList.contains("ok"));
  assert.equal(byClass(card, "alert").length, 0);
  ({ card } = make({ illustration: false }, { alerts: [ALERTS[0]] }));
  assert.ok(byClass(card, "pill")[0].classList.contains("quiet"));
  assert.ok(byClass(card, "alert")[0].classList.contains("quiet"));
});

test("zoom: the full card (all alerts with their state, rooms, activity); a click outside brings it back", () => {
  const { card } = make({ alerts: 1 }, { alerts: ALERTS });
  byClass(card, "zoom")[0].fire("click");
  assert.ok(card._zoomed);
  assert.equal(byClass(card, "alert").length, 3);
  assert.equal(byClass(card, "more").length, 0);
  assert.match(text(card, "ameta").join("|"), /Snoozed/);
  assert.deepEqual(text(card, "rname"), ["Living room", "Bathroom"]);
  assert.deepEqual(text(card, "rvalue"), ["27.8 °C", "61 %"]);
  const activity = walk(card.shadowRoot).find((n) => n.tagName === "smart-comfort-activity-card");
  assert.ok(activity, "activity card shown");
  assert.equal(activity._config.title, "");
  assert.equal(activity._config.limit, 5);
  assert.deepEqual(card.getGridOptions(), { columns: 12, min_columns: 6 });
  // A click inside the card keeps it open, a click outside closes it.
  const inside = { composedPath: () => [byClass(card, "room")[0], card] };
  tap(inside);
  assert.ok(card._zoomed);
  tap({ composedPath: () => [new FakeNode("div")] });
  assert.ok(!card._zoomed);
  assert.equal(byClass(card, "rooms").length, 0);
  assert.equal(walk(card.shadowRoot).find((n) => n.tagName === "smart-comfort-activity-card"), undefined);
});

test("zoom: a click in a dialog opened from the card (more-info) does not close it", () => {
  const { card } = make({}, { alerts: ALERTS });
  byClass(card, "zoom")[0].fire("click");
  tap({ composedPath: () => [new FakeNode("ha-more-info-dialog")] });
  assert.ok(card._zoomed);
  card.disconnectedCallback();
});

test("zoom: false removes the button; activity: 0 no activity", () => {
  let { card } = make({ zoom: false });
  assert.equal(byClass(card, "zoom").length, 0);
  ({ card } = make({ activity: 0 }));
  byClass(card, "zoom")[0].fire("click");
  assert.equal(walk(card.shadowRoot).find((n) => n.tagName === "smart-comfort-activity-card"), undefined);
});

test("switches: tinted when on, a tap turns them off or on", () => {
  const { card, fake } = make();
  const switches = byClass(card, "switch");
  assert.equal(switches.length, 3);
  assert.deepEqual(
    switches.map((s) => s.attributes["aria-pressed"]),
    ["true", undefined, "false"]
  );
  // The Devices button opens its menu instead of switching.
  assert.equal(switches[1].attributes["aria-expanded"], "false");
  switches[0].fire("click");
  switches[2].fire("click");
  assert.deepEqual(fake.calls, [
    ["switch", "turn_off", { entity_id: "switch.smart_comfort_notifications" }],
    ["switch", "turn_on", { entity_id: "switch.smart_comfort_lighting" }],
  ]);
});

test("switches: device control partial (amber) while a family is left alone, the families in its title", () => {
  const switches = { notifications: "on", control: "on", lighting: "off", control_climate: "off", control_fans: "on" };
  const { card } = make({}, { switches });
  const all = byClass(card, "switch");
  assert.equal(all.length, 3, "no button of its own per family");
  const control = all.find((s) => s.dataset.key === "switch:control");
  assert.ok(control.classList.contains("part"));
  assert.equal(control.title, "Devices — partial, left alone: air conditioners");
  // Every family on: the plain tint.
  const plain = make({}, { switches: { ...switches, control_climate: "on" } }).card;
  assert.ok(!byClass(plain, "switch").find((s) => s.dataset.key === "switch:control").classList.contains("part"));
});

test("rooms option: only those rooms' alerts and tiles, and their activity for one room", () => {
  const { card } = make({ rooms: ["Living room"] }, { alerts: ALERTS });
  assert.deepEqual(text(card, "hsub"), ["Outside 18.5 °C"]);
  assert.deepEqual(text(card, "ptxt"), ["1 alert"]);
  byClass(card, "zoom")[0].fire("click");
  assert.deepEqual(text(card, "rname"), ["Living room"]);
  const activity = walk(card.shadowRoot).find((n) => n.tagName === "smart-comfort-activity-card");
  assert.equal(activity._config.room, "Living room");
});

test("a tap on an alert opens its room's sensor", () => {
  const { card } = make({}, { alerts: ALERTS });
  byClass(card, "alert")[0].fire("click");
  const event = card.events.at(-1);
  assert.equal(event.type, "hass-more-info");
  assert.equal(event.detail.entityId, "sensor.smart_comfort_living_room");
});

test("rendered again only when its entities change", () => {
  const { card, fake } = make({}, { alerts: ALERTS });
  const header = byClass(card, "header")[0];
  card.hass = { ...fake.hass, states: { ...fake.hass.states, "light.other": { state: "on", attributes: {} } } };
  assert.equal(byClass(card, "header")[0], header);
  const states = { ...fake.hass.states };
  states["switch.smart_comfort_lighting"] = { ...states["switch.smart_comfort_lighting"], state: "on" };
  card.hass = { ...fake.hass, states };
  assert.notEqual(byClass(card, "header")[0], header);
});

test("Smart Comfort not loaded: says so", () => {
  const { card } = make({}, { loaded: false });
  assert.deepEqual(text(card, "empty"), ["Smart Comfort is not loaded."]);
  assert.equal(byClass(card, "switch").length, 0);
});

test("full view: each section title has its icon, then its name, like the other cards", () => {
  const { card } = make({}, { alerts: ALERTS });
  byClass(card, "zoom")[0].fire("click");
  const titles = byClass(card, "section-title");
  assert.ok(titles.length >= 2, "alerts and rooms titled");
  for (const title of titles) {
    assert.equal(title.children[0].tagName, "ha-icon");
    assert.match(String(title.children[0].icon), /^mdi:/);
    assert.ok(title.children[1].textContent, "a name");
  }
});

test("smart-comfort-card: the mini card's full view, standalone, never folded", () => {
  const Full = customElements.get("smart-comfort-card");
  assert.ok(Full.prototype instanceof Mini, "the mini card's rendering");
  const fake = fakeHass({ alerts: ALERTS });
  const card = new Full();
  card.setConfig({});
  card.hass = fake.hass;
  card.connectedCallback();
  // The same content as the mini card switched to its full view.
  const { card: mini } = make({}, { alerts: ALERTS });
  byClass(mini, "zoom")[0].fire("click");
  for (const cls of ["hsub", "awhat", "ameta", "rname", "rvalue", "section-title"]) {
    assert.deepEqual(text(card, cls), text(mini, cls), cls);
  }
  assert.ok(walk(card.shadowRoot).find((n) => n.tagName === "smart-comfort-activity-card"), "activity shown");
  // No button to fold it, and a click outside leaves it as it is.
  assert.equal(byClass(card, "zoom").length, 0);
  tap({ composedPath: () => [new FakeNode("div")] });
  assert.ok(card._zoomed);
  assert.equal(byClass(card, "rooms").length, 1);
  assert.deepEqual(card.getGridOptions(), { columns: 12, min_columns: 6 });
  assert.equal(card.getCardSize(), 8);
  // Editor: the mini card's options but the compact view's.
  assert.deepEqual(Full.getStubConfig(), {});
  assert.deepEqual(Full.getConfigForm().schema.map((f) => f.name), ["title", "show_title", "show_subtitle", "illustration", "animations", "illustration_theme", "rooms", "activity", "hold_duration"]);
  assert.deepEqual(Mini.getConfigForm().schema.map((f) => f.name), ["title", "show_title", "show_subtitle", "illustration", "animations", "illustration_theme", "rooms", "alerts", "activity", "zoom", "hold_duration"]);
  card.disconnectedCallback();
  mini.disconnectedCallback();
});

test("card picker: the card, the mini card and the activity card, each once", () => {
  assert.deepEqual(window.customCards.map((c) => c.type).sort(), [
    "smart-comfort-activity-card",
    "smart-comfort-card",
    "smart-comfort-mini-card",
  ]);
  assert.equal(window.customCards.find((c) => c.type === "smart-comfort-card").name, "Smart Comfort");
});

test("polluted air: fine particles in µg/m³, or the air quality index", () => {
  const alerts = [
    { room_name: "Living room", kind: "polluted_air", value: 47, metric: "pm25", since: "2026-10-24T11:00:00Z", handled: true },
    { room_name: "Bedroom", kind: "polluted_air", value: 4, metric: "aqi", since: "2026-10-24T11:10:00Z" },
  ];
  const { card } = make({ alerts: 2 }, { alerts });
  // The one a purifier handles comes after the other.
  assert.deepEqual(text(card, "avalue"), ["index 4", "47\u00a0µg/m³"]);
  assert.ok(byClass(card, "alert").every((a) => walk(a).some((n) => n.icon === "mdi:blur")));
});

test("zoom: a press in the card released outside does not close it; leaving the page brings the compact view back", () => {
  const { card } = make({}, { alerts: ALERTS });
  byClass(card, "zoom")[0].fire("click");
  tap({ composedPath: () => [card] });
  assert.ok(card._zoomed);
  card.disconnectedCallback();
  assert.ok(!card._zoomed);
  card.connectedCallback();
  assert.ok(!card._zoomed);
  assert.equal(byClass(card, "room").length, 0, "the compact view, with no rooms list");
  card.disconnectedCallback();
});

test("no rewrite under a press: drawn after its release, and at once by its click", async () => {
  const { card } = make({}, { alerts: ALERTS });
  card._pressing = true;
  card._zoomed = true;
  card._render();
  assert.equal(byClass(card, "room").length, 0, "no rewrite under the pointer");
  card._onPressEnd();
  await new Promise((r) => setTimeout(r, 0));
  assert.ok(byClass(card, "room").length > 0, "drawn right after the release");
  card._pressing = true;
  card._pressClick({ detail: 1 });
  byClass(card, "zoom")[0].fire("click");
  assert.equal(byClass(card, "room").length, 0, "the click draws at once");
  card.disconnectedCallback();
  assert.equal(card._pressing, false);
});

test("illustrated header: the scene and the icon colour follow the state, night by the sun or the option", () => {
  const banner = (card) => byClass(card, "banner")[0];
  const badge = (card) => byClass(card, "hbadge")[0];
  // An alert to deal with: too hot, amber (red when critical); the pill after the title, the zoom button in the corner.
  let { card } = make({}, { alerts: ALERTS });
  assert.ok(banner(card).classList.contains("hot"));
  assert.ok(badge(card).classList.contains("warning"));
  assert.match(byClass(card, "scene")[0].innerHTML, /class="rays"/);
  assert.deepEqual(text(card, "ptxt"), ["3 alerts"]);
  assert.ok(byClass(card, "pill")[0].classList.contains("warning"));
  assert.equal(byClass(card, "zoom")[0].parent, banner(card));
  ({ card } = make({}, { alerts: [{ ...ALERTS[2], severity: "critical" }] }));
  assert.ok(banner(card).classList.contains("warn"));
  assert.ok(badge(card).classList.contains("critical"));
  ({ card } = make({}, { alerts: [{ ...ALERTS[1], kind: "too_cold" }] }));
  assert.ok(banner(card).classList.contains("cold"));
  // Nothing to deal with: green; only snoozed ones: grey; too hot handled by a device: cooling, blue.
  ({ card } = make());
  assert.ok(banner(card).classList.contains("ok"));
  assert.ok(badge(card).classList.contains("ok"));
  ({ card } = make({}, { alerts: [ALERTS[0]] }));
  assert.ok(badge(card).classList.contains("quiet"));
  ({ card } = make({}, { alerts: [{ ...ALERTS[1], handled: true }] }));
  assert.ok(banner(card).classList.contains("cool"));
  assert.ok(badge(card).classList.contains("cool"));
  assert.match(byClass(card, "scene")[0].innerHTML, /class="breeze"/);
  // Night: forced by the option, else the dark theme alone (a light theme keeps the day after sunset).
  ({ card } = make({ illustration_theme: "night" }));
  assert.ok(banner(card).classList.contains("night"));
  const { card: day, fake } = make({ illustration_theme: "day" });
  assert.ok(!banner(day).classList.contains("night"));
  const auto = new Mini();
  auto.setConfig({});
  auto.hass = { ...fake.hass, states: { ...fake.hass.states, "sun.sun": { state: "below_horizon", attributes: {} } } };
  assert.ok(!banner(auto).classList.contains("night"));
  auto.hass = { ...fake.hass, themes: { darkMode: true } };
  assert.ok(banner(auto).classList.contains("night"));
  // illustration: false: the classic header.
  ({ card } = make({ illustration: false }));
  assert.equal(byClass(card, "banner").length, 0);
  assert.ok(badge(card).classList.contains("ok"));
});

// ── The status pill's place, decided by measurement (_measurePill), on a stand-in layout ──
// A title block (.titles > .trow > .name + .chip, then .sub) in a banner `bannerH` px high (null: a classic header),
// whose boxes follow the classes _measurePill sets: the parts stacked and centred above the 10 px ground strip.
function block({ rowW, titleW, chipW, nameH = 20, subH = 17, bannerH = 90 }) {
  const classes = new Set(["titles"]);
  const classList = {
    add: (...c) => {
      for (const x of c) classes.add(x);
    },
    remove: (...c) => {
      for (const x of c) classes.delete(x);
    },
    contains: (c) => classes.has(c),
  };
  const box = (top, height, width = 100) => ({ top, bottom: top + height, height, width, left: 0, right: width });
  const layout = () => {
    const below = classes.has("pill-below");
    const height = nameH + subH + (below ? 18 : 0);
    const top = ((bannerH ?? 80) - 10 - height) / 2;
    return { name: box(top, nameH, titleW), sub: box(top + nameH, subH), chip: box(below ? top + nameH + subH : top + 2, 18, classes.has("pill-dot") ? 14 : chipW) };
  };
  const name = { scrollWidth: titleW, getBoundingClientRect: () => layout().name };
  const chip = { classList: { contains: (c) => c === "pill" }, getBoundingClientRect: () => layout().chip };
  const sub = { getBoundingClientRect: () => layout().sub };
  const row = { children: [name, chip], querySelector: () => name, getBoundingClientRect: () => box(0, 20, rowW) };
  name.classList = { contains: () => false };
  const banner = bannerH === null ? null : { getBoundingClientRect: () => box(0, bannerH) };
  const titles = { classList, querySelector: () => row, querySelectorAll: () => [sub], closest: () => banner, getBoundingClientRect: () => row.getBoundingClientRect() };
  return { titles, classes };
}

const fit = (b) => Mini.prototype._measurePill.call({ shadowRoot: { querySelectorAll: () => [b.titles] } });

test("the pill stays on the title row when the whole title and its whole label fit", () => {
  const b = block({ rowW: 300, titleW: 120, chipW: 70 });
  fit(b);
  assert.ok(!b.classes.has("pill-below") && !b.classes.has("pill-dot"));
});

test("a title that would be cut sends the pill under the subtitle, with its whole label", () => {
  for (const bannerH of [90, null]) {
    const b = block({ rowW: 200, titleW: 150, chipW: 70, bannerH });
    fit(b);
    assert.ok(b.classes.has("pill-below"), "pill under the subtitle");
    assert.ok(!b.classes.has("pill-dot"), "whole label");
  }
});

test("the title is never cut by the pill: one pixel short is enough to move it", () => {
  const b = block({ rowW: 199, titleW: 120, chipW: 71 });
  fit(b);
  assert.ok(b.classes.has("pill-below"));
});

test("no room left above the banner's ground strip: the pill keeps its dot only", () => {
  const b = block({ rowW: 200, titleW: 250, chipW: 70, nameH: 50, subH: 17 });
  fit(b);
  assert.ok(b.classes.has("pill-below") && b.classes.has("pill-dot"));
});

test("a label wider than the text column under the subtitle: the pill keeps its dot only", () => {
  const b = block({ rowW: 120, titleW: 110, chipW: 140 });
  fit(b);
  assert.ok(b.classes.has("pill-below") && b.classes.has("pill-dot"));
});

test("a new measure starts afresh: back on the title row once the card is wide again", () => {
  const b = block({ rowW: 200, titleW: 250, chipW: 70, nameH: 40 });
  fit(b);
  b.titles.querySelector().getBoundingClientRect = () => ({ width: 600 });
  fit(b);
  assert.ok(!b.classes.has("pill-below") && !b.classes.has("pill-dot"));
});

test("TVOC and formaldehyde: the alerts read in µg/m³, the room tile shows the alert", () => {
  const alerts = [
    { room_name: "Living room", kind: "tvoc_high", value: 1234.6, since: "2026-10-24T11:00:00Z" },
    { room_name: "Living room", kind: "hcho_high", value: 120.4, since: "2026-10-24T11:10:00Z" },
  ];
  const { card, fake } = make({ alerts: 2, illustration: false }, { alerts });
  assert.deepEqual(text(card, "avalue"), ["1,235\u00a0µg/m³", "120\u00a0µg/m³"]);
  fake.hass.states["sensor.smart_comfort_living_room"].state = "tvoc_high";
  card.hass = { ...fake.hass };
  byClass(card, "zoom")[0].fire("click");
  assert.ok(byClass(card, "room")[0].classList.contains("alerting"));
  card.disconnectedCallback();
});

// Pause and boost: the alerts' buttons, the holds under way, the device menu, the room tiles' badges.
function holdHass({ holds = [], families = ["climate", "fans"], switches } = {}) {
  const alerts = [{ room: "living_room", room_name: "Living room", kind: "too_hot", value: 27.8, since: "2026-10-24T11:00:00Z" }];
  const fake = fakeHass({ alerts, switches });
  const room = fake.hass.states["sensor.smart_comfort_living_room"];
  room.attributes = { ...room.attributes, room_id: "living_room", families };
  fake.hass.states["sensor.smart_comfort_active_alerts"].attributes.holds = holds;
  return fake;
}
const inAnHour = () => new Date(Date.now() + 59.5 * 60000).toISOString();

function makeHeld(config = {}, options = {}) {
  const fake = holdHass(options);
  const card = new Mini();
  card.setConfig(config);
  card.hass = fake.hass;
  card.connectedCallback();
  return { card, fake };
}

test("alert button: boosts the room's devices that work on it, for hold_duration", () => {
  const { card, fake } = makeHeld({ hold_duration: 45 });
  const act = byClass(card, "act");
  assert.equal(act.length, 1);
  assert.equal(walk(act[0]).map((n) => n.textContent).join(""), "Cool 45 min");
  act[0].fire("click");
  assert.deepEqual(fake.calls, [["smart_comfort", "boost", { rooms: ["living_room"], families: ["climate", "fans"], duration: 45 }]]);
  // No device of the room for it, or its family left alone: no button.
  assert.equal(byClass(makeHeld({}, { families: ["heating"] }).card, "act").length, 0);
  const alone = { notifications: "on", control: "on", lighting: "off", control_climate: "off", control_fans: "off" };
  assert.equal(byClass(makeHeld({}, { switches: alone }).card, "act").length, 0);
  // Only the family on is boosted.
  const one = makeHeld({}, { switches: { ...alone, control_fans: "on" } });
  byClass(one.card, "act")[0].fire("click");
  assert.deepEqual(one.fake.calls[0][2].families, ["fans"]);
  for (const c of [card, one.card]) c.disconnectedCallback();
});

test("holds: the time left on the alert, a line per room and kind, a tap ends it; badges on the room tiles", () => {
  const until = inAnHour();
  const holds = [
    { entity_id: "climate.ac", name: "AC", room: "living_room", room_name: "Living room", family: "climate", kind: "boost", until },
    { entity_id: "fan.living", name: "Fan", room: "living_room", room_name: "Living room", family: "fans", kind: "boost", until },
  ];
  const { card, fake } = makeHeld({}, { holds });
  const act = byClass(card, "act")[0];
  assert.ok(act.classList.contains("on"));
  assert.equal(walk(act).map((n) => n.textContent).join(""), "Boost · 1 h");
  assert.deepEqual(text(card, "htext"), ["Living room · AC, Fan · boost · 1 h"]);
  const control = byClass(card, "switch").find((s) => s.dataset.key === "switch:control");
  assert.ok(control.classList.contains("part"));
  byClass(card, "hend")[0].fire("click");
  act.fire("click");
  assert.deepEqual(fake.calls, [
    ["smart_comfort", "resume_control", { devices: ["climate.ac", "fan.living"] }],
    ["smart_comfort", "resume_control", { devices: ["climate.ac", "fan.living"] }],
  ]);
  byClass(card, "zoom")[0].fire("click");
  assert.deepEqual(text(card, "rhold"), ["Boost · 1 h"]);
  // Over: gone.
  const done = makeHeld({}, { holds: [{ ...holds[0], until: "2020-01-01T00:00:00Z" }] }).card;
  assert.equal(byClass(done, "hold").length, 0);
  for (const c of [card, done]) c.disconnectedCallback();
});

test("device menu: the control switch, a duration, then a pause or a boost of every device", () => {
  const { card, fake } = makeHeld({ hold_duration: 90 });
  const devices = () => byClass(card, "switch").find((s) => s.dataset.key === "switch:control");
  devices().fire("click");
  assert.equal(devices().attributes["aria-expanded"], "true");
  assert.deepEqual(text(card, "chip"), ["30 min", "1 h", "1 h 30", "2 h"]);
  assert.ok(byClass(card, "chip")[2].classList.contains("sel"));
  byClass(card, "chip")[0].fire("click");
  byClass(card, "mbtn").find((b) => b.dataset.key === "menu:pause_all").fire("click");
  assert.deepEqual(fake.calls, [["smart_comfort", "pause_control", { duration: 30 }]]);
  assert.equal(byClass(card, "menu").length, 0, "closed after the action");
  devices().fire("click");
  byClass(card, "mtoggle")[0].fire("click");
  assert.deepEqual(fake.calls[1], ["switch", "turn_off", { entity_id: "switch.smart_comfort_control" }]);
  // A click outside closes it.
  tap({ composedPath: () => [new FakeNode("div")] });
  assert.equal(byClass(card, "menu").length, 0);
  // Some rooms only: their boost.
  const some = makeHeld({ rooms: ["Living room"] });
  byClass(some.card, "switch").find((s) => s.dataset.key === "switch:control").fire("click");
  byClass(some.card, "mbtn").find((b) => b.dataset.key === "menu:boost_all").fire("click");
  assert.deepEqual(some.fake.calls, [["smart_comfort", "boost", { duration: 60, rooms: ["Living room"] }]]);
  for (const c of [card, some.card]) c.disconnectedCallback();
});

test("Enter on an alert's button is the button's, not its row's (no more-info)", () => {
  const { card } = makeHeld();
  const act = byClass(card, "act")[0];
  const row = act.parent.parent;
  card.events = [];
  row.fire("keydown", { key: "Enter", target: act });
  assert.equal(card.events.length, 0);
  row.fire("keydown", { key: "Enter", target: row });
  assert.equal(card.events.length, 1);
  card.disconnectedCallback();
});

test("4.0: priority, reminders, the day type, why a room's device works and the simulation switch", () => {
  const alerts = [{ room_name: "Living room", kind: "too_hot", value: 27.8, severity: "critical", reminders: 2, since: "2026-10-24T11:00:00Z" }];
  const { card, fake } = make({ alerts: 2, illustration: false }, { alerts, switches: { notifications: "on", control: "on", lighting: "off", simulation: "off" } });
  const add = (id, key, state, attributes = {}) => {
    fake.hass.states[id] = { entity_id: id, state, attributes };
    fake.hass.entities[id] = { entity_id: id, platform: "smart_comfort", translation_key: key };
  };
  add("sensor.smart_comfort_day", "day", "hot");
  fake.hass.formatEntityState = (s) => (s.state === "hot" ? "Hot day" : s.state);
  const living = fake.hass.states["sensor.smart_comfort_living_room"];
  living.attributes = { ...living.attributes, devices: { "climate.ac": { reason: "Covers first, then cooling to 24 °C", reason_code: "cool" } } };
  fake.hass.states["sensor.smart_comfort_bathroom"].attributes.airing = { advice: "close", reason: "heat" };
  card.hass = { ...fake.hass };
  assert.deepEqual(text(card, "aprio"), ["High"]);
  assert.match(text(card, "hsub")[0], /Hot day$/);
  assert.ok(byClass(card, "switch").some((s) => s.dataset.key === "switch:simulation"));
  byClass(card, "zoom")[0].fire("click");
  assert.match(text(card, "ameta")[0], /reminder 2/);
  assert.deepEqual(text(card, "rwhy"), ["Covers first, then cooling to 24 °C", "Close the windows"]);
  card.disconnectedCallback();
});

test("full card: the first suggestion, Apply / Dismiss for an administrator only", () => {
  const { card, fake } = make({ illustration: false });
  const sensor = fake.hass.states["sensor.smart_comfort_active_alerts"];
  sensor.attributes = {
    ...sensor.attributes,
    suggestions: [{ id: "alert_threshold:living:too_hot", type: "alert_threshold", room_name: "Living room", kind: "too_hot", count: 5, value: 27 }],
  };
  const ws = [];
  card.hass = { ...fake.hass, user: { is_admin: false }, callWS: (m) => ws.push(m) };
  byClass(card, "zoom")[0].fire("click");
  assert.match(text(card, "sg-text")[0], /^Living room: “Too hot” was notified 5 times/);
  assert.equal(byClass(card, "sg-acts").length, 0);
  card.hass = { ...fake.hass, user: { is_admin: true }, callWS: (m) => ws.push(m) };
  byClass(card, "sg-acts")[0].children[1].fire("click");
  assert.deepEqual(ws, [{ type: "smart_comfort/suggestion", suggestion: "alert_threshold:living:too_hot", accept: false }]);
  card.disconnectedCallback();
});
