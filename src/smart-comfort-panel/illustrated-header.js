// ── Illustrated header ─────────────────────────────────────────────────────────────────────────────────────────────
// The panel's top bar: Smart Comfort's icon in a frosted badge, its title and status pill on a wall, the living room at
// the right (header-scenes.js) with the open tab's own piece in front, and a 10 px floor. The tabs' own header is a
// card of the page (_tabHeader). Night with Home Assistant's dark theme, no motion with prefers-reduced-motion.
import { HS_WALLS, hsScene } from "./header-scenes.js";
import { roomKind } from "./room-kinds.js";
import { intlLocale } from "./language.js";
// The rooms the top bar has a picture of, for each illustration
const SCB_ROOMS = {
  kitchen: "kitchen", office: "office", bathroom: "bathroom", toilet: "toilet", garage: "garage",
  bedroom: "bedroom", teen: "bedroom", guest: "bedroom", baby: "kids", kids: "kids", hall: "hall", corridor: "hall",
  cellar: "cellar", laundry: "cellar", workshop: "cellar", attic: "cellar",
};

export const SCB_TONES = { good: "#43a047", warn: "#f5b400", bad: "#e5484d", info: "#2f80ed", idle: "#8a96a6" };
export const SCB_ICONS = {
  overview: "mdi:home-thermometer",
  climate_tab: "mdi:home-thermometer-outline",
  activity: "mdi:history",
  rooms: "mdi:floor-plan",
  outdoors: "mdi:tree-outline",
  alerts: "mdi:bell-ring-outline",
  schedule: "mdi:calendar-clock",
  settings: "mdi:cog-outline",
  yaml_tab: "mdi:code-braces",
};
// The status the header shows (as the cards' comfortMood): an alert to deal with first (heat, cold, else a warning
// sign), then a device cooling a room, then the alerts only snoozed or handled
export function scbMood(alerts, rooms) {
  const open = alerts.filter((a) => !a.snoozed && !a.handled);
  if (open.length) {
    const level = open.some((a) => a.severity === "critical") ? "critical" : "warning";
    if (open.some((a) => a.kind === "too_hot")) return { scene: "hot", level };
    if (open.some((a) => a.kind === "too_cold" || a.kind === "window_open_cold")) return { scene: "cold", level };
    return { scene: "warn", level };
  }
  const cooling = rooms.some((r) => Object.values(r.devices || {}).some((d) => ["cool", "cool_night", "on", "on_night"].includes(d?.target) || String(d?.target || "").startsWith("cool:")));
  return { scene: cooling ? "cool" : "ok", level: "ok" };
}

// A room's tone from its alerts: critical, to watch, else fine
export function scbRoomTone(room) {
  const alerts = room.alerts || [];
  return alerts.some((a) => a.severity === "critical") ? "bad" : alerts.length ? "warn" : "good";
}

