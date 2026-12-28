// ── Settings tab ──
// The Settings tab: notifications, device control, adaptive lighting. Methods of SmartComfortPanel, copied onto its
// prototype at registration.
import { LEVEL_KEYS, bool, entity, grid, humidity, lightingLevels, minutes, num, percent, pick, text, time } from "./form.js";

// How the Climate tab draws the house (HOUSES of const.py; a test keeps them the same).
const HOUSE_STYLES = ["juju35", "country", "chalet", "coastal", "modern", "apartment", "cabin"];

// Where the device control labels live: the step's own, then each device section's.
const CONTROL_SECTIONS = [null, "climate", "fans", "purifiers", "dehumidifiers", "heating", "central_heating", "covers"];

export class SmartComfortPanelSettings {

  // Settings: notifications, device control, adaptive lighting.

  _renderSettings(target) {
    // The cards one under the other, each setting on a row (as in House Rules' settings).
    const content = this._el("div", "setb-col");
    content.append(this._sourceCard());
    const notify = Object.keys(this._hass.services.notify || {})
      .filter((n) => !["send_message", "persistent_notification"].includes(n))
      .map((n) => `notify.${n}`);
    const current = this._draft.notify || [];
    const notifications = this._hcard(this._t("notifications"), "mdi:bell-cog-outline");
    notifications.append(
      this._topForm(
        [
        {
          name: "notify",
          selector: {
            select: { multiple: true, custom_value: true, mode: "dropdown", options: [...new Set([...notify, ...current])].sort() },
          },
        },
        { name: "presence", selector: pick("presence", { multiple: true }) },
        { name: "vacation", selector: entity(["input_boolean", "calendar", "schedule", "binary_sensor"]) },
        { name: "guests", selector: entity(["input_boolean", "calendar", "schedule", "binary_sensor"]) },
        { name: "digest_window", selector: minutes() },
        { name: "reminder", selector: minutes() },
        { name: "critical_reminders", selector: text },
        { name: "flood_guard_count", selector: num(undefined, { min: 0, max: 100, step: 1 }) },
        { name: "flood_guard_minutes", selector: minutes(1) },
        { name: "household_min_rooms", selector: num(undefined, { min: 0, max: 50, step: 1 }) },
        { name: "guest_margin", selector: num("°C", { min: 0, max: 5, step: 0.5 }) },
        this._advanced([
          { name: "snooze_duration", selector: minutes(1) },
          { name: "startup_grace", selector: minutes() },
          { name: "stale_after", selector: minutes() },
          { name: "clear_when_resolved", selector: bool },
          { name: "critical_volume", selector: { number: { mode: "slider", min: 0, max: 1, step: 0.05 } } },
          { name: "url", selector: text },
          { name: "tag", selector: text },
        ]),
        ],
        true
      )
    );
    content.append(notifications);

    // The morning briefing (its time, detail and forecast) and the electricity tariff (expensive hours, pre-cooling).
    const briefing = this._hcard(this._t("briefing"), "mdi:weather-partly-cloudy");
    briefing.append(
      this._topForm(
        [
        { name: "briefing_time", selector: time },
        {
          name: "briefing_detail",
          selector: { select: { mode: "dropdown", options: ["summary", "normal", "detailed"].map((value) => ({ value, label: this._t(`brief_${value}`) })) } },
        },
        { name: "forecast", selector: entity("weather") },
        { name: "day_cutoffs", selector: text },
        { name: "precool_margin", selector: num("°C", { min: 0, max: 5, step: 0.5 }) },
        { name: "tariff", selector: entity(["sensor", "select", "input_select", "binary_sensor"]) },
        { name: "tariff_tomorrow", selector: entity(["sensor", "select", "input_select"]) },
        { name: "tariff_expensive", selector: text },
        { name: "tariff_reduce", selector: num("°C", { min: 0, max: 10, step: 0.5 }) },
        { name: "tariff_cool_offset", selector: num("°C", { min: 0, max: 10, step: 0.5 }) },
        ],
        true
      )
    );
    const send = this._el("div", "srow-acts");
    send.append(this._button(this._t("send_briefing"), () => this._service("send_briefing")));
    briefing.append(send);
    content.append(briefing);

    // The Climate tab: the water heater it shows (read only), how its house is drawn.
    const climate = this._hcard(this._t("climate_tab"), "mdi:home-thermometer-outline");
    climate.append(
      this._topForm(
        [
        { name: "water_heater", selector: { entity: { filter: [{ domain: "water_heater" }, { domain: "sensor", device_class: "temperature" }] } } },
        { name: "house", selector: { select: { mode: "dropdown", options: HOUSE_STYLES.map((value) => ({ value, label: this._t(`cl_house_${value}`) })) } } },
        ],
        true
      )
    );
    content.append(climate, this._ilCard());

    const control = this._hcard(this._t("control"), "mdi:air-conditioner");
    control.append(
      this._sectionForm(
        "control",
        () => this._controlSchema(),
        (f) => this._controlLabel(f),
        (f) => this._controlHelper(f)
      )
    );
    content.append(control);

    const lighting = this._hcard(this._t("lighting"), "mdi:lightbulb-auto-outline");
    lighting.append(this._el("p", "shelp", this._t("lighting_help")));
    lighting.append(
      this._sectionForm(
        "lighting",
        (data) => [
          { name: "enabled", selector: bool },
          ...lightingLevels(data.warmth),
          this._advanced([
            { name: "transition", selector: { number: { mode: "box", step: 10, min: 0, max: 3600, unit_of_measurement: "s" } } },
          ]),
        ],
        (f) => (f.type === "expandable" ? f.title : this._label("lighting", f.name)),
        // The levels on a row speak for themselves; their help would make the row ragged.
        (f) => (LEVEL_KEYS.includes(f.name) ? undefined : this._helper("lighting", f.name))
      )
    );
    content.append(lighting);

    // The dashboards' top bar, hidden by smart-comfort-header.js (loaded on every page) for everyone or the non-admins
    const dashboards = this._hcard(this._t("dashboards"), "mdi:view-dashboard-outline");
    dashboards.append(
      this._topForm(
        [
        {
          name: "hide_header",
          selector: {
            select: { mode: "dropdown", options: this._options("hide_header", this._config.hide_header_modes || ["off", "everyone", "non_admins"]) },
          },
        },
        { name: "phone_header", selector: { select: { mode: "dropdown", options: this._options("phone_header", ["normal", "tall"]) } } },
        ],
        true
      )
    );
    content.append(dashboards);
    target.append(content);
  }

