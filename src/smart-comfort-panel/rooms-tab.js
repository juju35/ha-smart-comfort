// ── Rooms tab ──
// The Rooms tab: a card per room, with its sensors, its alert overrides, its lighting and its presence. Methods of
// SmartComfortPanel, copied onto its prototype at registration.
import { FACING_CHOICES } from "./room-devices.js";
import { KIND_ICONS } from "./constants.js";
import { scbRoomTone } from "./illustrated-header.js";
import { SENSOR_KEYS, asList, isEmpty, prune, shifted } from "./configuration.js";
import { WEEKDAYS, bool, grid, pick, text, time } from "./form.js";

// The alerts each reading of a room's sheet is about
const READING_ALERTS = {
  rm_temperature: ["too_hot", "too_cold"],
  rm_humidity: ["humidity_high", "air_to_dry", "condensation_risk"],
  rm_co2: ["co2_high"],
  rm_pm25: ["polluted_air"],
};

export class SmartComfortPanelRooms {

  /** The type chosen in a room's form: stored when the user changes it, living space included, since discovery
   *  suggests a type only to the rooms without one (a room set back to living space stays so); unchanged, left as is. */
  _setRoomType(room, type) {
    const chosen = type || "living_space";
    if (chosen !== (room.type || "living_space")) room.type = chosen;
  }

  /** Device list item <-> form data: an entity id alone, or a dict with its own settings. */
  _item(raw) {
    return typeof raw === "string" ? { entity_id: raw } : { ...raw };
  }

  _store(item) {
    const p = prune(item);
    const keys = Object.keys(p);
    return keys.length === 1 && keys[0] === "entity_id" ? p.entity_id : p;
  }

  /** The header: how many rooms to watch, and Discover. */
  _roomsHeader() {
    const text = this._el("div", "th-help");
    text.append(this._el("span", "", this._t("discover_short")));
    const more = this._el("button", "link", this._t(this._discoverHelp ? "less" : "how"));
    more.addEventListener("click", () => {
      this._discoverHelp = !this._discoverHelp;
      this._renderTab();
    });
    text.append(" ", more);
    if (this._discoverHelp) text.append(this._el("div", "discover-more", this._t("discover_help")));
    const button = this._button(this._discovering ? this._t("discover_running") : this._t("discover"), () =>
      this._discover()
    );
    button.disabled = Boolean(this._discovering);
    return this._tabHeader("rooms", { ...this._roomsState(), help: text, actions: [button] });
  }

  _renderRooms(content) {
    content.append(this._roomsHeader());
    const rooms = (this._draft.rooms = this._draft.rooms || []);
    const add = this._button(this._t("add_room"), () => {
      let name = this._t("new_room");
      let n = 2;
      while (rooms.some((r) => r.name === name)) name = `${this._t("new_room")} ${n++}`;
      rooms.push({ name });
      this._roomSel = rooms.length - 1;
      this._roomTab = "identity";
      this._changed();
      this._renderTab();
    });
    add.classList.add("add");
    if (!rooms.length) {
      content.append(this._el("div", "empty card", this._t("no_rooms")), add);
      return;
    }
    // A room opened from elsewhere (the Overview's link, Discover): the last one asked for.
    if (this._expanded?.size) {
      this._roomSel = [...this._expanded].pop();
      this._expanded.clear();
    }
    const index = Math.min(Math.max(0, this._roomSel ?? 0), rooms.length - 1);
    this._roomSel = index;
    // The rooms by type on the left (their reading and score), the room's sheet on the right.
    const grid = this._el("div", "roomb");
    const list = this._el("div", "card room-list");
    const statusOf = (room) => (this._status?.rooms || []).find((r) => r.name === room.name);
    for (const type of ["living_space", "bedroom", "bathroom", "annex"]) {
      const mine = rooms.map((room, i) => [room, i]).filter(([room]) => (room.type || "living_space") === type);
      if (!mine.length) continue;
      list.append(this._el("div", "room-group", this._t(`grp_${type}`)));
      for (const [room, i] of mine) {
        const s = statusOf(room);
        const b = this._el("button", `room-pick${i === index ? " on" : ""}`);
        b.type = "button";
        b.setAttribute("aria-pressed", String(i === index));
        const txt = this._el("span", "rtxt");
        txt.append(this._el("span", "rname", room.name || "—"));
        if (s?.alerts?.length) txt.append(this._el("span", "rdet", s.alerts.map((k) => this._kindName(k)).join(", ")));
        const reading = typeof s?.temperature === "number" ? this._degrees(s.temperature) : typeof s?.humidity === "number" ? `${this._format(s.humidity, 0)} %` : "";
        b.append(this._iconOf(this._roomIcon(room)), txt, this._el("span", "rval", reading));
        b.addEventListener("click", () => {
          this._roomSel = i;
          this._renderTab();
        });
        list.append(b);
      }
    }
    list.append(add);
    grid.append(list, this._roomSheet(rooms[index], index, rooms, statusOf(rooms[index])));
    content.append(grid);
  }

