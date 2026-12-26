// ── Constants ──
export const DOMAIN = "smart_comfort";

// Share of a room's comfort score a problem under way keeps, by its severity: mirrors SCORE_FACTOR in sensor.py so the
// overview ring and the per-room comfort sensors agree. Applied one after the other, so a room only reaches 0 when
// nothing goes (two warnings: 31, not 0).
export const SCORE_FACTOR = { info: 0.81, warning: 0.56, critical: 0.25 };

export const KIND_ICONS = {
  too_hot: "mdi:thermometer-high",
  close_windows: "mdi:window-closed-variant",
  ventilate: "mdi:window-open-variant",
  too_cold: "mdi:thermometer-low",
  window_open_cold: "mdi:snowflake-alert",
  can_close: "mdi:window-closed-variant",
  co2_high: "mdi:molecule-co2",
  tvoc_high: "mdi:spray",
  hcho_high: "mdi:molecule",
  polluted_air: "mdi:blur",
  humidity_high: "mdi:water-percent-alert",
  condensation_risk: "mdi:mushroom-outline",
  air_to_dry: "mdi:weather-windy",
  tank_full: "mdi:cup-water",
  heating_fault: "mdi:radiator-off",
  pellets_low: "mdi:sack-percent",
  noise_high: "mdi:volume-high",
  noisy_outside: "mdi:volume-off",
  bad_air_outside: "mdi:weather-hazy",
};

// Icon of a room by its name when its area has none (several languages, accents removed).
export const ROOM_ICONS = [
  [["salle de bain", "bath", "bad", "bano", "douche", "shower"], "mdi:shower"],
  [["toilet", "wc", "toalet", "gabinetto", "tualet", "stranisce", "тоалет", "туалет", "τουαλετ"], "mdi:toilet"],
  [["salle a manger", "dining", "essz", "comedor"], "mdi:table-chair"],
  [["chambre", "bedroom", "schlafzimmer", "kinderzimmer", "dormitorio", "habitacion", "nursery"], "mdi:bed"],
  [["salon", "sejour", "living", "wohnzimmer", "lounge"], "mdi:sofa"],
  [["cuisine", "kitchen", "kuche", "cocina"], "mdi:silverware-fork-knife"],
  [["bureau", "office", "buro", "arbeitszimmer", "despacho", "study"], "mdi:desk"],
  [["entree", "entrance", "entry", "eingang", "entrada"], "mdi:door"],
  [["couloir", "hallway", "corridor", "flur", "pasillo", "hall"], "mdi:door-open"],
  [["garage"], "mdi:garage"],
  [["buanderie", "cellier", "laundry", "waschkuche", "lavadero"], "mdi:washing-machine"],
  [["terrasse", "terrace", "balcon", "balcony", "balkon", "patio"], "mdi:table-furniture"],
  [["jardin", "garden", "garten", "yard"], "mdi:flower"],
];

export const UNITS = {
  co2_high: "ppm",
  can_close: "ppm",
  tvoc_high: "µg/m³",
  hcho_high: "µg/m³",
  polluted_air: "µg/m³",
  humidity_high: "%",
  air_to_dry: "g/m³",
  pellets_low: "%",
  noise_high: "dB",
  noisy_outside: "dB",
  bad_air_outside: "/6",
};
// Alerts whose threshold is a difference of temperatures: indoors from outdoors, the wall from the dew point.
export const DIFFERENCE_KINDS = new Set(["ventilate", "close_windows", "condensation_risk"]);
// Polluted air: by the reading over its threshold, fine particles or the air quality index.
export const unitOf = (alert) => (alert.kind === "polluted_air" && alert.metric === "aqi" ? "/6" : UNITS[alert.kind] || "°C");
