// ── Room devices ──
// The devices of a room: its air conditioners, fans, air purifiers, dehumidifiers, heaters, covers and lights. Each device shows
// its few essential settings, the rest under Advanced, in a tile of its own; an empty field shows the default it falls
// back to (greyed), an unset switch its default state. Methods of SmartComfortPanel, copied onto its prototype at registration.
import { EQUIPMENT, bool, entity, humidity, lightingLevels, minutes, num, pick, time } from "./form.js";

// A percentage typed in a box, so that an empty one can show its default (a slider can't).
const pct = { number: { mode: "box", step: 1, min: 0, max: 100, unit_of_measurement: "%" } };
const pair = (fields) => ({ type: "grid", name: "", column_min_width: "120px", schema: fields });
const setpoint = num("°C", { step: 0.5, min: 0, max: 35 });
// How a dehumidifier spends the night: a choice standing for night_off and night_mode (never stored as such).
const NIGHT = "night_behaviour";
// A cover's facade (facing), or "custom": an azimuth range typed as two angles (azimuth: [from, to]).
export const FACING_CHOICES = ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest", "custom"];
const AZIMUTH_FROM = "azimuth_from";
const AZIMUTH_TO = "azimuth_to";
const angle = num("°", { step: 1, min: 0, max: 360 });
// Each kind of device: its icon, and its name while it has no entity
const DEVICE_KINDS = {
  climate: ["mdi:air-conditioner", "climate"],
  fans: ["mdi:fan", "fan"],
  purifiers: ["mdi:air-purifier", "purifier"],
  dehumidifiers: ["mdi:air-humidifier", "dehumidifier"],
  heating: ["mdi:radiator", "heater"],
  covers: ["mdi:window-shutter", "cover"],
};

export class SmartComfortPanelRoomDevices {

  _attr(entityId, attribute) {
    const value = this._hass.states[entityId]?.attributes?.[attribute];
    return Array.isArray(value) ? value : [];
  }

  /** The other rooms a shared device serves: picked by name, stored as the room's id (its name until it has one). */
  _servesField() {
    const options = (this._draft.rooms || []).map((r) => ({ value: r.id || r.name, label: r.name }));
    return { name: "serves", selector: { select: { mode: "dropdown", multiple: true, options } } };
  }

  /** The safety limit of a device that runs on: its longest run in a row, then its rest. */
  _runtimeFields() {
    return pair([{ name: "max_runtime", selector: minutes() }, { name: "rest_time", selector: minutes() }]);
  }

  _choice(values, current) {
    const options = [...new Set([...values, ...(current ? [current] : [])])];
    return { select: { mode: "dropdown", custom_value: true, options } };
  }

  /** The devices of a room; `covers`: only its covers (true), all but them (false), or everything (null). `s`: the
   *  room's status, for what each device does now. */
  _roomDevices(body, room, index, covers = null, s = null) {
    if (covers === true) {
      this._deviceList(body, room, "covers", index, s);
      this._addChips(body, [[this._t("cover"), () => this._addItem(room, "covers")]]);
      return;
    }
    for (const key of ["climate", "fans", "purifiers", "dehumidifiers", "heating", ...(covers === false ? [] : ["covers"])]) this._deviceList(body, room, key, index, s);
    this._addChips(body, [
      [this._t("climate"), () => this._addItem(room, "climate")],
      [this._t("fan"), () => this._addItem(room, "fans")],
      [this._t("purifier"), () => this._addItem(room, "purifiers")],
      [this._t("dehumidifier"), () => this._addItem(room, "dehumidifiers")],
      [this._t("heater"), () => this._addItem(room, "heating")],
      ...(covers === false ? [] : [[this._t("cover"), () => this._addItem(room, "covers")]]),
    ]);
  }

  /** The devices of a kind back in the room: none removes the key, one air conditioner alone is stored without a list. */
  _storeItems(room, key, items) {
    if (!items.length) delete room[key];
    else room[key] = key === "climate" && items.length === 1 ? items[0] : items;
  }