  /** How many rooms have an alert and how many have none, as the state of the header (the annexes apart). */
  _roomsState() {
    const rooms = (this._status?.rooms || []).filter((r) => !r.is_annex);
    if (!rooms.length) return {};
    const tones = rooms.map(scbRoomTone);
    const ok = tones.filter((t) => t === "good").length;
    const fine = this._t("n_rooms_ok", { n: ok });
    if (ok === rooms.length) return { tone: "good", pill: fine };
    return { tone: tones.includes("bad") ? "bad" : "warn", pill: `${rooms.length - ok} ${this._t("ov_watch")}${ok ? ` · ${fine}` : ""}` };
  }

  /** Two rooms trade places in the list, with what is open or shown of each. */
  _swapRooms(rooms, a, b) {
    [rooms[a], rooms[b]] = [rooms[b], rooms[a]];
    // The room open in the Rooms tab stays the same
    if (this._roomSel === a) this._roomSel = b;
    else if (this._roomSel === b) this._roomSel = a;
    const swap = (k) => {
      const [i, ...rest] = k.split(":");
      if (!/^\d+$/.test(i)) return k;
      const n = Number(i);
      return n === a ? `${b}:${rest.join(":")}` : n === b ? `${a}:${rest.join(":")}` : k;
    };
    this._openSections = new Set([...this._openSections].map(swap));
    this._shown = new Set([...this._shown].map(swap));
  }