  // Device control.

  _controlSchema() {
    // Each field keeps its section, for its label (off_on_open of the heating is not the air conditioners' one).
    const tag = (fields, section) => fields.map((f) => (f.schema ? { ...f, schema: tag(f.schema, section) } : { ...f, section }));
    const sec = (name, icon, schema) => ({ type: "expandable", name, icon, title: this._sectionTitle("control", name), schema: tag(schema, name) });
    // A group inside a section: folded, its fields kept at the section's level.
    const group = (key, icon, schema) => ({ type: "expandable", name: "", flatten: true, icon, title: this._t(key), schema });
    return [
      { name: "enabled", selector: bool },
      { name: "suppress_when_handled", selector: bool },
      { name: "manual_override", selector: minutes() },
      // A shower: the dehumidifiers (and the fans with a shower speed) of the room boosted.
      { name: "shower_rise", selector: humidity },
      { name: "shower_boost", selector: minutes() },
      // A command the device doesn't show is sent again, this many times; then a repair lists it.
      { name: "confirm_tries", selector: num("", { step: 1, min: 0, max: 10 }) },
      // Simulation (its switch): off by itself after this long.
      { name: "simulation_minutes", selector: minutes() },
      sec("climate", "mdi:air-conditioner", [
        grid([
          { name: "cool_above", selector: num("°C") },
          { name: "off_below", selector: num("°C") },
          { name: "setpoint", selector: num("°C", { step: 0.5 }) },
        ]),
        // Their program (#190), for every air conditioner; the schedule and the presence sensor are set per device.
        group("ac_program", "mdi:calendar-clock", [
          { name: "mode", selector: this._acChoice(["cool", "heat", "both"]) },
          grid([
            { name: "eco_setpoint", selector: num("°C", { step: 0.5 }) },
            { name: "heat_comfort", selector: num("°C", { step: 0.5 }) },
            { name: "heat_eco", selector: num("°C", { step: 0.5 }) },
          ]),
          { name: "schedule_off", selector: this._acChoice(["eco", "off"]) },
          { name: "away", selector: { select: { mode: "dropdown", options: ["eco", "off"].map((v) => ({ value: v, label: this._label("control", `ac_${v}`, "climate") })) } } },
          grid([
            { name: "vacant_after", selector: minutes() },
            { name: "max_outdoor", selector: num("°C") },
          ]),
        ]),
        group("ac_solar", "mdi:solar-power-variant", [
          { name: "surplus", selector: pick("surplus") },
          grid([
            { name: "min_surplus", selector: num("W", { step: 100, min: 0, max: 100000 }) },
            { name: "surplus_for", selector: minutes() },
          ]),
          { name: "min_forecast", selector: num("°C") },
        ]),
        grid([
          { name: "closed_for", selector: minutes() },
          { name: "off_on_open", selector: minutes() },
        ]),
        grid([
          { name: "min_outdoor", selector: num("°C") },
          { name: "wait_covers", selector: minutes() },
        ]),
        grid([
          { name: "max_runtime", selector: minutes() },
          { name: "rest_time", selector: minutes() },
        ]),
      ]),
      sec("fans", "mdi:fan", [
        grid([
          { name: "on_above", selector: num("°C") },
          { name: "off_below", selector: num("°C") },
        ]),
        { name: "percentage", selector: percent },
        { name: "open_percentage", selector: percent },
        { name: "night_percentage", selector: percent },
        { name: "wait_covers", selector: minutes() },
        grid([
          { name: "max_runtime", selector: minutes() },
          { name: "rest_time", selector: minutes() },
        ]),
      ]),
      sec("purifiers", "mdi:air-purifier", [
        { name: "open_percentage", selector: percent },
        { name: "keep_on", selector: bool },
        { name: "night_percentage", selector: percent },
      ]),
      sec("dehumidifiers", "mdi:air-humidifier", [
        grid([
          { name: "on_above", selector: humidity },
          { name: "off_below", selector: humidity },
        ]),
        { name: "night_off", selector: bool },
        { name: "prefer_airing", selector: bool },
        grid([
          { name: "airing_wait", selector: minutes() },
          { name: "off_on_open", selector: minutes() },
        ]),
        grid([
          { name: "max_runtime", selector: minutes() },
          { name: "rest_time", selector: minutes() },
        ]),
      ]),
      sec("heating", "mdi:radiator", [
        group("heat_setpoints", "mdi:thermometer", [
          grid(["comfort", "eco", "frost", "away"].map((m) => ({ name: m, selector: num("°C", { step: 0.5, min: 0, max: 35 }) }))),
          { name: "away_after", selector: minutes() },
        ]),
        group("heat_schedule", "mdi:calendar-clock", [
          { name: "schedule", selector: pick("schedule") },
          { name: "schedule_off", selector: this._scheduleOff() },
          { name: "preheat", selector: bool },
          { name: "preheat_max", selector: minutes() },
        ]),
        group("heat_tempo", "mdi:flash", [
          grid([
            { name: "tempo", selector: pick("tempo") },
            { name: "tempo_tomorrow", selector: pick("tempo") },
          ]),
          grid([
            { name: "tempo_red", selector: num("°C", { step: 0.5, min: 0, max: 10 }) },
            { name: "tempo_white", selector: num("°C", { step: 0.5, min: 0, max: 10 }) },
            { name: "tempo_preheat", selector: num("°C", { step: 0.5, min: 0, max: 5 }) },
          ]),
          { name: "offpeak", selector: pick("offpeak") },
          grid([
            { name: "offpeak_start", selector: time },
            { name: "offpeak_end", selector: time },
          ]),
        ]),
        group("heat_safety", "mdi:shield-check-outline", [
          grid([
            { name: "off_on_open", selector: minutes() },
            { name: "max_outdoor", selector: num("°C") },
            { name: "fault_after", selector: minutes(10) },
          ]),
        ]),
      ]),
      // The home's central heating switch (#151): on while a heater heats, off after off_delay without demand.
      sec("central_heating", "mdi:valve", [
        { name: "entity_id", selector: entity(["switch", "input_boolean"]) },
        grid([
          { name: "off_delay", selector: minutes() },
          { name: "hysteresis", selector: num("°C", { step: 0.1, min: 0, max: 5 }) },
        ]),
      ]),
      sec("covers", "mdi:window-shutter", [
        grid([
          { name: "close_above", selector: num("°C") },
          { name: "open_below", selector: num("°C") },
          { name: "room_above", selector: num("°C") },
        ]),
        grid([
          { name: "position", selector: percent },
          { name: "open_position", selector: percent },
        ]),
        grid([
          { name: "delay", selector: minutes() },
          { name: "min_elevation", selector: num("°", { step: 1, min: -10, max: 90 }) },
        ]),
        grid([
          { name: "illuminance", selector: pick("illuminance") },
          { name: "min_illuminance", selector: num("lx", { step: 1000, min: 0, max: 200000 }) },
        ]),
        grid([
          { name: "wind", selector: pick("wind") },
          // In the unit of the wind sensor set for every cover (km/h without one).
          { name: "max_wind", selector: num(this._unitOf(this._draft.control?.covers?.wind) || "km/h", { step: 1, min: 0, max: 300 }) },
        ]),
        grid([
          { name: "not_before", selector: time },
          { name: "not_after", selector: time },
        ]),
        { name: "close_at_night", selector: bool },
        { name: "direction", selector: this._directionChoice() },
        grid([
          { name: "min_position", selector: percent },
          { name: "max_position", selector: percent },
        ]),
        grid([
          { name: "winter", selector: this._winterChoice() },
          { name: "frost_below", selector: num("°C") },
          { name: "preventive", selector: minutes() },
        ]),
        grid([
          { name: "solar", selector: pick("power") },
          { name: "min_solar", selector: num("W", { step: 100, min: 0, max: 100000 }) },
        ]),
        grid([
          { name: "lock", selector: pick("weather_lock", { multiple: true }) },
          { name: "lock_position", selector: percent },
        ]),
      ]),
    ];
  }

  _controlLabel(schema) {
    if (schema.type === "expandable") return schema.title || this._sectionTitle("control", schema.name);
    for (const section of [schema.section, ...CONTROL_SECTIONS].filter((x) => x !== undefined)) {
      const label = this._label("control", schema.name, section);
      if (label !== schema.name) return label;
    }
    return schema.name;
  }

  _controlHelper(schema) {
    for (const section of [schema.section, ...CONTROL_SECTIONS].filter((x) => x !== undefined)) {
      const help = this._helper("control", schema.name, section);
      if (help) return help;
    }
    return undefined;
  }
}