/** What the top bar's picture shows: the state of the home, and what the open tab's piece needs. */
export function scbView(panel, s, tone, extra) {
  const scene = extra.mood?.scene || "ok";
  const now = new Date();
  const zone = { timeZone: panel._hass?.config?.time_zone || undefined };
  const locale = intlLocale(panel._hass);
  const [h, m] = now
    .toLocaleTimeString("en-GB", { ...zone, hour: "2-digit", minute: "2-digit" })
    .split(":").map(Number);
  const out = {
    scene,
    critical: extra.mood?.level === "critical",
    heating: (s?.rooms || []).some((r) => r.heating_now),
    score: extra.score ?? 100,
    c: SCB_TONES[tone] || SCB_TONES.good,
    lines: extra.lines || ["good", "good", "good"],
    hour: h * 30 + m / 2,
    minute: m * 6,
    time: `${h}:${String(m).padStart(2, "0")}`,
  };
  const degrees = (v) => (typeof v === "number" ? `${Math.round(panel._inShownUnit(v))}°` : "");
  const living = (s?.rooms || []).filter((r) => !r.is_annex);
  if (panel._tab === "climate_tab") {
    const fills = { good: "#a9d8ad", warn: "#fbd48c", bad: "#f5a59c" };
    out.tank = degrees(s?.water_heater?.temperature);
    out.cells = living.filter((r) => typeof r.temperature === "number").slice(0, 4).map((r) => [fills[scbRoomTone(r)], degrees(r.temperature)]);
    const set = living.map((r) => r.setpoint).filter((v) => typeof v === "number");
    out.setpoint = set.length ? degrees(Math.max(...set)) : "";
    out.fog = living.some((r) => typeof r.dew_margin === "number" && r.dew_margin < 2);
  } else if (panel._tab === "rooms") {
    // The rooms with an alert first
    const rank = { bad: 0, warn: 1, good: 2 };
    out.rooms = [...living]
      .sort((a, b) => rank[scbRoomTone(a)] - rank[scbRoomTone(b)])
      .slice(0, 3)
      .map((r) => [SCB_ROOMS[roomKind(panel, r)] || "living", scbRoomTone(r), !!r.heating_now]);
  } else if (panel._tab === "outdoors") {
    out.air = typeof s?.outdoor_air === "number" ? Math.round(s.outdoor_air) : null;
  } else if (panel._tab === "alerts") {
    out.alerts = (s?.alerts || []).map((a) => ({ critical: "bad", warning: "warn" })[a.severity] || "info");
    out.count = out.alerts.length;
  } else if (panel._tab === "schedule") {
    // Monday to Friday, their initials (2026-01-05 is a Monday)
    out.days = [5, 6, 7, 8, 9].map((d) => new Date(Date.UTC(2026, 0, d)).toLocaleDateString(locale, { weekday: "narrow", timeZone: "UTC" }));
  }
  return out;
}

/** The top bar: Smart Comfort, the points to watch as its pill, the comfort score first on the line under it. */
export function scbBanner(panel) {
  const s = panel._status || null;
  const night = Boolean(panel._hass?.themes?.darkMode);
  let tone = "idle";
  let pill = "";
  let sub = "";
  let extra = {};
  if (s && (panel._config?.options?.rooms?.length || panel._config?.options?.outdoors?.length)) {
    const c = panel._comfort(s);
    const label = panel._t("sc_score");
    tone = c.tone;
    pill = c.points ? panel._t(c.points === 1 ? "sc_point" : "sc_points", { n: c.points }) : panel._t("sc_all_good");
    sub = [`${label.charAt(0).toUpperCase()}${label.slice(1)} ${c.score} / 100`, `${panel._t("outdoor")} ${panel._degrees(s.outdoor_temperature)}`, ...(s.night ? [panel._t("quiet_night")] : [])].join(" · ");
    const tones = (s.rooms || []).filter((r) => !r.is_annex).map(scbRoomTone);
    const worst = (list) => (list.includes("bad") ? "bad" : list.includes("warn") ? "warn" : "good");
    extra = { score: c.score, lines: [worst(tones.slice(0, 2)), worst(tones.slice(2, 4)), worst(tones.slice(4))], mood: scbMood(s.alerts || [], s.rooms || []) };
  }
  const view = scbView(panel, s, tone, extra);
  const wall = HS_WALLS[view.scene].slice(night ? 2 : 0, night ? 4 : 2);
  const el = document.createElement("div");
  el.className = `shbanner ${tone}${night ? " night" : ""} head`;
  el.style.setProperty("--sh-wall", `linear-gradient(${wall})`);
  // The state's colour, for the round badge and the status pill
  el.style.setProperty("--tone", SCB_TONES[tone] || SCB_TONES.idle);
  const esc = (v) => String(v).replace(/[&<>"]/g, (ch) => `&#${ch.charCodeAt(0)};`);
  const scene = `${hsScene(panel._tab, view, night)}<div class="shground"></div>`;
  el.innerHTML = `${scene}<div class="shhead"><span class="shbadge" aria-hidden="true"><ha-icon icon="${SCB_ICONS.overview}"></ha-icon></span>
      <div class="shtitles"><div class="shtrow"><span class="shtitle">Smart Comfort</span>${pill ? `<span class="shpill">${esc(pill)}</span>` : ""}</div>
        ${sub ? `<span class="shsub" title="${esc(sub)}">${esc(sub)}</span>` : ""}</div></div>`;
  return el;
}
