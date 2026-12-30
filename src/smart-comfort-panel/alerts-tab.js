// ── Alerts tab ──
// The Alerts tab: each kind of alert (on or off, its threshold, its severity), by group of rooms. Methods of
// SmartComfortPanel, copied onto its prototype at registration.
import { DIFFERENCE_KINDS, KIND_ICONS, UNITS } from "./constants.js";
import { clone, diff, merged } from "./configuration.js";
import { bool, minutes, num } from "./form.js";
import { isFahrenheit, toCelsius } from "./units.js";

export class SmartComfortPanelAlerts {

  _alertSchema(kind, defaults, inherit = false) {
    const unit = UNITS[kind] || "°C";
    const fields = [];
    const choice = (options) => ({
      select: { mode: "dropdown", options: [...(inherit ? [{ value: "", label: this._t("inherit") }] : []), ...options] },
    });
    if (inherit) {
      fields.push({
        name: "enabled",
        selector: choice([
          { value: "on", label: this._t("enabled") },
          { value: "off", label: this._t("disabled") },
        ]),
      });
    } else {
      fields.push({ name: "enabled", selector: bool });
    }
    if ("threshold" in defaults) fields.push({ name: "threshold", selector: num(unit, { difference: DIFFERENCE_KINDS.has(kind) }) });
    for (const key of ["min_indoor", "min_outdoor", "max_outdoor"]) {
      if (key in defaults) fields.push({ name: key, selector: num("°C") });
    }
    if ("max_outdoor_noise" in defaults) fields.push({ name: "max_outdoor_noise", selector: num("dB", { min: 0 }) });
    if ("max_outdoor_air" in defaults) fields.push({ name: "max_outdoor_air", selector: num("/6", { min: 1, max: 6 }) });
    // Polluted air: PM10 and the air quality index besides PM2.5 (the threshold).
    const polluted = "pm10_threshold" in defaults;
    if (polluted) {
      fields.push(
        { name: "pm10_threshold", selector: num("µg/m³", { min: 0 }) },
        { name: "aqi_threshold", selector: num("/6", { min: 1, max: 6 }) }
      );
    }
    fields.push(
      { name: "severity", selector: choice(this._options("severity", this._config.severities)) },
      this._advanced([
        { name: "hysteresis", selector: num(unit, { min: 0 }) },
        ...(polluted
          ? [
              { name: "pm10_hysteresis", selector: num("µg/m³", { min: 0 }) },
              { name: "aqi_hysteresis", selector: num("/6", { min: 0 }) },
            ]
          : []),
        { name: "delay", selector: minutes() },
        { name: "escalation", selector: num(unit, { min: 0 }) },
      ])
    );
    return fields;
  }

  /** An alert's line in the table: its threshold, its priority (severity), its delay, its reminders and whether it is
   * on. The critical ones are reminded until acknowledged (critical_reminders), the others every `reminder` minutes. */
  _alertColumns(kind, settings, general) {
    const row = this._el("span", `al-cols${settings.enabled === false ? " off" : ""}`);
    const unit = UNITS[kind] || "°C";
    const threshold = typeof settings.threshold === "number" ? unit === "°C" ? this._degrees(settings.threshold, 1, DIFFERENCE_KINDS.has(kind)) : `${this._format(settings.threshold)}${unit === "/6" ? "/6" : ` ${unit}`}` : "—";
    const severity = settings.severity || "info";
    const tone = severity === "critical" ? "bad" : severity === "warning" ? "warn" : "info";
    const priority = this._el("span", `kpi ${tone} al-prio`, this._options("severity", [severity])[0].label.split(" (")[0]);
    const reminders =
      severity === "critical" && String(general.critical_reminders || "").trim()
        ? this._t("al_until_ack", { list: String(general.critical_reminders).split(/[,\s]+/).filter(Boolean).join(" · ") })
        : Number(general.reminder) > 0
          ? this._t("al_every", { n: general.reminder })
          : this._t("al_none");
    const on = this._el("span", `al-on${settings.enabled === false ? "" : " on"}`);
    on.setAttribute("aria-label", this._t(settings.enabled === false ? "disabled" : "enabled"));
    row.append(this._el("span", "", threshold), priority, this._el("span", "", typeof settings.delay === "number" ? this._t("dur_min", { n: settings.delay }) : "—"), this._el("span", "", reminders), on);
    return row;
  }

  /** The header: the alerts under way, and the household mode. */
  _alertsHeader() {
    const s = this._status;
    const pills = this._el("div", "filters");
    for (const a of s?.alerts || []) {
      const tone = a.severity === "critical" ? "bad" : a.severity === "warning" ? "warn" : "info";
      pills.append(this._el("span", `kpi ${tone} al-pill`, `${a.room_name} — ${this._kindName(a.kind)}${a.snoozed ? ` · ${this._t("snoozed")}` : ""}`));
    }
    if (!pills.children.length) pills.append(this._el("div", "empty", this._t("no_alerts")));
    return this._tabHeader("alerts", {
      tone: s ? this._comfort(s).tone : "idle",
      pill: s ? `${this._t("active_alerts")} · ${(s.alerts || []).length}` : "",
      actions: s ? [this._alertModes(s)] : [],
      below: s ? [pills] : [],
    });
  }

