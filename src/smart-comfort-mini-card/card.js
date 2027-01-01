// ── Card ──
/**
 * Smart Comfort mini card: the alerts of the moment and the switches of Smart Comfort, at a glance.
 * Its button at the top right switches it to the full card (every alert, the rooms, the latest activity) and back;
 * a click anywhere outside the card brings it back to the compact view. It reads the entities of the integration,
 * so it works for any user.
 *
 * type: custom:smart-comfort-mini-card
 * title: Smart Comfort      # optional ("" for the default)
 * rooms: [Séjour, Chambre]  # optional: only these rooms, by their name in the panel
 * alerts: 3                 # alerts listed in the compact view
 * activity: 5               # activity entries in the full card (0: none)
 * zoom: false               # optional: no full card button
 * hold_duration: 60         # minutes of the alert buttons' boost and the device menu's pause and boost
 */
import { DOMAIN, SWITCHES, comfortMood, comfortScene, el, findEntities, fitPill, intlLocale, resolvedLanguage, openPanel, statusPill, stringsFor, translate } from "./shared.js";
import { BOOST_ACTIONS, HOLD_CHOICES, KIND_ICONS, NBSP, holdUnderPress, keepsFocus, roomName, watchOutside } from "./helpers.js";
import { STYLE } from "./styles.js";
import { STRINGS } from "./i18n/strings.js";

export class SmartComfortMiniCard extends HTMLElement {
  // The full card (smart-comfort-card) is this card always switched to its full view.
  static FULL = false;

  static getStubConfig() {
    return {};
  }