  /** The air conditioners, fans, purifiers, dehumidifiers, heaters, covers or lights of a room: one block each. */
  /** A line per device: its name, what it does now and why; a click unfolds its settings (a device without an entity yet
   *  is unfolded). The lights have no line of their own: their settings only. */
  _deviceList(body, room, key, index = 0, s = null) {
    const items = Array.isArray(room[key]) ? room[key] : room[key] ? [room[key]] : [];
    const defaults =
      key === "lights"
        ? { ...this._config.defaults.lighting, ...(this._draft.lighting || {}), ...(room.lighting || {}) }
        : this._effectiveControl(room, key);
    const schemaFor = (item) =>
      ({
        climate: () => this._climateSchema(item.entity_id, { ...defaults, ...item }),
        fans: () => this._fanSchema(item.entity_id),
        lights: () => this._lightSchema(item, defaults),
        dehumidifiers: () => this._dehumidifierSchema(item),
        heating: () => this._heaterSchema(item),
        covers: () => this._coverSchema(item),
      })[key]?.() ?? this._purifierSchema(item);
    items.forEach((raw, i) => {
      const line = this._el("div", "device-item slot");
      const entityId = this._item(raw).entity_id;
      const kind = DEVICE_KINDS[key];
      const name = this._el("span", "dev-name", this._hass.states?.[entityId]?.attributes?.friendly_name || entityId || (kind ? this._t(kind[1]) : ""));
      if (kind) {
        const unfolded = `${index}:device:${key}:${entityId}`;
        const open = !entityId || this._openSections.has(unfolded);
        const reason = s?.devices?.[entityId]?.reason;
        const head = this._el("button", "dev-head");
        head.type = "button";
        head.setAttribute("aria-expanded", String(open));
        const badge = this._el("span", "act-icon");
        badge.append(this._iconOf(kind[0]));
        head.append(badge, name, ...(reason ? [this._el("span", "why", reason)] : []), this._iconOf(open ? "mdi:chevron-up" : "mdi:chevron-down"));
        head.addEventListener("click", () => {
          if (open) this._openSections.delete(unfolded);
          else this._openSections.add(unfolded);
          this._renderTab();
        });
        const wrap = this._el("div", "dev");
        wrap.append(head);
        body.append(wrap);
        if (!open) return;
        wrap.append(line);
      } else body.append(line);
      const form = this._deviceForm(
        key,
        this._item(raw),
        defaults,
        (value) => {
          items[i] = this._store(value);
          // The entity just picked: its name, and its line stays unfolded
          if (value.entity_id) {
            name.textContent = this._hass.states?.[value.entity_id]?.attributes?.friendly_name || value.entity_id;
            this._openSections.add(`${index}:device:${key}:${value.entity_id}`);
          }
          this._storeItems(room, key, items.filter((x) => x && (typeof x === "string" || x.entity_id)));
        },
        schemaFor
      );
      line.append(
        form,
        this._iconButton("mdi:delete-outline", this._t("remove"), () => {
          items.splice(i, 1);
          this._storeItems(room, key, items);
          this._changed();
          this._renderTab();
        })
      );
    });
  }

  /**
   * One device's form. Its empty fields show their defaults (greyed); an unset switch or choice shows its default, and
   * is stored only once changed from it, so that the device keeps following the defaults it doesn't override.
   */
  _deviceForm(key, item, defaults, store, schemaFor) {
    const own = { ...item };
    // A switch, or a choice between a few buttons: shown at its default while unset (they have no placeholder).
    const shownAtDefault = (f) => (f.selector?.boolean || f.selector?.select?.mode === "list") && defaults[f.name] !== undefined && defaults[f.name] !== null;
    const shown = (value) => {
      const data = { ...value };
      for (const f of this._flatFields(schemaFor(value))) {
        if (shownAtDefault(f) && data[f.name] === undefined) data[f.name] = defaults[f.name];
      }
      if (key === "dehumidifiers") data[NIGHT] = this._nightOf(value, defaults);
      if (key === "covers") Object.assign(data, this._facingOf(value));
      return data;
    };
    const kept = (value) => {
      const out = { ...value };
      for (const f of this._flatFields(schemaFor(out))) {
        // A switch or choice left at its default is not stored (it was only shown so).
        if (shownAtDefault(f) && own[f.name] === undefined && out[f.name] === defaults[f.name]) delete out[f.name];
      }
      if (key === "dehumidifiers") this._setNight(out, out[NIGHT], defaults, this._attr(out.entity_id, "available_modes"));
      delete out[NIGHT];
      if (key === "covers") this._setFacing(out);
      return out;
    };
    const form = this._form(
      this._withDefaults(schemaFor(item), defaults),
      shown(item),
      (value) => {
        const next = kept(value);
        for (const name of Object.keys(own)) if (!(name in next)) delete own[name];
        Object.assign(own, next);
        store(next);
        form.schema = this._withDefaults(schemaFor(next), defaults);
        form.data = shown(next);
      },
      (f) =>
        f.type === "expandable"
          ? f.title
          : f.name === NIGHT
            ? this._t("night_behaviour")
            : [AZIMUTH_FROM, AZIMUTH_TO].includes(f.name)
              ? this._t(f.name)
              : this._deviceLabel(key, f.name)
    );
    return form;
  }

