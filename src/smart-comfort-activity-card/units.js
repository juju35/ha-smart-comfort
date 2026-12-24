// ── Units ──
// Smart Comfort works in °C; the cards show °F when Home Assistant does. Shared with the mini card.
export const isFahrenheit = (hass) => hass?.config?.unit_system?.temperature === "°F";

/** A temperature in °C as the number shown, in Home Assistant's unit; `difference`: a gap, not a temperature. */
export const shownTemperature = (hass, value, difference = false) =>
  isFahrenheit(hass) ? Math.round((Number(value) * 1.8 + (difference ? 0 : 32)) * 10) / 10 : Number(value);

/** A text filled with its values, in Home Assistant's unit: `format` prints a number. The degrees a text writes itself
 *  ("1 °C later") are a difference, those of its placeholders temperatures. */
export const translateDegrees = (hass, text, values, format) =>
  isFahrenheit(hass)
    ? text
        .replace(/(\d+)(\s?)°C/g, (_, n, space) => `${format(shownTemperature(hass, n, true))}${space}°F`)
        .replace(/\{(\w+)\}(\s?)°C/g, (_, name, space) => {
          const value = Number(String(values[name] ?? "").replace(",", "."));
          return `${Number.isFinite(value) ? format(shownTemperature(hass, value)) : (values[name] ?? "")}${space}°F`;
        })
    : text;
