// ── Alerts tab ──
// The Alerts tab: each kind of alert (on or off, its threshold, its severity), by group of rooms. Methods of
// SmartComfortPanel, copied onto its prototype at registration.
import { KIND_ICONS, UNITS } from "./constants.js";
import { clone, diff, merged } from "./configuration.js";
import { bool, minutes, num } from "./form.js";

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
    if ("threshold" in defaults) fields.push({ name: "threshold", selector: num(unit) });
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

  /** One line about an alert's settings: on or off, its threshold, its severity. */
  _alertSummary(kind, settings) {
    if (settings.enabled === false) return this._t("disabled");
    const parts = [this._t("enabled")];
    const unit = UNITS[kind] || "°C";
    if (typeof settings.threshold === "number") {
      parts.push(`${this._format(settings.threshold)}${unit === "/6" ? "/6" : ` ${unit}`}`);
    }
    if (settings.severity) parts.push(this._options("severity", [settings.severity])[0].label.split(" (")[0]);
    return parts.join(" · ");
  }

  _renderAlerts(content) {
    const card = this._card(this._t("alerts"), "mdi:bell-alert-outline");
    card.append(this._el("div", "help", this._t("alerts_help")));
    this._alertGroup(card, this._config.defaults.alerts, "alerts", "alert");
    content.append(card);
    this._renderSeasonal(content);
    // The annex defaults (cellar, garage…), tuned once for every annex room; same fields as the living-space ones.
    const annex = this._card(this._t("annex_alerts"), "mdi:home-roof");
    annex.append(this._el("div", "help", this._t("annex_alerts_help")));
    this._alertGroup(annex, this._config.defaults.annex_alerts || {}, "annex_alerts", "annex");
    content.append(annex);
  }

  /** The per-kind alert sections of a defaults group (living spaces or annexes), reading and writing `draftKey`. */
  _alertGroup(card, defaults, draftKey, prefix) {
    for (const kind of this._config.kinds) {
      const own = this._draft[draftKey]?.[kind] || {};
      const settings = merged(defaults[kind], own);
      this._section(card, `${prefix}:${kind}`, KIND_ICONS[kind], this._kindName(kind), this._alertSummary(kind, settings), (body) =>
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
        input.step = "0.5";
        input.inputMode = "decimal";
        const v = data.targets?.[type]?.[season];
        input.value = typeof v === "number" ? String(v) : "";
        input.placeholder = "—";
        input.setAttribute("aria-label", `${label} · ${this._t(`season_${season}`)} (°C)`);
        input.addEventListener("change", () => {
          const next = this._seasonalData();
          const n = input.value === "" ? null : Number(input.value);
          next.targets[type] = { ...next.targets[type], [season]: Number.isFinite(n) ? n : null };
          this._setSeasonal(next);
          this._changed();
        });
        const cell = this._el("label", `cell ${season === "summer" ? "hot" : "cold"}`);
        cell.append(this._el("span", "op", season === "summer" ? ">" : "<"), input, this._el("span", "u", "°C"));
        table.append(cell);
      }
    }
    card.append(table, this._el("div", "help seasonal-note", this._t("seasonal_note")));
    content.append(card);
  }
}