  /** The fields of a schema, through its grids and expandables. */
  _flatFields(schema) {
    return schema.flatMap((f) => (f.schema ? this._flatFields(f.schema) : [f]));
  }

  /** The schema with each field's default as its placeholder (shown greyed while the field is empty). */
  _withDefaults(schema, defaults) {
    return schema.map((f) => {
      if (f.schema) return { ...f, schema: this._withDefaults(f.schema, defaults) };
      const value = defaults[f.name];
      if (f.name === "entity_id" || f.selector?.boolean || value === undefined || value === null || value === "") return f;
      return { ...f, default: value };
    });
  }

  _nightOf(item, defaults) {
    const off = item.night_off ?? defaults.night_off;
    if (off) return "off";
    return item.night_mode || defaults.night_mode ? "quiet" : "normal";
  }

  /** The night choice of a dehumidifier into night_off and night_mode (dropped when back to the defaults); a quiet
   *  night just chosen gets the device's quietest mode, to change at will. */
  _setNight(item, choice, defaults, modes = []) {
    if (!choice) return;
    if (choice === "off") {
      if (defaults.night_off) delete item.night_off;
      else item.night_off = true;
      return;
    }
    if (defaults.night_off) item.night_off = false;
    else delete item.night_off;
    if (choice === "normal") delete item.night_mode;
    else if (choice === "quiet" && !item.night_mode && !defaults.night_mode) {
      item.night_mode = modes.find((m) => /sleep|silent|quiet|night|nuit|nacht|calme/i.test(m)) || modes[0];
    }
  }

  /** The facade choice of a cover, and its custom angles, from facing and azimuth (shown, never stored as such). */
  _facingOf(item) {
    if (!Array.isArray(item.azimuth) || item.azimuth.length !== 2) return {};
    return { facing: "custom", [AZIMUTH_FROM]: item.azimuth[0], [AZIMUTH_TO]: item.azimuth[1] };
  }

  /** The facade choice back into facing, or into azimuth for custom angles (south's, 112.5–247.5°, to start with;
   *  an angle emptied keeps its value). */
  _setFacing(item) {
    const from = item[AZIMUTH_FROM];
    const to = item[AZIMUTH_TO];
    delete item[AZIMUTH_FROM];
    delete item[AZIMUTH_TO];
    if (item.facing !== "custom") {
      delete item.azimuth;
      if (!item.facing) delete item.facing;
      return;
    }
    const [oldFrom, oldTo] = Array.isArray(item.azimuth) ? item.azimuth : [112.5, 247.5];
    item.azimuth = [typeof from === "number" ? from : oldFrom, typeof to === "number" ? to : oldTo];
    delete item.facing;
  }