  /** A room's sheet: its name, alerts and actions, its readings (and the airing advice), then one sub-tab at a time. */
  _roomSheet(room, index, rooms, s) {
    const card = this._el("div", "card room room-sheet");
    const header = this._el("div", "card-header room-header");
    const title = this._el("span", "room-title");
    title.append(this._iconOf(this._roomIcon(room)), this._el("span", "", room.name || "—"));
    header.append(title);
    const alerts = (this._status?.alerts || []).filter((a) => s && a.room === s.room_id);
    const tones = { critical: "bad", warning: "warn" };
    for (const a of alerts) header.append(this._el("span", `kpi ${tones[a.severity] || "info"} al-pill`, this._kindName(a.kind)));
    const found = this._discovered;
    if (found?.added.has(room.name)) header.append(this._el("span", "badge new", this._t("discovered_new")));
    else if (found?.updated.has(room.name)) header.append(this._el("span", "badge new", this._t("discovered_updated")));
    header.append(this._el("span", "grow"));
    const tools = this._el("div", "row-actions");
    const move = (to) => {
      this._swapRooms(rooms, index, to);
      this._roomSel = to;
      this._changed();
      this._renderTab();
    };
    if (index > 0) tools.append(this._iconButton("mdi:arrow-up", this._t("move_up"), () => move(index - 1)));
    if (index < rooms.length - 1) tools.append(this._iconButton("mdi:arrow-down", this._t("move_down"), () => move(index + 1)));
    tools.append(
      this._iconButton("mdi:delete-outline", this._t("remove"), () => {
        rooms.splice(index, 1);
        this._openSections = new Set(
          [...this._openSections].flatMap((k) => {
            const [i, ...rest] = k.split(":");
            if (!/^\d+$/.test(i)) return [k];
            const n = Number(i);
            return n === index ? [] : [`${n > index ? n - 1 : n}:${rest.join(":")}`];
          })
        );
        this._roomSel = Math.max(0, index - 1);
        this._changed();
        this._renderTab();
      })
    );
    // Pause or boost the room's devices for an hour (smart_comfort.pause_control / boost), or take them back.
    if (s && Object.keys(s.devices || {}).length && room.name) {
      const held = (this._status?.holds || []).some((h) => h.room_name === room.name);
      // By the room's id from the status (the saved room): a name being edited is not known to the actions yet.
      const call = (service) =>
        this._service(service, service === "resume_control" ? { rooms: [s.room_id] } : { rooms: [s.room_id], duration: 60 }).catch((err) => {
          this._message = { type: "error", text: err?.message || String(err) };
          this._renderToolbar();
        });
      const acts = this._el("div", "filters room-acts");
      acts.append(
        held
          ? this._button(this._t("rm_resume"), () => call("resume_control"))
          : this._button(this._t("rm_pause"), () => call("pause_control")),
        this._button(this._t("rm_boost"), () => call("boost"), "primary")
      );
      header.append(acts);
    }
    header.append(tools);
    card.append(header);
    const kpis = this._kpis([
      ["rm_temperature", s?.temperature, " °C", 1],
      ["rm_humidity", s?.humidity, " %", 0],
      ["rm_co2", s?.co2, " ppm", 0],
      ["rm_pm25", s?.pm25, " µg/m³", 0],
    ]);
    // A reading an alert is about, in the tone of the alert
    for (const k of kpis.children) {
      const alert = alerts.find((a) => READING_ALERTS[k.dataset.key]?.includes(a.kind));
      if (alert) k.classList.add(tones[alert.severity] || "info");
    }
    if (s?.airing?.advice) {
      const k = this._el("div", `act-kpi airing ${s.airing.advice}`);
      k.append(this._el("b", "", this._t(`rm_advice_${s.airing.advice}`)), this._el("small", "", this._t("rm_airing")));
      kpis.append(k);
    }
    if (kpis.children.length) card.append(kpis);
    // The sub-tabs: sensors, openings, devices, shutters, lighting and naps, alerts, with their count when they have some;
    // the room itself (name, type, area…) last.
    const list = (v) => (Array.isArray(v) ? v : v ? [v] : []);
    const devices = ["climate", "fans", "purifiers", "dehumidifiers", "heating"].reduce((n, k) => n + list(room[k]).length, 0);
    const tabs = [
      ["sensors", SENSOR_KEYS.filter((k) => !isEmpty(room[k])).length],
      ["openings", list(room.openings).length],
      ["devices", devices],
      ["covers", list(room.covers).length],
      ["lighting", list(room.lights).length + list(room.naps).length],
      ["alerts", Object.keys(room.alerts || {}).length],
      ["identity", 0],
    ];
    const current = tabs.some(([k]) => k === this._roomTab) ? this._roomTab : "sensors";
    const bar = this._el("div", "room-subtabs");
    bar.setAttribute("role", "tablist");
    for (const [key, n] of tabs) {
      const b = this._el("button", `room-subtab${key === current ? " on" : ""}`, n ? `${this._t(`section_${key}`)} · ${n}` : this._t(`section_${key}`));
      b.type = "button";
      b.setAttribute("role", "tab");
      b.setAttribute("aria-selected", String(key === current));
      b.addEventListener("click", () => {
        this._roomTab = key;
        this._renderTab();
      });
      bar.append(b);
    }
    card.append(bar);
    const body = this._el("div", "room-tab section-body");
    if (current === "sensors") this._roomSensors(body, room, index);
    else if (current === "openings")
      body.append(
        this._form(
          [{ name: "openings", selector: pick("openings", { multiple: true }) }],
          { openings: room.openings || [] },
          (value) => {
            if (isEmpty(value.openings)) delete room.openings;
            else room.openings = value.openings;
          },
          (f) => this._label("room", f.name),
          () => this._t("openings_help")
        )
      );
    else if (current === "devices") this._roomDevices(body, room, index, false, s);
    else if (current === "covers") this._roomDevices(body, room, index, true, s);
    else if (current === "identity") this._roomIdentity(body, room, title);
    else if (current === "lighting") this._roomLighting(body, room, index);
    else this._roomAlerts(body, room, index);
    card.append(body);
    return card;
  }

