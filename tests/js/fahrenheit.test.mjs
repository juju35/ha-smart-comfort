// Home Assistant in °F (#213): what the panel and the cards print, and the forms, both ways.
// Run by tests/test_frontend.py (pytest), or directly: node --test tests/js/
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";

const read = (name) => readFileSync(new URL(`../../custom_components/smart_comfort/frontend/${name}.js`, import.meta.url), "utf8");
class El {
  constructor() {
    this.listeners = {};
  }
  addEventListener(type, fn) {
    this.listeners[type] = fn;
  }
}
const context = {
  HTMLElement: class {
    attachShadow() {
      this.shadowRoot = new El();
    }
  },
  customElements: { get: () => undefined, define() {}, whenDefined: () => new Promise(() => {}) },
  window: {},
  console,
  document: { createElement: () => new El() },
};
vm.createContext(context);
const { SmartComfortPanel, STRINGS, fahrenheitForm, fillFahrenheit, num } = vm.runInContext(`${read("smart-comfort-panel")}\n;({ SmartComfortPanel, STRINGS, fahrenheitForm, fillFahrenheit, num })`, context);
const plain = (v) => JSON.parse(JSON.stringify(v));
const panelIn = (temperature, language = "en") => {
  const p = Object.create(SmartComfortPanel.prototype);
  p._hass = { language, config: { unit_system: { temperature } } };
  p._forms = [];
  p._changed = () => {};
  return p;
};

test("temperatures and differences are printed in Home Assistant's unit", () => {
  const f = panelIn("°F");
  assert.equal(f._degrees(20), "68 °F");
  assert.equal(f._degrees(27.4), "81.3 °F");
  assert.equal(f._degrees(1.5, 1, true), "2.7 °F");
  assert.equal(f._targetLabel("heat:eco:17").endsWith("62.6 °F"), true);
  assert.equal(f._t("today_low", { low: "18" }), "low 64.4 °F");
  assert.equal(f._t("today_up", { n: "4" }), "7.2 °F warmer than yesterday");
  assert.equal(f._t("sg_start_later", { device: "AC 20", count: 5, value: "26.5" }), "AC 20 was changed by hand 5 times in two weeks. Start it 1.8 °F later, at 79.7 °F?");
  const c = panelIn("°C");
  assert.equal(c._degrees(20), "20 °C");
  assert.equal(c._t("today_low", { low: "18" }), "low 18 °C");
});

test("no text of any language keeps a °C once in °F", () => {
  const values = { low: "1,5", high: "2", n: "3", t: "4", value: "5", device: "A", count: 2 };
  for (const [language, texts] of Object.entries(STRINGS)) {
    for (const [key, text] of Object.entries(texts)) {
      if (typeof text !== "string" || !text.includes("°C")) continue;
      const out = fillFahrenheit(key, text, values, ",");
      assert.ok(!out.includes("°C") && out.includes("°F"), `${language}.${key}: ${out}`);
    }
  }
});

test("a form shows °F and gives °C back; a field left alone keeps its exact option", () => {
  const schema = [
    { type: "grid", name: "", schema: [{ name: "setpoint", selector: num("°C", { step: 0.5, min: 0, max: 35 }) }, { name: "co2", selector: num("ppm") }] },
    { type: "expandable", name: "", flatten: true, schema: [{ name: "hysteresis", selector: num("°C", { min: 0, max: 5 }) }] },
    { type: "expandable", name: "eco", schema: [{ name: "setpoint", selector: num("°C") }] },
    { name: "threshold", selector: num("°C", { difference: true }) },
  ];
  const data = { setpoint: 26, co2: 800, hysteresis: 0.3, eco: { setpoint: 27.3 }, threshold: 2 };
  const { schema: shown, data: values, back } = fahrenheitForm(schema, data);
  assert.deepEqual(plain(values), { setpoint: 78.8, co2: 800, hysteresis: 0.5, eco: { setpoint: 81.1 }, threshold: 3.6 });
  assert.deepEqual(plain(shown[0].schema[0].selector.number), { mode: "box", step: 0.1, min: 32, max: 95, unit_of_measurement: "°F" });
  assert.equal(shown[0].schema[1].selector.number.unit_of_measurement, "ppm");
  assert.deepEqual(plain(back(values)), data);
  assert.deepEqual(plain(back({ ...values, setpoint: 77, threshold: 9 })), { ...data, setpoint: 25, threshold: 5 });
  assert.deepEqual(plain(back({ ...values, setpoint: undefined, eco: undefined })), { co2: 800, hysteresis: 0.3, threshold: 2 });
});