  _coverSchema(item) {
    const entityId = item?.entity_id;
    const custom = Array.isArray(item?.azimuth);
    const awning = this._hass.states[entityId]?.attributes?.device_class === "awning";
    const facing = {
      select: { mode: "dropdown", options: FACING_CHOICES.map((value) => ({ value, label: this._t(`facing_${value}`) })) },
    };
    return this._deviceSchema(
      pick("cover"),
      entityId,
      [
        { name: "facing", selector: facing },
        ...(custom ? [pair([{ name: AZIMUTH_FROM, selector: angle }, { name: AZIMUTH_TO, selector: angle }])] : []),
        pair([{ name: "close_above", selector: num("°C") }, { name: "open_below", selector: num("°C") }]),
        pair([{ name: "position", selector: pct }, ...(awning ? [] : [{ name: "open_position", selector: pct }])]),
      ],
      [
        pair([{ name: "room_above", selector: num("°C") }, { name: "delay", selector: minutes() }]),
        { name: "min_elevation", selector: num("°", { step: 1, min: -10, max: 90 }) },
        ...(awning ? [] : [{ name: "openings", selector: pick("openings", { multiple: true }) }]),
        pair([{ name: "illuminance", selector: pick("illuminance") }, { name: "min_illuminance", selector: num("lx", { step: 1000, min: 0, max: 200000 }) }]),
        pair([{ name: "wind", selector: pick("wind") }, { name: "max_wind", selector: num(this._unitOf(item?.wind) || "km/h", { step: 1, min: 0, max: 300 }) }]),
        { name: "presence", selector: pick("occupancy") },
        pair([{ name: "not_before", selector: time }, { name: "not_after", selector: time }]),
        ...(awning ? [] : [{ name: "close_at_night", selector: bool }, { name: "direction", selector: this._directionChoice() }]),
        ...(awning ? [] : [pair([{ name: "min_position", selector: pct }, { name: "max_position", selector: pct }])]),
        ...(awning ? [] : [pair([{ name: "winter", selector: this._winterChoice() }, { name: "frost_below", selector: num("°C") }])]),
        { name: "preventive", selector: minutes() },
        pair([{ name: "solar", selector: pick("power") }, { name: "min_solar", selector: num("W", { step: 100, min: 0, max: 100000 }) }]),
        pair([{ name: "lock", selector: pick("weather_lock", { multiple: true }) }, { name: "lock_position", selector: pct }]),
      ],
      false
    );
  }

  /** Winter mode of the covers: off, auto (the heating season or a cold day) or on. */
  _winterChoice() {
    return { select: { mode: "dropdown", options: ["off", "auto", "on"].map((value) => ({ value, label: this._t(`winter_${value}`) })) } };
  }

  /** Which way Smart Comfort may move a cover. */
  _directionChoice() {
    return { select: { mode: "dropdown", options: ["both", "close", "open"].map((value) => ({ value, label: this._t(`direction_${value}`) })) } };
  }

  _unitOf(entityId) {
    return entityId ? this._hass.states[entityId]?.attributes?.unit_of_measurement : undefined;
  }

  /** Eco or frost protection outside the schedule's slots, as two buttons. */
  _scheduleOff() {
    return { select: { mode: "list", options: ["eco", "frost"].map((value) => ({ value, label: this._label("control", value, "heating") })) } };
  }

  _effectiveControl(room, section) {
    const defaults = this._config.defaults.control[section] || {};
    const global = this._draft.control?.[section] || {};
    const own = room.control?.[section] || {};
    return { ...defaults, ...global, ...own };
  }

  _deviceLabel(section, name) {
    if (name === "entity_id") {
      return this._t({ fans: "fan", lights: "light", dehumidifiers: "dehumidifier", heating: "heater", climate: "climate", covers: "cover" }[section] || "purifier");
    }
    if (section === "lights") return this._label("lighting", name);
    const map = { mode_select: "purifier_mode_select", open_mode: "purifier_open_mode", closed_mode: "purifier_closed_mode" };
    if (map[name]) return this._label("room", map[name], "overrides");
    return this._label("control", name, section);
  }

  /** The essentials on show, then the rest under Advanced (with the indicator and reset time, `equipment`); only the
   *  entity picker (a domain, or a selector) until one is chosen. */
  _deviceSchema(picker, entityId, essentials, advanced, equipment = true) {
    const more = [...advanced, ...(equipment ? EQUIPMENT : [])];
    return [{ name: "entity_id", selector: typeof picker === "string" ? entity(picker) : picker }, ...(entityId ? [...essentials, this._advanced(more)] : [])];
  }

