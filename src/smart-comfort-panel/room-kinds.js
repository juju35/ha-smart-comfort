// ── What a room is drawn as ──
// From its icon (its area's, else guessed from its name) and its type: the furniture of house-furniture.js.
const ROOM_KINDS = [
  [/baby|cradle|teddy|bunk/, "kids"],
  [/bed/, "bedroom"],
  [/toilet|paper-roll/, "toilet"],
  [/shower|bath/, "bathroom"],
  [/sofa|television|fireplace|table-chair|seat/, "living"],
  [/silverware|fridge|stove|countertop|chef|food|pot/, "kitchen"],
  [/desk|laptop|monitor|briefcase|book/, "office"],
  [/garage|car/, "garage"],
  [/door|stairs|coat|hanger/, "hall"],
  [/washing|tumble|warehouse|archive|glass-wine|bottle-wine|water-boiler|home-floor-b/, "cellar"],
];
const KIDS = /\b(kid|child|enfant|kinder|bebe|baby|nursery|nino|bambin|barn|dziec|copii|det)/;

export function roomKind(panel, room) {
  const conf = (panel._config?.options?.rooms || []).find((r) => r.name === room.name) || room;
  const name = (room.name || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const icon = panel._roomIcon(conf);
  const found = ROOM_KINDS.find(([words]) => words.test(icon))?.[1];
  if ((!found || found === "bedroom") && KIDS.test(name)) return "kids";
  if (found) return found;
  if (room.type === "bedroom" || room.type === "bathroom") return room.type;
  return room.is_annex ? "cellar" : "living";
}
