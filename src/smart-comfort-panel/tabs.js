// ── Tabs ──
export const TABS = ["overview", "climate_tab", "activity", "rooms", "outdoors", "alerts", "schedule", "yaml_tab", "settings"];
// Activity tab: its filters (a failed command goes with what it was sent to), the icons of its lines, the lines kept.
// Covers and the simulated lines are filters of their own: a cover's lines leave the devices', a simulated line stays in
// its group too.
export const ACTIVITY_GROUPS = {
  devices: new Set(["device", "display", "reset"]),
  covers: new Set(),
  lights: new Set(["lighting", "presence_on", "presence_off"]),
  notifications: new Set(["notified", "cleared"]),
  manual: new Set(["manual"]),
  simulated: new Set(),
};
export const ACTIVITY_ICONS = {
  device: "mdi:fan",
  lighting: "mdi:lightbulb-auto-outline",
  presence_on: "mdi:motion-sensor",
  presence_off: "mdi:motion-sensor-off",
  display: "mdi:led-off",
  notified: "mdi:bell-ring-outline",
  cleared: "mdi:bell-check-outline",
  manual: "mdi:hand-back-right-outline",
  reset: "mdi:clock-check-outline",
  failed: "mdi:alert-circle-outline",
};
export const ACTIVITY_MAX = 300;

/** The filter of an activity line. A failed command counts as what it was sent to: a light's with the lights. */
export const activityGroup = (entry) => {
  if (["device", "failed", "manual", "reset"].includes(entry.kind) && String(entry.entity_id || "").startsWith("cover.")) return "covers";
  if (entry.kind === "failed") {
    if (String(entry.target || "").startsWith("display_")) return "devices";
    return String(entry.action || entry.entity_id || "").startsWith("light.") ? "lights" : "devices";
  }
  return Object.entries(ACTIVITY_GROUPS).find(([, kinds]) => kinds.has(entry.kind))?.[0];
};
/** The line is in the filter: its group, or simulated for the simulated filter. */
export const inActivityGroup = (entry, group) =>
  group === "all" || (group === "simulated" ? !!entry.simulated : activityGroup(entry) === group);
// Addresses of the tabs of earlier versions, and /climate for the Climate tab.
export const OLD_TABS = { notifications: "settings", control: "settings", climate: "climate_tab" };