  /** Cool, heat or both, and eco or off outside the schedule (or while nobody is home), as buttons (#190). */
  _acChoice(values) {
    return { select: { mode: "list", options: values.map((value) => ({ value, label: this._label("control", `ac_${value}`, "climate") })) } };
  }

  /** The air conditioner's thresholds and setpoints, then its program (#190): `value` with its defaults, for the
   *  fields shown only when they apply (heat setpoints for heat or both, outside the schedule with a schedule). */
  _climateProgram(value = {}) {
    const heats = ["heat", "both"].includes(value.mode);
    const sp = num("°C", { step: 0.5 });
    // The program in its own block, folded: an air conditioner without one looks as it always did.
    const program = {
      type: "expandable",
      name: "",
      flatten: true,
      title: this._t("ac_program"),
      icon: "mdi:calendar-clock",
      schema: [
        { name: "mode", selector: this._acChoice(["cool", "heat", "both"]) },
        { name: "schedule", selector: pick("schedule") },
        ...(value.schedule ? [{ name: "schedule_off", selector: this._acChoice(["eco", "off"]) }] : []),
        { name: "eco_setpoint", selector: sp },
        ...(heats ? [pair([{ name: "heat_comfort", selector: sp }, { name: "heat_eco", selector: sp }])] : []),
        { name: "away", selector: { select: { mode: "dropdown", options: ["eco", "off"].map((v) => ({ value: v, label: this._label("control", `ac_${v}`, "climate") })) } } },
        pair([{ name: "presence", selector: pick("occupancy") }, { name: "vacant_after", selector: minutes() }]),
        ...(heats ? [{ name: "max_outdoor", selector: num("°C") }] : []),
      ],
    };
    const solar = {
      type: "expandable",
      name: "",
      flatten: true,
      title: this._t("ac_solar"),
      icon: "mdi:solar-power-variant",
      schema: [
        { name: "surplus", selector: pick("surplus") },
        pair([{ name: "min_surplus", selector: num("W", { step: 100, min: 0, max: 100000 }) }, { name: "surplus_for", selector: minutes() }]),
        { name: "min_forecast", selector: num("°C") },
      ],
    };
    return [pair([{ name: "cool_above", selector: num("°C") }, { name: "off_below", selector: num("°C") }]), { name: "setpoint", selector: sp }, program, solar];
  }

  _climateSchema(entityId, value = {}) {
    const fanModes = this._attr(entityId, "fan_modes");
    return this._deviceSchema(
      "climate",
      entityId,
      this._climateProgram(value),
      [
        { name: "fan_mode", selector: this._choice(fanModes) },
        { name: "night_fan_mode", selector: this._choice(fanModes) },
        pair([{ name: "closed_for", selector: minutes() }, { name: "off_on_open", selector: minutes() }]),
        { name: "min_outdoor", selector: num("°C") },
        this._runtimeFields(),
        this._servesField(),
      ]
    );
  }

  _lightSchema(item, defaults) {
    return [
      { name: "entity_id", selector: entity("light") },
      ...(item.entity_id
        ? [
            {
              type: "expandable",
              name: "",
              flatten: true,
              title: item.night_only ? `${this._t("device_settings")} · ${this._label("lighting", "night_only")}` : this._t("device_settings"),
              schema: [{ name: "night_only", selector: bool }, ...lightingLevels(item.warmth ?? defaults.warmth)],
            },
          ]
        : []),
    ];
  }

  _fanSchema(entityId) {
    const presets = this._attr(entityId, "preset_modes");
    return this._deviceSchema(
      "fan",
      entityId,
      [pair([{ name: "on_above", selector: num("°C") }, { name: "off_below", selector: num("°C") }]), pair([{ name: "percentage", selector: pct }, { name: "open_percentage", selector: pct }])],
      [
        pair([{ name: "preset", selector: this._choice(presets) }, { name: "open_preset", selector: this._choice(presets) }]),
        { name: "off_preset", selector: this._choice(presets) },
        pair([{ name: "night_percentage", selector: pct }, { name: "night_preset", selector: this._choice(presets) }]),
        pair([{ name: "shower_percentage", selector: pct }, { name: "shower_preset", selector: this._choice(presets) }]),
        this._runtimeFields(),
        this._servesField(),
      ]
    );
  }