  /** The room itself: its name (written in `title` as it is typed), type, area, persons and main facade. */
  _roomIdentity(body, room, title) {
    const typeOptions = this._options("room_type", this._config.room_types || ["living_space", "bedroom", "bathroom", "annex"]);
    body.append(
      this._form(
        [
          {
            type: "grid",
            name: "",
            schema: [
              { name: "name", required: true, selector: text },
              { name: "type", selector: { select: { mode: "dropdown", options: typeOptions } } },
              { name: "area", selector: { area: {} } },
            ],
          },
          { name: "persons", selector: pick("persons", { multiple: true }) },
          { name: "facing", selector: { select: { mode: "dropdown", options: FACING_CHOICES.filter((v) => v !== "custom").map((value) => ({ value, label: this._t(`facing_${value}`) })) } } },
        ],
        { name: room.name, type: room.type || "living_space", area: room.area || "", persons: asList(room.persons), facing: room.facing || "" },
        (value) => {
          room.name = value.name;
          if (value.area) room.area = value.area;
          else delete room.area;
          if (isEmpty(value.persons)) delete room.persons;
          else room.persons = value.persons;
          if (value.facing) room.facing = value.facing;
          else delete room.facing;
          title.lastChild.textContent = room.name || "—";
          this._setRoomType(room, value.type);
        },
        (f) => this._label("room", f.name),
        (f) => this._helper("room", f.name)
      )
    );
  }

  _count(value) {
    const n = Array.isArray(value) ? value.length : value ? 1 : 0;
    return n ? String(n) : this._t("none");
  }

  _sensorsSummary(room) {
    const names = SENSOR_KEYS.filter((k) => !isEmpty(room[k])).map((k) => this._label("room", k));
    return names.length ? names.join(", ") : this._t("none");
  }

  _devicesSummary(room) {
    const list = (v) => (Array.isArray(v) ? v : v ? [v] : []);
    const parts = [
      [list(room.climate).length, "climate"],
      [list(room.fans).length, "fans"],
      [list(room.purifiers).length, "purifiers"],
      [list(room.dehumidifiers).length, "dehumidifiers"],
      [list(room.heating).length, "heating"],
      [list(room.covers).length, "covers"],
    ]
      .filter(([n]) => n)
      .map(([n, key]) => (n > 1 ? `${this._t(key)} (${n})` : this._t({ climate: "climate", heating: "heater" }[key] || key.slice(0, -1))));
    return parts.length ? parts.join(", ") : this._t("none");
  }

  _lightingSummary(room) {
    const lights = Array.isArray(room.lights) ? room.lights : [];
    const naps = Array.isArray(room.naps) ? room.naps : [];
    const parts = [];
    if (lights.length) parts.push(`${this._t("lights")} (${lights.length})`);
    if (room.lighting?.quiet_morning) parts.push(this._label("lighting", "quiet_morning"));
    if (naps.length) parts.push(`${this._t("naps")} (${naps.length})`);
    return parts.length ? parts.join(", ") : this._t("none");
  }

