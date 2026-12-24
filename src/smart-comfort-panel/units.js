// ── Units ──
// Smart Comfort works and is configured in °C. A Home Assistant set to °F shows and takes °F: what the panel prints and
// the values of its forms are converted here, both ways; the options (and their YAML) stay in °C.
export const isFahrenheit = (hass) => hass?.config?.unit_system?.temperature === "°F";

const oneDecimal = (value) => Math.round(value * 10) / 10;
/** A temperature (or a difference of temperatures) of the options, in °F. */
export const toFahrenheit = (value, difference = false) => oneDecimal(value * 1.8 + (difference ? 0 : 32));
export const toCelsius = (value, difference = false) => Math.round(((value - (difference ? 0 : 32)) / 1.8) * 100) / 100;

const DEGREES = /([-−]?\d+(?:[.,]\d+)?)(\s?)°C/g;
/** The temperatures written in a text, in °F, with the decimal mark `mark`. */
export const fahrenheitText = (text, difference = false, mark = ".") =>
  text
    .replace(DEGREES, (_, value, space) => `${String(toFahrenheit(Number(value.replace("−", "-").replace(",", ".")), difference)).replace(".", mark)}${space}°F`)
    .replaceAll("°C", "°F");

// Texts whose placeholders, or whose written degrees, are a difference rather than a temperature.
const DIFFERENCES = new Set(["today_up", "today_down"]);
const WRITTEN_DIFFERENCES = new Set(["sg_start_later", "max_outdoor"]);
/** A text of the panel filled with its values, in °F: a value written before °C is converted, whatever the language. */
export const fillFahrenheit = (key, text, values, mark) =>
  fahrenheitText(
    text.replace(/\{(\w+)\}(\s?)°C/g, "{$1:$2}"),
    WRITTEN_DIFFERENCES.has(key),
    mark
  ).replace(/\{(\w+):(\s?)\}/g, (_, name, space) => fahrenheitText(`${values[name] ?? ""}${space}°C`, DIFFERENCES.has(key), mark));

// Forms: the fields in °C whose value is a difference (`difference` on the selector says it for an alert's threshold).
const DIFFERENCE_FIELDS = new Set(["guest_margin", "precool_margin", "tariff_reduce", "tariff_cool_offset", "tempo_red", "tempo_white", "tempo_preheat", "hysteresis", "escalation", "backup_margin"]);
const isDifference = (f) => DIFFERENCE_FIELDS.has(f.name) || !!f.selector.number.difference;
const at = (value, path) => path.reduce((v, key) => v?.[key], value);
const put = (value, path, next) => {
  const last = path[path.length - 1];
  const parent = at(value, path.slice(0, -1));
  if (parent && typeof parent === "object") parent[last] = next;
};

/** A form in °F over options in °C: its schema and data as shown, and `back`, its value in °C again. A field left as it
 *  was keeps its exact option: showing a form never changes what it holds. */
export function fahrenheitForm(schema, data) {
  const fields = [];
  const convert = (list, path) =>
    list.map((f) => {
      if (f.schema) return { ...f, schema: convert(f.schema, f.flatten || !f.name ? path : [...path, f.name]) };
      const number = f.selector?.number;
      if (number?.unit_of_measurement !== "°C") return f;
      const difference = isDifference(f);
      fields.push([[...path, f.name], difference]);
      return { ...f, selector: { number: { ...number, step: 0.1, min: toFahrenheit(number.min, difference), max: toFahrenheit(number.max, difference), unit_of_measurement: "°F" } } };
    });
  const shownSchema = convert(schema, []);
  const shown = JSON.parse(JSON.stringify(data || {}));
  for (const [path, difference] of fields) {
    const value = at(data, path);
    if (typeof value === "number") put(shown, path, toFahrenheit(value, difference));
  }
  const back = (value) => {
    const out = JSON.parse(JSON.stringify(value || {}));
    for (const [path, difference] of fields) {
      const v = at(value, path);
      if (typeof v !== "number") continue;
      put(out, path, v === at(shown, path) ? at(data, path) : toCelsius(v, difference));
    }
    return out;
  };
  return { schema: shownSchema, data: shown, back };
}

/** The schema, data and callback of a form, in Home Assistant's unit; `onChange` always gets the options' °C. */
export function formInUnit(hass, schema, data, onChange) {
  if (!isFahrenheit(hass)) return [schema, data, onChange];
  const shown = fahrenheitForm(schema, data);
  return [shown.schema, shown.data, (value) => onChange(shown.back(value))];
}