  _purifierSchema(item) {
    const entityId = item?.entity_id;
    const presets = this._attr(entityId, "preset_modes");
    const modes = item?.mode_select ? this._attr(item.mode_select, "options") : [];
    return this._deviceSchema(
      "fan",
      entityId,
      [pair([{ name: "open_preset", selector: this._choice(presets) }, { name: "closed_preset", selector: this._choice(presets) }]), { name: "keep_on", selector: bool }],
      [
        { name: "open_percentage", selector: pct },
        { name: "mode_select", selector: entity("select") },
        ...(item?.mode_select
          ? [
              pair([{ name: "open_mode", selector: this._choice(modes) }, { name: "closed_mode", selector: this._choice(modes) }]),
              { name: "night_mode", selector: this._choice(modes) },
            ]
          : []),
        pair([{ name: "night_percentage", selector: pct }, { name: "night_preset", selector: this._choice(presets) }]),
        this._servesField(),
      ]
    );
  }

  _dehumidifierSchema(item) {
    const entityId = item?.entity_id;
    const modes = this._attr(entityId, "available_modes");
    const humidifier = entityId?.startsWith("humidifier.");
    // A quiet night needs a mode to switch to: humidifier entities that have some.
    const nightChoices = ["normal", ...(humidifier && modes.length ? ["quiet"] : []), "off"];
    const quiet = humidifier && item.night_mode !== undefined && item.night_off !== true;
    return this._deviceSchema(
      pick("dehumidifier"),
      entityId,
      [
        pair([
          { name: "on_above", selector: humidity },
          { name: "off_below", selector: humidity },
        ]),
        {
          name: NIGHT,
          selector: { select: { mode: "list", options: nightChoices.map((value) => ({ value, label: this._t(`night_${value}`) })) } },
        },
        ...(quiet ? [{ name: "night_mode", selector: this._choice(modes) }] : []),
        { name: "tank", selector: pick("tank") },
      ],
      [
        ...(humidifier
          ? [
              pair([{ name: "mode", selector: this._choice(modes) }, { name: "boost_mode", selector: this._choice(modes) }]),
              { name: "target_humidity", selector: pct },
            ]
          : []),
        { name: "prefer_airing", selector: bool },
        pair([{ name: "airing_wait", selector: minutes() }, { name: "off_on_open", selector: minutes() }]),
        this._runtimeFields(),
        this._servesField(),
      ]
    );
  }

  _heaterSchema(item) {
    const entityId = item?.entity_id;
    const modes = ["comfort", "eco", "frost", "away"];
    const setpoints = { type: "grid", name: "", column_min_width: "90px", schema: modes.map((m) => ({ name: m, selector: setpoint })) };
    const schedule = [
      { name: "schedule", selector: pick("schedule") },
      { name: "schedule_off", selector: this._scheduleOff() },
    ];
    const backup = [{ name: "backup", selector: bool }, ...(item.backup ? [{ name: "backup_margin", selector: num("°C", { step: 0.5, min: 0, max: 10 }) }] : [])];
    // A window open, a slow room: their own delays.
    const delays = pair([{ name: "off_on_open", selector: minutes() }, { name: "fault_after", selector: minutes(10) }]);
    if (entityId?.startsWith("switch.")) {
      // A plain heater on a smart plug: on/off around the setpoint, no presets nor stove.
      return this._deviceSchema(
        pick("heater"),
        entityId,
        [setpoints, ...schedule, pair([{ name: "hysteresis", selector: num("°C", { step: 0.1, min: 0, max: 5 }) }, { name: "power", selector: pick("power") }])],
        [...backup, delays]
      );
    }
    const presets = this._attr(entityId, "preset_modes");
    return this._deviceSchema(
      pick("heater"),
      entityId,
      [setpoints, ...schedule, { name: "stove", selector: bool }, ...(item.stove ? [{ name: "pellets", selector: entity("sensor") }] : [])],
      [
        ...(presets.length
          ? [{ type: "grid", name: "", column_min_width: "120px", schema: modes.map((m) => ({ name: `${m}_preset`, selector: this._choice(presets) })) }]
          : []),
        ...backup,
        delays,
      ]
    );
  }
}
