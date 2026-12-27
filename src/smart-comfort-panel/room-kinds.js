// ── What a room is drawn as ──
// The illustration picked in the settings, else what its name or its area's icon tells, else its type.
import { roomTold } from "./room-names.js";

/** What the room is without a choice; null when nothing tells it. */
export function roomGuess(panel, conf, type) {
  const told = roomTold(conf.name, panel._hass.areas?.[conf.area]?.icon, panel._hass.language);
  if (told) return told;
  if (type === "bedroom" || type === "bathroom") return type;
  return conf.type === "annex" ? "cellar" : null;
}

/** What a room is, picked or told; null when nothing tells it. */
export function roomKnown(panel, room) {
  const conf = (panel._config?.options?.rooms || []).find((r) => r.name === room.name) || { name: room.name, type: room.is_annex ? "annex" : undefined };
  return conf.illustration || roomGuess(panel, conf, room.type);
}

export const roomKind = (panel, room) => roomKnown(panel, room) || "living";