  static getConfigForm() {
    // Home Assistant's language when the label is asked for (the editor keeps the form).
    const hass = () => document.querySelector("home-assistant")?.hass;
    const t = (key) => stringsFor(hass()?.language)[key] ?? STRINGS.en[key];
    const rooms = findEntities(hass()).rooms.map((id) => roomName(hass()?.states?.[id]));
    return {
      schema: [
        { name: "title", selector: { text: {} } },
        { name: "show_title", default: true, selector: { boolean: {} } },
        { name: "show_subtitle", default: true, selector: { boolean: {} } },
        { name: "illustration", default: true, selector: { boolean: {} } },
        { name: "animations", default: true, selector: { boolean: {} } },
        {
          name: "illustration_theme",
          default: "auto",
          selector: { select: { mode: "dropdown", options: ["auto", "day", "night"].map((value) => ({ value, label: t(`theme_${value}`) })) } },
        },
        { name: "rooms", selector: { select: { multiple: true, custom_value: true, options: rooms } } },
        { name: "alerts", selector: { number: { min: 0, max: 10, mode: "box" } } },
        { name: "activity", selector: { number: { min: 0, max: 20, mode: "box" } } },
        { name: "zoom", default: true, selector: { boolean: {} } },
        { name: "hold_duration", default: 60, selector: { number: { min: 1, max: 1440, mode: "box", unit_of_measurement: "min" } } },
      ],
      computeLabel: (schema) => t(`f_${schema.name}`) || schema.name,
      computeHelper: (schema) => t(`h_${schema.name}`),
    };
  }

  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    holdUnderPress(this, () => this._render());
    this._zoomed = false;
    // The device menu (under the Devices button) open, and the duration picked in it (minutes).
    this._menu = false;
    this._menuDuration = null;
    // A tap or click outside the card, and not in a dialog opened from it, closes the device menu and brings the card
    // back to the compact view.
    this._outside = watchOutside(this, () => {
      if (this._menu) {
        this._menu = false;
        if (!this._zoomed) this._render();
      }
      if (this._zoomed) this._setZoom(false);
    });
  }

  setConfig(config) {
    if (!config || typeof config !== "object") throw new Error("Invalid configuration");
    this._config = { alerts: 3, activity: 5, ...config };
    // show_title / show_subtitle: the header's title / subtitle, hidden by the stylesheet
    this.toggleAttribute?.("hide-title", config.show_title === false);
    this.toggleAttribute?.("hide-subtitle", config.show_subtitle === false);
    this._shown = undefined;
    if (this._activity) this._activity.setConfig(this._activityConfig());
    this._render();
  }

  // Rendered again only when what it shows changes: the language, the states of the entities of Smart Comfort.
  set hass(hass) {
    this._hass = hass;
    if (this._activity) this._activity.hass = hass;
    if (this._signature() !== this._shown) this._render();
  }

  connectedCallback() {
    this._outside.on();
    this._watchPill();
    // The time left of the pauses and boosts, drawn again each minute (only when it changed: see _signature).
    this._tick = setInterval(() => {
      if (this._hass && this._config && this._signature() !== this._shown) this._render();
    }, 30000);
    // Never what keeps a process alive (the tests run the card in Node).
    this._tick?.unref?.();
    // Back on the page after leaving it: rendered again in the compact view.
    if (this._hass && this._config) this._render();
  }

  disconnectedCallback() {
    this._outside.off();
    clearInterval(this._tick);
    this._menu = false;
    this._unwatchPill();
    this._dropPress();
    // Left (another dashboard view, a conditional card hidden): back to the compact view on return.
    this._zoomed = false;
  }

  getCardSize() {
    if (this._zoomed) return 8;
    return 2 + Math.min(this._config?.alerts ?? 3, this._alerts().length);
  }

  getGridOptions() {
    return this._zoomed ? { columns: 12, min_columns: 6 } : { columns: 6, min_columns: 6 };
  }

  _t(key, values = {}) {
    return translate(this._hass?.language, key, values, (text) => translateDegrees(this._hass, text, values, (n) => this._number(n)));
  }

  /** "{n} alerts", with the plural form of the language (one, few, many, other). */
  _count(n) {
    let form = "other";
    try {
      form = new Intl.PluralRules(resolvedLanguage(this._hass?.language)).select(n);
    } catch (_err) {
      // An unknown locale: other.
    }
    const strings = stringsFor(this._hass?.language);
    const key = `alerts_${form}` in strings ? `alerts_${form}` : "alerts_other";
    return this._t(key, { n: this._number(n, 0) });
  }

  _number(value, digits = 1) {
    if (value === null || value === undefined || Number.isNaN(Number(value))) return "–";
    return new Intl.NumberFormat(intlLocale(this._hass), { maximumFractionDigits: digits }).format(Number(value));
  }

  _temp(value, difference = false) {
    const known = typeof value === "number";
    return `${this._number(known ? shownTemperature(this._hass, value, difference) : value)}${NBSP}${isFahrenheit(this._hass) ? "°F" : "°C"}`;
  }

  _time(iso) {
    return new Date(iso).toLocaleTimeString(intlLocale(this._hass), { hour: "2-digit", minute: "2-digit" });
  }

  /** The translated name of an alert kind (the states of the room sensors), else the kind itself. */
  _kind(kind) {
    const text = this._hass?.localize?.(`component.${DOMAIN}.entity.sensor.room.state.${kind}`);
    return text || kind.replace(/_/g, " ");
  }

  _state(id) {
    return id ? this._hass?.states?.[id] : undefined;
  }

  _rooms() {
    const only = this._config?.rooms;
    const ids = findEntities(this._hass).rooms.filter((id) => this._state(id));
    return only?.length ? ids.filter((id) => only.includes(roomName(this._state(id)))) : ids;
  }

  /** The active alerts (of the configured rooms), the ones to deal with first. */
  _alerts() {
    const list = this._state(findEntities(this._hass).alerts)?.attributes?.alerts;
    if (!Array.isArray(list)) return [];
    const only = this._config?.rooms;
    const alerts = only?.length ? list.filter((a) => only.includes(a.room_name)) : list;
    const quiet = (a) => (a.snoozed || a.handled ? 1 : 0);
    return [...alerts].sort((a, b) => quiet(a) - quiet(b));
  }

  /** The reading of an alert, in a few characters, in the unit of its kind. */
  _value(alert) {
    const ext = this._t("ext");
    switch (alert.kind) {
      case "too_hot":
      case "too_cold":
        return this._temp(alert.value);
      case "ventilate":
      case "close_windows":
        return `${this._temp(alert.temperature)} · ${ext} ${this._temp(alert.outdoor)}`;
      case "window_open_cold":
        return `${ext} ${this._temp(alert.outdoor ?? alert.value)}`;
      case "co2_high":
      case "can_close":
        return `${this._number(alert.value, 0)}${NBSP}ppm`;
      case "tvoc_high":
      case "hcho_high":
        return `${this._number(alert.value, 0)}${NBSP}µg/m³`;
      case "polluted_air":
        // Fine particles (PM2.5 or PM10), or the air quality index of the room.
        if (alert.metric === "aqi") return this._t("level", { value: this._number(alert.value, 0) });
        return `${this._number(alert.value, 0)}${NBSP}µg/m³`;
      case "humidity_high":
      case "pellets_low":
        return `${this._number(alert.value, 0)}${NBSP}%`;
      case "condensation_risk":
        return this._temp(alert.value, true);
      case "air_to_dry":
        return `${ext} −${this._number(alert.value)}${NBSP}g/m³`;
      case "tank_full":
        return "";
      case "heating_fault":
        return `${this._temp(alert.value)} → ${this._temp(alert.threshold)}`;
      case "noise_high":
        return `${this._number(alert.value, 0)}${NBSP}dB`;
      case "noisy_outside":
        return `${ext} ${this._number(alert.outdoor_noise ?? alert.value, 0)}${NBSP}dB`;
      case "bad_air_outside":
        return `${ext} ${this._t("level", { value: this._number(alert.outdoor_air ?? alert.value, 0) })}`;
      default:
        return alert.value === null || alert.value === undefined ? "" : this._number(alert.value);
    }
  }

  /** What the card depends on: the language, the zoom, the states of the entities it shows. */
  _signature() {
    const found = findEntities(this._hass);
    const ids = [found.alerts, found.day, ...found.rooms, ...Object.values(found.switches), ...Object.values(found.families)];
    const states = ids.map((id) => {
      const s = this._state(id);
      return s ? [s.state, s.last_updated, s.attributes] : null;
    });
    // The minute too while something is on hold: its time left shows.
    const minute = this._holds().length ? Math.floor(Date.now() / 60000) : 0;
    return JSON.stringify([this._hass?.language, this._hass?.user?.is_admin, !!this._hass?.panels?.["smart-comfort"], this._zoomed, this._menu, ids, states, this._night(), minute]);
  }

  /** Whether the header has the illustration (`illustration: false`: the classic header). */
  _illustrated() {
    return this._config?.illustration !== false;
  }

  /** Night illustration: forced by illustration_theme, else the dark theme alone (a light theme keeps the day after sunset). */
  _night() {
    const mode = this._config?.illustration_theme;
    if (mode === "night") return true;
    if (mode === "day") return false;
    return !!this._hass?.themes?.darkMode;
  }

  _setZoom(zoomed) {
    this._zoomed = zoomed;
    this._render();
    // Lovelace sizes the card again.
    this.dispatchEvent(new Event("iron-resize", { bubbles: true, composed: true }));
  }

  _activityConfig() {
    return { title: "", limit: this._config.activity, ...(this._config.animations === false ? { animations: false } : {}), ...(this._config.rooms?.length === 1 ? { room: this._config.rooms[0] } : {}) };
  }

  _render() {
    if (!this._config) return;
    // Held under a press (see holdUnderPress), drawn after its click.
    if (this._pressing) {
      this._dirty = true;
      return;
    }
    this._dirty = false;
    this._shown = this._signature();
    const root = this.shadowRoot;
    const kept = keepsFocus(this, root.activeElement);
    const focusHead = kept && ["open-panel", "zoom"].find((name) => root.activeElement?.classList?.contains(name));
    const focusSwitch = kept && root.activeElement?.dataset?.key;
    if (!this._card) {
      root.innerHTML = `<style>${STYLE}</style>`;
      this._card = document.createElement("ha-card");
      this._head = this._el("div", "head-box");
      this._top = this._el("div", "top");
      this._extra = this._el("div", "extra");
      this._card.append(this._head, this._top, this._extra);
      root.append(this._card);
    }
    this._card.classList.toggle("zoomed", this._zoomed);
    const found = findEntities(this._hass);
    // The illustrated header spans the card edge to edge, above the padded content; the classic one is in it.
    const banner = this._illustrated();
    const place = (header, content) => {
      this._place(this._head, banner ? [header] : []);
      this._place(this._top, [...(banner ? [] : [header]), ...content]);
      this._fitPill();
    };
    if (this._hass && !found.alerts) {
      place(this._header(null), [this._el("div", "empty", this._t("not_loaded"))]);
      this._showActivity(false);
      return;
    }
    const alerts = this._alerts();
    const children = [];
    const holds = this._holds();
    if (this._zoomed) {
      children.push(this._section("alerts_title", this._alertList(alerts, alerts.length, true), "mdi:bell-alert-outline"));
      if (holds.length) children.push(this._section("holds_title", this._holdList(holds), "mdi:timer-sand"));
      const rooms = this._rooms();
      if (rooms.length) children.push(this._section("rooms", this._roomGrid(rooms), "mdi:home-outline"));
      const suggestion = this._suggestion();
      if (suggestion) children.push(this._section("sg_title", suggestion, "mdi:lightbulb-on-outline"));
    } else {
      const shown = Math.max(0, this._config.alerts ?? 3);
      if (alerts.length && shown) children.push(this._alertList(alerts, shown, false));
      if (holds.length) children.push(this._holdList(holds));
    }
    children.push(this._switches(found));
    if (this._menu && this._state(found.switches.control)) children.push(this._deviceMenu(found));
    place(this._header(alerts), children);
    this._showActivity(this._zoomed && this._config.activity > 0);
    if (focusHead) root.querySelector(`.${focusHead}`)?.focus({ preventScroll: true });
    else if (focusSwitch) root.querySelector(`[data-key="${focusSwitch}"]`)?.focus({ preventScroll: true });
  }

  /**
   * The content of a box: a part that shows the same as before stays, with its focus and its running animations; only
   * the others are replaced. The rooms and devices its buttons act on count too, as they are not all written in it.
   */
  _place(box, parts) {
    if (!box.childNodes) {
      box.replaceChildren(...parts);
      return;
    }
    const { families } = findEntities(this._hass);
    const acts = JSON.stringify([
      this._holds().map((h) => [h.entity_id, h.room, h.family]),
      this._alerts().map((a) => [a.room, a.kind]),
      Object.values(families || {}).map((id) => this._state(id)?.state === "off"),
    ]);
    parts.forEach((part, i) => {
      part.drawnAs = [acts, part.outerHTML, ...[...part.querySelectorAll("ha-icon")].map((icon) => icon.icon)].join("\n");
      const old = box.childNodes[i];
      if (!old) box.append(part);
      else if (old.drawnAs !== part.drawnAs) old.replaceWith(part);
    });
    while (box.childNodes.length > parts.length) box.lastChild.remove();
  }

  /** The latest activity, in the full card: the activity card, kept across renders (one subscription). */
  _showActivity(show) {
    if (!show) {
      this._extra.replaceChildren();
      return;
    }
    if (!this._activity) {
      // Defined by the module imported above.
      this._activity = document.createElement("smart-comfort-activity-card");
      // Its ha-card blends into this one: no second background, border or shadow.
      for (const [name, value] of [["--ha-card-background", "transparent"], ["--ha-card-box-shadow", "none"], ["--ha-card-border-width", "0"]]) {
        this._activity.style.setProperty(name, value);
      }
      this._activity.setConfig(this._activityConfig());
      if (this._hass) this._activity.hass = this._hass;
    }
    if (!this._extra.contains(this._activity)) {
      this._extra.replaceChildren(this._sectionTitle("activity", "mdi:history"), this._activity);
    }
  }

  /**
   * Header like the other cards: a round badge whose icon colour is the status, the title and the status. Illustrated
   * (the default): over the room's wall, the illustration of the state at the right, a parquet strip at the bottom,
   * the zoom button in the corner. Classic (`illustration: false`): the status pill and the zoom button at the right.
   */
  _header(alerts) {
    const rooms = findEntities(this._hass).rooms.map((id) => this._state(id));
    const mood = comfortMood(alerts, rooms);
    const badge = this._el("span", `hbadge ${mood.level}`);
    badge.append(this._icon("mdi:home-thermometer"));
    const titles = this._el("div", "titles");
    const row = this._el("div", "trow");
    row.append(this._el("div", "hname", this._config.title || this._t("title")));
    titles.append(row);
    if (alerts) {
      // The status pill right after the title, in the icon's colour; the subtitle keeps the outdoor temperature.
      const outdoor = this._state(findEntities(this._hass).alerts)?.attributes?.outdoor_temperature;
      const status = alerts.length ? this._count(alerts.length) : this._t("all_good");
      row.append(statusPill(mood.level, status));
      // Today's type from the forecast (the day sensor), after the outdoor temperature.
      const day = this._state(findEntities(this._hass).day);
      const dayText =
        day && !["unknown", "unavailable"].includes(day.state)
          ? this._hass.formatEntityState?.(day) || this._hass.localize?.(`component.${DOMAIN}.entity.sensor.day.state.${day.state}`) || day.state
          : "";
      if (outdoor !== null && outdoor !== undefined) {
        const sub = this._el("div", "hsub", [this._t("outside", { value: this._temp(outdoor) }), dayText].filter(Boolean).join(" · "));
        sub.title = sub.textContent;
        titles.append(sub);
      }
    }
    const zoom = !this.constructor.FULL && this._config.zoom !== false ? this._zoomButton() : null;
    const buttons = [openPanel(this._hass, "overview", this._t("open_panel")), zoom].filter(Boolean);
    if (!this._illustrated()) {
      const header = this._el("div", "header");
      header.append(badge, titles, ...buttons);
      return header;
    }
    const header = this._el("div", `header banner ${mood.scene}${this._night() ? " night" : ""}`);
    const scene = this._el("div", "scene");
    scene.innerHTML = comfortScene(mood.scene, mood.level, this._night());
    const head = this._el("div", "head");
    head.append(badge, titles);
    header.append(scene, this._el("div", "ground"), head, ...buttons);
    return header;
  }

  // A pill on a line of its own leaves it for a moment to be measured: the card keeps the height it had before the
  // drawing meanwhile, or a page scrolled to its end would move up.
  _fitPill() {
    const { style } = this;
    if (style) style.minHeight = `${this._fitHeight || 0}px`;
    this._measurePill();
    if (!style) return;
    style.minHeight = "";
    this._fitHeight = this.offsetHeight;
  }

  // The status pill goes on the title row, right after the title, only when the whole title and the pill's whole
  // label fit there; otherwise it takes its own line under the subtitle (the subtitle then on one line). In the
  // banner, when title, subtitle and pill still do not fit above the ground strip (or the pill's label runs past the
  // text, over the picture), the pill keeps its dot only.
  // Measured after each render and on every new width (or once the web font is loaded), never by a fixed width.
  _measurePill() {
    fitPill(this.shadowRoot);
  }

  _watchPill() {
    if (typeof ResizeObserver !== "function") return;
    this._pillResize ??= new ResizeObserver((entries) => {
      // The exact width: a CSS breakpoint crossed by a fraction of a pixel changes the header too.
      const w = entries.at(-1).contentRect.width;
      if (w === this._pillWidth) return;
      this._pillWidth = w;
      cancelAnimationFrame(this._pillFrame);
      this._pillFrame = requestAnimationFrame(() => this._fitPill());
    });
    this._pillResize.observe(this);
    document.fonts?.ready?.then(() => this._fitPill());
  }

  _unwatchPill() {
    this._pillResize?.disconnect();
    this._pillWidth = null;
  }

  _zoomButton() {
    const label = this._t(this._zoomed ? "zoom_out" : "zoom_in");
    const button = this._el("button", "zoom");
    button.title = label;
    button.setAttribute("aria-label", label);
    button.setAttribute("aria-expanded", String(this._zoomed));
    button.append(this._icon(this._zoomed ? "mdi:arrow-collapse" : "mdi:arrow-expand"));
    button.addEventListener("click", (ev) => {
      ev.stopPropagation();
      this._setZoom(!this._zoomed);
    });
    return button;
  }

  _section(titleKey, content, icon) {
    const section = this._el("div", "section");
    section.append(this._sectionTitle(titleKey, icon), content);
    return section;
  }

  /** A section's title, like the other cards': its icon, then the name in small capitals. */
  _sectionTitle(titleKey, icon) {
    const title = this._el("div", "section-title");
    title.append(this._icon(icon), this._el("span", "", this._t(titleKey)));
    return title;
  }

  /** The alerts, the first `max` of them (and how many more); in the full card, with since when and their state. */
  _alertList(alerts, max, full) {
    const list = this._el("div", "alerts");
    if (!alerts.length) {
      list.append(this._el("div", "empty", this._t("no_alerts")));
      return list;
    }
    const rooms = findEntities(this._hass).rooms;
    for (const alert of alerts.slice(0, max)) {
      const quiet = alert.snoozed || alert.handled;
      const row = this._el("div", `alert${quiet ? " quiet" : ""}`);
      const badge = this._el("span", "abadge");
      badge.append(this._icon(KIND_ICONS[alert.kind] || "mdi:alert-circle-outline"));
      const main = this._el("div", "amain");
      const what = this._el("div", "awhat", `${alert.room_name} — ${this._kind(alert.kind)}`);
      // Its priority (severity), as the panel's.
      if (alert.severity) what.append(this._el("span", `aprio ${alert.severity}`, this._t(`sev_${alert.severity}`)));
      main.append(what);
      if (full) {
        const meta = [alert.since ? this._t("since", { time: this._time(alert.since) }) : null];
        if (alert.reminders) meta.push(this._t("reminder_n", { n: alert.reminders }));
        if (alert.flooded) meta.push(this._t("flooded"));
        if (alert.snoozed) meta.push(this._t("snoozed"));
        if (alert.handled) meta.push(this._t("handled"));
        if (alert.acknowledged) meta.push(this._t("acknowledged"));
        main.append(this._el("div", "ameta", meta.filter(Boolean).join(" · ")));
      }
      const action = this._alertAction(alert);
      if (action) main.append(action);
      row.append(badge, main, this._el("span", "avalue", this._value(alert)));
      const sensor = rooms.find((id) => roomName(this._state(id)) === alert.room_name);
      if (sensor) this._clickable(row, sensor);
      list.append(row);
    }
    if (alerts.length > max) list.append(this._el("div", "more", `+${this._number(alerts.length - max, 0)}`));
    return list;
  }

  /** The rooms: their temperature (else humidity, else CO₂, else PM2.5) and their worst alert. */
  _roomGrid(ids) {
    const grid = this._el("div", "rooms");
    for (const id of ids) {
      const state = this._state(id);
      const a = state.attributes || {};
      const alert = state.state !== "ok" && KIND_ICONS[state.state];
      const tile = this._el("div", `room${alert ? " alerting" : ""}`);
      tile.append(this._el("div", "rname", roomName(state)));
      let main = null;
      if (a.temperature !== null && a.temperature !== undefined) main = this._temp(a.temperature);
      const extras = [];
      if (a.humidity !== null && a.humidity !== undefined) extras.push(`${this._number(a.humidity, 0)}${NBSP}%`);
      if (a.co2 !== null && a.co2 !== undefined) extras.push(`${this._number(a.co2, 0)}${NBSP}ppm`);
      if (a.pm25 !== null && a.pm25 !== undefined) extras.push(`${this._number(a.pm25, 0)}${NBSP}µg/m³`);
      if (!main && extras.length) main = extras.shift();
      tile.append(this._el("div", "rvalue", main ?? "–"));
      const line = this._el("div", "rstate");
      if (alert) {
        line.append(this._icon(KIND_ICONS[state.state]), this._el("span", "", this._kind(state.state)));
      } else if (extras.length) {
        line.textContent = extras.join(" · ");
      } else {
        line.append(this._icon("mdi:check-circle-outline"), this._el("span", "", this._t("all_good")));
        line.classList.add("ok");
      }
      tile.append(line);
      const held = this._holds().filter((h) => h.room_name === roomName(state));
      // Why: the first device at work and its reason, else the airing advice (a pause or boost has its own badge).
      const busy = Object.values(a.devices || {}).find((d) => d?.reason && !["idle", "heat_off", "paused", "boosted"].includes(d.reason_code));
      const advice = a.airing?.advice;
      if (busy) tile.append(this._el("div", "rwhy", busy.reason));
      else if (advice && advice !== "keep_closed") tile.append(this._el("div", "rwhy", this._t(`adv_${advice}`)));
      const boost = held.find((h) => h.kind === "boost");
      const hold = boost || held[0];
      if (hold) {
        const key = boost ? "badge_boost" : "badge_pause";
        tile.append(this._el("span", `rhold ${hold.kind}`, this._t(key, { left: this._left(hold.until) })));
      }
      this._clickable(tile, id);
      grid.append(tile);
    }
    return grid;
  }

  /** The first learned suggestion (of the configured rooms), with Apply / Dismiss for an administrator. */
  _suggestion() {
    const list = this._state(findEntities(this._hass).alerts)?.attributes?.suggestions;
    const only = this._config?.rooms;
    const g = (Array.isArray(list) ? list : []).find((x) => !only?.length || only.includes(x.room_name));
    if (!g) return null;
    const box = this._el("div", "suggestion");
    const device = this._state(g.entity_id)?.attributes?.friendly_name || g.entity_id || "";
    const values = { room: g.room_name, alert: g.kind ? this._kind(g.kind) : "", count: g.count, value: g.value != null ? this._number(g.value, 1) : "", device };
    box.append(this._el("div", "sg-text", this._t(`sg_${g.type}`, values)));
    if (this._hass?.user?.is_admin) {
      const row = this._el("div", "sg-acts");
      for (const [key, accept] of [["sg_accept", true], ["sg_dismiss", false]]) {
        const b = this._el("button", `act${accept ? " on" : ""}`, this._t(key));
        b.addEventListener("click", (ev) => {
          ev.stopPropagation();
          this._hass.callWS({ type: `${DOMAIN}/suggestion`, suggestion: g.id, accept });
        });
        row.append(b);
      }
      box.append(row);
    }
    return box;
  }

  /** The switches of the integration: tinted when on, a tap turns them on or off. */
  _switches(found) {
    const row = this._el("div", "switches");
    for (const [key, iconOn, iconOff] of SWITCHES) {
      const id = found.switches[key];
      const state = this._state(id);
      if (!state) continue;
      const on = state.state === "on";
      const name = this._t(`sw_${key}`);
      // Device control on with a family left alone (air conditioners…): partial, the families named in the title.
      const alone =
        key === "control" && on
          ? Object.entries(found.families)
              .filter(([, familyId]) => this._state(familyId)?.state === "off")
              .map(([family]) => this._t(`fam_${family}`))
          : [];
      // Devices paused or boosted: partial too.
      const held = key === "control" && on && this._holds().length > 0;
      const button = this._el("button", `switch${on ? " on" : ""}${alone.length || held ? " part" : ""}`);
      button.dataset.key = `switch:${key}`;
      const notes = [];
      if (alone.length) notes.push(this._t("sw_partial", { families: alone.join(", ") }));
      if (held) notes.push(this._t("sw_held"));
      button.title = notes.length ? `${name} — ${notes.join(" · ")}` : `${name} — ${this._t(on ? "on" : "off")}`;
      button.setAttribute("aria-label", name);
      button.disabled = state.state === "unavailable";
      button.append(this._icon(on ? iconOn : iconOff), this._el("span", "slabel", name));
      if (key === "control") {
        // The Devices button opens its menu: the device control switch, a pause or a boost of every device.
        button.setAttribute("aria-expanded", String(this._menu));
        button.addEventListener("click", (ev) => {
          ev.stopPropagation();
          this._menu = !this._menu;
          this._render();
        });
      } else {
        button.setAttribute("aria-pressed", String(on));
        button.addEventListener("click", (ev) => {
          ev.stopPropagation();
          this._hass.callService("switch", on ? "turn_off" : "turn_on", { entity_id: id });
        });
      }
      row.append(button);
    }
    return row;
  }

  /** The pauses and boosts under way (of the configured rooms), soonest over first. */
  _holds() {
    const list = this._state(findEntities(this._hass).alerts)?.attributes?.holds;
    if (!Array.isArray(list)) return [];
    const only = this._config?.rooms;
    const now = Date.now();
    return list.filter((h) => Date.parse(h.until) > now && (!only?.length || only.includes(h.room_name)));
  }

  /** Minutes of a pause or a boost: the card's hold_duration (60 by default). */
  _holdMinutes() {
    const minutes = Number(this._config?.hold_duration);
    return Number.isFinite(minutes) && minutes >= 1 ? Math.min(1440, Math.round(minutes)) : 60;
  }

  /** A duration in minutes, in words: "45 min", "1 h", "1 h 10". */
  _duration(minutes) {
    if (minutes < 60) return this._t("dur_min", { n: this._number(minutes, 0) });
    const h = Math.floor(minutes / 60);
    const m = minutes % 60;
    return m ? this._t("dur_hm", { h: this._number(h, 0), m: String(m).padStart(2, "0") }) : this._t("dur_h", { h: this._number(h, 0) });
  }

  /** The time left until `iso`, in words (at least a minute). */
  _left(iso) {
    return this._duration(Math.max(1, Math.ceil((Date.parse(iso) - Date.now()) / 60000)));
  }

  /** Call an action of Smart Comfort; a refusal (nothing to boost…) leaves the card as it is. */
  _call(service, data) {
    Promise.resolve(this._hass.callService(DOMAIN, service, data)).catch(() => {});
  }

  /** The families of a room the device control runs now: those the room has, their switch and the control's on. */
  _runnable(roomId, families) {
    const found = findEntities(this._hass);
    if (this._state(found.switches.control)?.state !== "on") return [];
    const sensor = found.rooms.map((id) => this._state(id)).find((st) => st?.attributes?.room_id === roomId);
    const has = sensor?.attributes?.families || [];
    return families.filter((f) => has.includes(f) && this._state(found.families[f])?.state !== "off");
  }

  /**
   * The button of an alert a device of its room can work on (too hot: cool, too cold: heat, polluted: purify, damp:
   * dry): a boost of those devices for hold_duration. While they're boosted, the time left; a tap ends it.
   */
  _alertAction(alert) {
    const action = BOOST_ACTIONS[alert.kind];
    if (!action || !alert.room) return null;
    const [label, wanted] = action;
    const families = this._runnable(alert.room, wanted);
    if (!families.length) return null;
    const boosted = this._holds().filter((h) => h.kind === "boost" && h.room === alert.room && families.includes(h.family));
    const button = this._el("button", `act${boosted.length ? " on" : ""}`);
    button.dataset.key = `act:${alert.room}:${alert.kind}`;
    if (boosted.length) {
      button.append(this._icon("mdi:rocket-launch-outline"), this._el("span", "", this._t("boosting", { left: this._left(boosted[0].until) })));
      button.title = this._t("hold_end");
      button.setAttribute("aria-pressed", "true");
    } else {
      button.append(this._icon("mdi:rocket-launch-outline"), this._el("span", "", this._t(`act_${label}`, { d: this._duration(this._holdMinutes()) })));
      button.setAttribute("aria-pressed", "false");
    }
    button.addEventListener("click", (ev) => {
      // Not the row's click (its room's more-info).
      ev.stopPropagation();
      if (boosted.length) this._call("resume_control", { devices: boosted.map((h) => h.entity_id) });
      else this._call("boost", { rooms: [alert.room], families, duration: this._holdMinutes() });
    });
    return button;
  }

  /** The pauses and boosts under way, one line per room and kind: its devices, the time left, a button to end it. */
  _holdList(holds) {
    const list = this._el("div", "holds");
    const groups = new Map();
    for (const hold of holds) {
      const key = `${hold.room}|${hold.kind}`;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(hold);
    }
    for (const group of groups.values()) {
      const first = group[0];
      const row = this._el("div", `hold ${first.kind}`);
      row.append(this._icon(first.kind === "boost" ? "mdi:rocket-launch-outline" : "mdi:pause"));
      const what = this._t(first.kind === "boost" ? "hold_boost" : "hold_pause");
      const names = group.map((h) => h.name).join(", ");
      row.append(this._el("span", "htext", `${first.room_name} · ${names} · ${what} · ${this._left(first.until)}`));
      const end = this._el("button", "hend");
      end.dataset.key = `hold:${first.room}:${first.kind}`;
      end.setAttribute("aria-label", this._t("hold_end"));
      end.title = this._t("hold_end");
      end.append(this._icon("mdi:close"));
      end.addEventListener("click", (ev) => {
        ev.stopPropagation();
        this._call("resume_control", { devices: group.map((h) => h.entity_id) });
      });
      row.append(end);
      list.append(row);
    }
    return list;
  }

  /** The Devices button's menu: the device control switch, then a pause or a boost of every device, for a while. */
  _deviceMenu(found) {
    const menu = this._el("div", "menu");
    const control = this._state(found.switches.control);
    const on = control?.state === "on";
    const toggle = this._el("button", `mtoggle${on ? " on" : ""}`);
    toggle.dataset.key = "menu:control";
    toggle.setAttribute("role", "switch");
    toggle.setAttribute("aria-checked", String(on));
    toggle.append(this._el("span", "mlabel", this._t("menu_control")), this._el("span", "knob"));
    toggle.addEventListener("click", (ev) => {
      ev.stopPropagation();
      this._hass.callService("switch", on ? "turn_off" : "turn_on", { entity_id: found.switches.control });
    });
    menu.append(toggle);
    if (!on) return menu;
    const only = this._config?.rooms;
    menu.append(this._el("div", "mtitle", this._t(only?.length ? "menu_rooms" : "menu_home")));
    const minutes = this._menuDuration ?? this._holdMinutes();
    const chips = this._el("div", "chips");
    for (const choice of [...new Set([...HOLD_CHOICES, this._holdMinutes()])].sort((a, b) => a - b)) {
      const chip = this._el("button", `chip${choice === minutes ? " sel" : ""}`, this._duration(choice));
      chip.dataset.key = `menu:${choice}`;
      chip.setAttribute("aria-pressed", String(choice === minutes));
      chip.addEventListener("click", (ev) => {
        ev.stopPropagation();
        this._menuDuration = choice;
        this._render();
      });
      chips.append(chip);
    }
    menu.append(chips);
    const buttons = this._el("div", "mbtns");
    for (const [service, key, icon] of [
      ["pause_control", "pause_all", "mdi:pause"],
      ["boost", "boost_all", "mdi:rocket-launch-outline"],
    ]) {
      const button = this._el("button", `mbtn ${key}`);
      button.dataset.key = `menu:${key}`;
      button.append(this._icon(icon), this._el("span", "", this._t(key)));
      button.addEventListener("click", (ev) => {
        ev.stopPropagation();
        this._call(service, { duration: minutes, ...(only?.length ? { rooms: only } : {}) });
        this._menu = false;
        this._render();
      });
      buttons.append(button);
    }
    menu.append(buttons);
    return menu;
  }

  /** Opens the more-info dialog of `entityId` on a click, Enter or Space. */
  _clickable(node, entityId) {
    node.classList.add("clickable");
    node.setAttribute("role", "button");
    node.setAttribute("tabindex", "0");
    const open = () => {
      const event = new Event("hass-more-info", { bubbles: true, composed: true });
      event.detail = { entityId };
      this.dispatchEvent(event);
    };
    node.addEventListener("click", open);
    node.addEventListener("keydown", (ev) => {
      if (ev.key !== "Enter" && ev.key !== " ") return;
      // A key on a button inside (an alert's boost) is that button's.
      if (ev.target && ev.target !== node) return;
      ev.preventDefault();
      open();
    });
  }

  _icon(name) {
    const icon = document.createElement("ha-icon");
    icon.icon = name;
    return icon;
  }

  _el(tag, cls, text) {
    return el(tag, cls, text);
  }
}