  _renderAlerts(content) {
    const general = merged(this._config.defaults.general, this._draft);
    content.append(this._alertsHeader());
    // The kinds of alert as a table, for the living spaces or the annexes; a line opens its settings.
    const annex = !!this._alertsAnnex;
    const card = this._card(this._t("al_types"), "mdi:bell-alert-outline");
    const seg = this._el("span", "seg");
    for (const [key, on] of [["grp_living_space", !annex], ["grp_annex", annex]]) {
      const b = this._el("button", `pill${on ? " on" : ""}`, this._t(key));
      b.setAttribute("aria-pressed", String(on));
      b.addEventListener("click", () => {
        this._alertsAnnex = key === "grp_annex";
        this._renderTab();
      });
      seg.append(b);
    }
    card.children[0]?.append(this._el("span", "grow"), seg);
    card.append(this._el("div", "help", this._t(annex ? "annex_alerts_help" : "alerts_help")));
    const head = this._el("div", "al-head");
    for (const key of ["al_col_alert", "al_col_threshold", "al_col_priority", "al_col_delay", "al_col_reminders", "al_col_on"]) head.append(this._el("span", "", this._t(key)));
    card.append(head);
    if (annex) this._alertGroup(card, this._config.defaults.annex_alerts || {}, "annex_alerts", "annex", general);
    else this._alertGroup(card, this._config.defaults.alerts, "alerts", "alert", general);
    content.append(card);
    this._renderSeasonal(content);
    // The household alerts, the flood guard and what each household mode sends (set in Settings → Notifications).
    const bottom = this._el("div", "alb-bottom");
    const household = this._card(this._t("al_household"), "mdi:home-alert-outline");
    const rooms = Number(general.household_min_rooms) || 0;
    household.append(this._el("div", "help", rooms ? this._t("al_household_on", { n: rooms }) : this._t("al_household_off")));
    const flood = this._card(this._t("al_flood"), "mdi:waves");
    const count = Number(general.flood_guard_count) || 0;
    flood.append(this._el("div", "help", count ? this._t("al_flood_on", { n: count, m: general.flood_guard_minutes }) : this._t("al_flood_off")));
    // The rooms held back now: unfold one to see its kinds of alert and when its summary goes out at the latest.
    const roomName = (id) => (this._status?.rooms || []).find((r) => r.room_id === id)?.name || id;
    for (const [room, f] of Object.entries(this._status?.floods || {})) {
      const item = document.createElement("details");
      item.className = "flood-item";
      const summary = document.createElement("summary");
      summary.textContent = this._t("al_flood_room", { room: roomName(room), count: f.count, time: this._time(f.since) });
      item.append(summary);
      const kinds = (f.kinds || []).map((k) => this._kindName(k)).join(", ");
      item.append(this._el("div", "alert-meta", this._t("al_flood_detail", { kinds, time: this._time(f.until) })));
      flood.append(item);
    }
    for (const c of [household, flood]) {
      const link = this._el("button", "link", this._t("al_change"));
      link.addEventListener("click", () => this._goTab("settings"));
      c.append(link);
    }
    bottom.append(household, flood, this._alertMatrix());
    content.append(bottom);
  }

  /** The household mode: one pill per mode (the chosen one on), the mode in force when automatic. */
  _alertModes(s) {
    const box = this._el("div", "th-modes");
    const row = this._el("div", "filters");
    row.setAttribute("role", "group");
    row.setAttribute("aria-label", this._t("mode_title"));
    const chosen = s.household_mode || "auto";
    for (const mode of ["auto", "home", "away", "vacation", "guests"]) {
      const label = mode === "auto" ? this._t("mode_auto", { mode: this._t(`mode_${s.mode || "home"}`) }) : this._t(`mode_${mode}`);
      const b = this._el("button", `pill${mode === chosen ? " on" : ""}`, label);
      b.setAttribute("aria-pressed", String(mode === chosen));
      b.addEventListener("click", () => {
        const entity = Object.values(this._hass.entities || {}).find(
          (e) => e.platform === "smart_comfort" && e.entity_id.startsWith("select.") && e.translation_key === "household_mode"
        );
        this._hass.callService("select", "select_option", { entity_id: entity?.entity_id || "select.smart_comfort_household_mode", option: mode });
      });
      row.append(b);
    }
    box.append(this._el("span", "th-help", this._t("mode_title")), row);
    return box;
  }

  /** What each household mode sends: every severity at home and with guests, the critical ones only when away. */
  _alertMatrix() {
    const card = this._card(this._t("al_matrix"), "mdi:table-eye");
    const grid = this._el("div", "al-matrix");
    const severities = ["critical", "warning", "info"];
    grid.append(this._el("span"), ...severities.map((sv) => this._el("b", "", this._options("severity", [sv])[0].label.split(" (")[0])));
    for (const mode of ["home", "away", "vacation", "guests"]) {
      grid.append(this._el("span", "", this._t(`mode_${mode}`)));
      for (const sv of severities) {
        const sent = sv === "critical" || mode === "home" || mode === "guests";
        const cell = this._el("span", `dot-cell${sent ? " on" : ""}`, sent ? "●" : "○");
        cell.setAttribute("aria-label", this._t(sent ? "al_sent" : "al_panel_only"));
        grid.append(cell);
      }
    }
    card.append(grid, this._el("div", "help", this._t("al_matrix_help")));
    return card;
  }