  _roomAlertsSummary(room) {
    const kinds = Object.keys(room.alerts || {});
    return kinds.length ? kinds.map((k) => this._kindName(k)).join(", ") : this._t("alerts_default");
  }

  /** Sensors of a room: only those it has, and buttons to add the others. */
  _roomSensors(body, room, index) {
    const all = [
      // Several temperature or humidity sensors: averaged.
      ["temperature", "temperature", true],
      ["co2", "co2"],
      ["tvoc", "tvoc"],
      ["hcho", "hcho"],
      ["humidity", "humidity", true],
      ["noise", "noise"],
      // Indoor air: lists (the worst counts), the purifiers' sensors too.
      ["pm25", "pm25", true],
      ["pm10", "pm10", true],
      ["air_quality", "air_quality", true],
      // Coldest wall or window (condensation risk), estimated from the outdoor temperature when unset.
      ["surface_temperature", "temperature"],
    ];
    const shown = all.filter(([key]) => !isEmpty(room[key]) || this._shown.has(`${index}:${key}`));
    if (shown.length) {
      body.append(
        this._form(
          shown.map(([key, kind, multiple]) => ({ name: key, selector: pick(kind, multiple ? { multiple } : {}) })),
          Object.fromEntries(shown.map(([key, , multiple]) => [key, multiple ? asList(room[key]) : room[key]])),
          (value) => {
            for (const [key] of shown) {
              if (isEmpty(value[key])) delete room[key];
              // One temperature or humidity sensor alone is stored without a list.
              else room[key] = ["temperature", "humidity"].includes(key) && value[key].length === 1 ? value[key][0] : value[key];
            }
          },
          (f) => this._label("room", f.name)
        )
      );
    }
    this._addChips(
      body,
      all
        .filter(([key]) => !shown.some(([k]) => k === key))
        .map(([key]) => [
          this._label("room", key),
          () => {
            this._shown.add(`${index}:${key}`);
            this._renderTab();
          },
        ])
    );
  }

  _addItem(room, key) {
    const items = Array.isArray(room[key]) ? room[key] : room[key] ? [room[key]] : [];
    room[key] = [...items, { entity_id: "" }];
    this._renderTab();
  }

  /** Overrides of the alerts for a room: only those set, and a menu to customize another one. */
  _roomAlerts(body, room, index) {
    const globals =
      (room.type === "annex" ? this._config.defaults.annex_alerts : null) || this._config.defaults.alerts;
    const roomAlerts = room.alerts || {};
    const kinds = this._config.kinds.filter((k) => roomAlerts[k] || this._shown.has(`${index}:alert:${k}`));
    body.append(this._el("div", "help", this._t("room_alerts_help")));
    if (kinds.length) {
      const data = {};
      for (const kind of kinds) {
        const own = { ...(roomAlerts[kind] || {}) };
        if ("enabled" in own) own.enabled = own.enabled ? "on" : "off";
        data[kind] = own;
      }
      body.append(
        this._form(
          kinds.map((kind) => ({
            type: "expandable",
            name: kind,
            title: this._kindName(kind),
            icon: KIND_ICONS[kind],
            expanded: this._shown.has(`${index}:alert:${kind}`),
            schema: this._alertSchema(kind, globals[kind], true),
          })),
          data,
          (value) => {
            const out = { ...(room.alerts || {}) };
            for (const kind of kinds) {
              const own = prune(value[kind] || {});
              if (own.enabled) own.enabled = own.enabled === "on";
              else delete own.enabled;
              if (Object.keys(own).length) out[kind] = own;
              else delete out[kind];
            }
            if (Object.keys(out).length) room.alerts = out;
            else delete room.alerts;
          },
          (f) => (f.type === "expandable" ? f.title || this._t("advanced") : this._label("alert", f.name))
        )
      );
    }
    const others = this._config.kinds.filter((k) => !kinds.includes(k));
    if (others.length) {
      body.append(
        this._form(
          [{ name: "customize", selector: { select: { mode: "dropdown", options: others.map((k) => ({ value: k, label: this._kindName(k) })) } } }],
          {},
          (value) => {
            if (!value.customize) return;
            this._shown.add(`${index}:alert:${value.customize}`);
            this._renderTab();
          },
          () => this._t("customize_alert")
        )
      );
    }
  }