test("the panel's forms are in °F, their options in °C", () => {
  const p = panelIn("°F");
  let saved;
  const form = p._form([{ name: "cool_above", selector: num("°C") }], { cool_above: 26 }, (v) => (saved = v), (f) => f.name);
  assert.equal(form.data.cool_above, 78.8);
  form.listeners["value-changed"]({ stopPropagation() {}, detail: { value: { cool_above: 80.6 } } });
  assert.equal(form.data.cool_above, 80.6);
  assert.deepEqual(plain(saved), { cool_above: 27 });
  // The thresholds that are a gap between two temperatures
  const field = (kind) => p._form.call({ ...p, _hass: p._hass, _changed() {}, _forms: [] }, p._alertSchema(kind, { threshold: 2 }).slice(1, 2), { threshold: 2 }, () => {}, () => "").data.threshold;
  Object.assign(p, { _config: { severities: [] }, _options: () => [], _advanced: () => ({ name: "", type: "expandable", schema: [] }) });
  assert.deepEqual(["ventilate", "close_windows", "condensation_risk"].map(field), [3.6, 3.6, 3.6]);
  assert.equal(field("too_hot"), 35.6);
});

test("the cards' texts and temperatures follow the unit", async () => {
  const code = read("smart-comfort-activity-card");
  const pick = (name) => code.slice(code.indexOf(`const ${name} =`)).split(/\n(?=(?:export )?(?:const|function|class|\/\*\*|\/\/) ?)/)[0];
  const { shownTemperature, translateDegrees } = await import(`data:text/javascript,${encodeURIComponent(`${pick("isFahrenheit")}\nexport ${pick("shownTemperature")}\nexport ${pick("translateDegrees")}`)}`);
  const f = { config: { unit_system: { temperature: "°F" } } };
  assert.equal(shownTemperature(f, 20), 68);
  assert.equal(shownTemperature(f, 2, true), 3.6);
  assert.equal(shownTemperature({}, 20), 20);
  assert.equal(translateDegrees(f, "{device}: 1 °C later, at {value} °C", { value: "26,5" }, String), "{device}: 1.8 °F later, at 79.7 °F");
  assert.equal(translateDegrees({}, "{t} °C", { t: 3 }, String), "{t} °C");
});

test("the panel's own fields hide none of its unit methods", () => {
  const p = new SmartComfortPanel();
  for (const name of ["_inShownUnit", "_degrees", "_mark", "_inUnit"]) assert.equal(typeof p[name], "function", name);
});

test("a cover's night and direction, a heater's own delays are in their forms (not for an awning)", () => {
  const p = panelIn("°C");
  p._hass.states = { "cover.s": { attributes: {} }, "cover.a": { attributes: { device_class: "awning" } }, "climate.r": { attributes: {} } };
  p._t = (key) => key;
  const names = (schema) => schema.flatMap((f) => (f.schema ? names(f.schema) : [f.name]));
  const shutter = names(p._coverSchema({ entity_id: "cover.s" }));
  for (const name of ["close_at_night", "direction"]) {
    assert.ok(shutter.includes(name), name);
    assert.ok(!names(p._coverSchema({ entity_id: "cover.a" })).includes(name), `awning: ${name}`);
  }
  for (const entity_id of ["climate.r", "switch.plug"]) {
    const heater = names(p._heaterSchema({ entity_id }));
    for (const name of ["off_on_open", "fault_after"]) assert.ok(heater.includes(name), `${entity_id}: ${name}`);
  }
});