  /** The per-kind alert sections of a defaults group (living spaces or annexes), reading and writing `draftKey`. */
  _alertGroup(card, defaults, draftKey, prefix, general = {}) {
    for (const kind of this._config.kinds) {
      const own = this._draft[draftKey]?.[kind] || {};
      const settings = merged(defaults[kind], own);
      this._section(card, `${prefix}:${kind}`, KIND_ICONS[kind], this._kindName(kind), this._alertColumns(kind, settings, general), (body) =>
        body.append(
          this._form(
            this._alertSchema(kind, defaults[kind]),
            settings,
            (value) => {
              const alerts = (this._draft[draftKey] = this._draft[draftKey] || {});
              alerts[kind] = diff(value, defaults[kind]);
              if (!Object.keys(alerts[kind]).length) delete alerts[kind];
              if (!Object.keys(this._draft[draftKey]).length) delete this._draft[draftKey];
            },
            (f) => (f.type === "expandable" ? f.title : this._label("alert", f.name)),
            (f) => this._helper("alert", f.name)
          )
        )
      );
    }
  }

  /** The seasonal targets' options: DEFAULT_SEASONAL with the draft on top (targets nested two levels). */
  _seasonalData() {
    const defaults = this._config.defaults.seasonal || {};
    const own = this._draft.seasonal || {};
    const data = merged(defaults, own);
    data.targets = clone(defaults.targets || {});
    for (const [type, values] of Object.entries(own.targets || {})) data.targets[type] = { ...data.targets[type], ...values };
    return data;
  }

  _setSeasonal(data) {
    const changed = diff(data, this._config.defaults.seasonal || {});
    if (Object.keys(changed).length) this._draft.seasonal = changed;
    else delete this._draft.seasonal;
  }

  /** Seasonal targets (ADEME): too cold / too hot by season and room type, off by default. A threshold set on a
   * room wins (Rooms tab), and the targets replace the defaults' too cold / too hot thresholds only while on. */
  _renderSeasonal(content) {
    const card = this._card(this._t("seasonal"), "mdi:sun-snowflake-variant");
    card.append(this._el("div", "help", this._t("seasonal_help")));
    const data = this._seasonalData();
    const form = this._form(
      [
        { name: "enabled", selector: { boolean: {} } },
        { type: "grid", name: "", schema: ["heating_from", "heating_to"].map((name) => ({ name, selector: { text: {} } })) },
      ],
      { enabled: data.enabled, heating_from: data.heating_from, heating_to: data.heating_to },
      (value) => {
        const next = { ...this._seasonalData(), ...value };
        this._setSeasonal(next);
        table.classList.toggle("off", !next.enabled);
      },
      (f) => this._t(`seasonal_${f.name}`),
      (f) => (f.name === "enabled" ? "" : this._t("seasonal_date_help"))
    );
    card.append(form);
    // The table: a row per room type, the heating season, mid-season and summer targets (°C, empty: unchanged).
    const table = this._el("div", `seasonal-table${data.enabled ? "" : " off"}`);
    const seasons = ["heating", "mid_season", "summer"];
    table.append(this._el("span", "h", this._t("seasonal_room")), ...seasons.map((s) => this._el("span", "h", this._t(`season_${s}`))));
    const types = this._options("room_type", this._config.room_types || ["living_space", "bedroom", "bathroom", "annex"]);
    for (const { value: type, label } of types) {
      table.append(this._el("span", "t", label));
      for (const season of seasons) {
        const input = this._el("input");
        input.type = "number";
        const unit = isFahrenheit(this._hass) ? "°F" : "°C";
        input.step = unit === "°F" ? "any" : "0.5";
        input.inputMode = "decimal";
        const v = data.targets?.[type]?.[season];
        input.value = typeof v === "number" ? String(this._inShownUnit(v)) : "";
        input.placeholder = "—";
        input.setAttribute("aria-label", `${label} · ${this._t(`season_${season}`)} (${unit})`);
        input.addEventListener("change", () => {
          const next = this._seasonalData();
          const typed = input.value === "" ? null : Number(input.value);
          const n = typed !== null && unit === "°F" ? toCelsius(typed) : typed;
          next.targets[type] = { ...next.targets[type], [season]: Number.isFinite(n) ? n : null };
          this._setSeasonal(next);
          this._changed();
        });
        const cell = this._el("label", `cell ${season === "summer" ? "hot" : "cold"}`);
        cell.append(this._el("span", "op", season === "summer" ? ">" : "<"), input, this._el("span", "u", unit));
        table.append(cell);
      }
    }
    card.append(table, this._el("div", "help seasonal-note", this._t("seasonal_note")));
    content.append(card);
  }
}