  /** Lights of a room, its quiet morning (bedrooms) and its nap slots. */
  _roomLighting(body, room, index) {
    this._deviceList(body, room, "lights");
    this._addChips(body, [[this._t("light"), () => this._addItem(room, "lights")]]);
    const lighting = room.lighting || {};
    body.append(
      this._form(
        [{ name: "quiet_morning", selector: bool }],
        { quiet_morning: Boolean(lighting.quiet_morning) },
        (value) => {
          const next = { ...(room.lighting || {}) };
          if (value.quiet_morning) next.quiet_morning = true;
          else delete next.quiet_morning;
          if (Object.keys(next).length) room.lighting = next;
          else delete room.lighting;
        },
        (f) => this._label("lighting", f.name),
        (f) => this._helper("lighting", f.name)
      )
    );
    body.append(this._el("div", "subheader", this._t("naps")));
    const naps = Array.isArray(room.naps) ? room.naps : [];
    const days = { select: { multiple: true, mode: "list", options: WEEKDAYS.map((d) => ({ value: d, label: this._t(`day_${d}`) })) } };
    if (!naps.length) body.append(this._el("div", "help", this._t("no_naps")));
    const remove = (i) =>
      this._iconButton("mdi:delete-outline", this._t("remove"), () => {
        naps.splice(i, 1);
        if (naps.length) room.naps = naps;
        else delete room.naps;
        this._changed();
        this._renderTab();
      });
    naps.forEach((nap, i) => {
      const line = this._el("div", "device-item");
      if (typeof nap === "string") {
        // A nap entity (a schedule helper shared with House Rules…): a nap while it is on.
        line.append(
          this._form(
            [{ name: "entity", required: true, selector: pick("schedule") }],
            { entity: nap },
            (value) => {
              naps[i] = value.entity || nap;
              room.naps = naps;
            },
            () => this._t("nap_entity"),
            () => this._t("nap_entity_help")
          ),
          remove(i)
        );
        body.append(line);
        return;
      }
      line.append(
        this._form(
          [
            grid([
              { name: "start", required: true, selector: time },
              { name: "end", required: true, selector: time },
            ]),
            { name: "days", selector: days },
          ],
          nap,
          (value) => {
            naps[i] = prune(value);
            room.naps = naps;
          },
          (f) => this._t(`nap_${f.name}`),
          (f) => (f.name === "days" ? this._t("nap_days_help") : undefined)
        ),
        remove(i)
      );
      body.append(line);
    });
    this._addChips(body, [
      [
        this._t("nap"),
        () => {
          room.naps = [...naps, { start: "13:30:00", end: "15:30:00" }];
          this._changed();
          this._renderTab();
        },
      ],
      [
        this._t("nap_entity"),
        () => {
          room.naps = [...naps, ""];
          this._changed();
          this._renderTab();
        },
      ],
    ]);
    this._roomPresence(body, room);
  }

  /** Lights on presence moved to House Rules (2.0): a room that still has some says so, and can drop them. */
  _roomPresence(body, room) {
    if (!room.presence) return;
    body.append(this._el("div", "subheader", this._t("presence_title")));
    const line = this._el("div", "device-item");
    line.append(
      this._el("div", "help", this._t("presence_moved")),
      this._iconButton("mdi:delete-outline", this._t("presence_remove"), () => {
        delete room.presence;
        this._changed();
        this._renderTab();
      })
    );
    body.append(line);
  }

  /** Icons of what the room has (sensors, openings, devices), and a badge after a discovery. */
}
