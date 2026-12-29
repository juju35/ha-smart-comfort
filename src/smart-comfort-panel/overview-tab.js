// ── Overview tab ──
// The Overview tab: the home at a glance, its rooms, the outdoor places and the device control menu; the start card
// when nothing is set up yet. Methods of SmartComfortPanel, copied onto its prototype at registration.
import { DOMAIN, KIND_ICONS, unitOf } from "./constants.js";

import { intlLocale } from "./language.js";

// Each boost the overview offers (smart_comfort.boost): its button's label, the device families it runs, the alerts
// it works on.
const OV_BOOST_BY_ACTION = [
  ["cool", ["climate", "fans"], ["too_hot"]],
  ["heat", ["heating"], ["too_cold"]],
  ["purify", ["purifiers"], ["polluted_air", "tvoc_high", "hcho_high"]],
  ["dry", ["dehumidifiers"], ["humidity_high", "condensation_risk"]],
];
const OV_BOOST = Object.fromEntries(
  OV_BOOST_BY_ACTION.flatMap(([label, families, kinds]) => kinds.map((kind) => [kind, [label, families]]))
);

export class SmartComfortPanelOverview {

  _time(iso) {
    if (!iso) return "";
    const d = new Date(iso);
    const today = new Date().toDateString() === d.toDateString();
    return today
      ? d.toLocaleTimeString(intlLocale(this._hass), { hour: "2-digit", minute: "2-digit" })
      : d.toLocaleString(intlLocale(this._hass), { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  }

  /** Nothing set up yet: the discovery offered right away, its result opened in the Rooms tab. */
  _renderStart(content) {
    const options = this._config.options;
    if (options.rooms?.length || options.outdoors?.length) return;
    const card = this._card(this._t("start"), "mdi:home-search-outline");
    card.classList.add("start");
    const body = this._el("div", "discover");
    const button = this._button(this._t("discover"), () => {
      this._goTab("rooms");
      this._discover();
    });
    body.append(this._el("div", "discover-text", this._t("start_help")), button);
    card.append(body);
    content.append(card);
  }

  /** Whether the status is there; until then "…", or that the integration isn't loaded, in its place. */
  _hasStatus(content) {
    if (this._status) return true;
    content.append(this._status === undefined ? this._el("div", "banner", "…") : this._el("div", "banner error", this._t("not_loaded")));
    return false;
  }

  _renderOverview(content) {
    this._renderStart(content);
    const s = this._status;
    if (!this._hasStatus(content)) return;

    // Two columns. The main one: the score ring with a bar per room group and what is short of an alert, the alerts
    // to handle (the household mode in its header), the rooms by group. The side one: my day (the forecast's
    // gestures as a timeline), the devices in action with their reason and the switches, the last notification and
    // the suggestions. One column on a narrow screen.
    const score = this._ovScore(s);
    this._ovClock(s);
    if (s.simulation) {
      const until = s.simulation_until ? this._t("sim_until", { time: this._time(s.simulation_until) }) : this._t("sim_on");
      content.append(this._el("div", "banner", until));
    }
    const grid = this._el("div", "ovb");
    const main = this._el("div", "ovb-main");
    const side = this._el("div", "ovb-side");
    main.append(this._ovScoreCard(s, score), this._ovPriority(s, score), this._ovRooms(s, score));
    if (s.day) side.append(this._ovToday(s));
    side.append(this._ovActive(s));
    if (s.last_notification) {
      const last = this._card(this._t("last_notification"), "mdi:bell-outline");
      last.append(this._el("div", "last-title", s.last_notification.title || ""));
      last.append(this._el("div", "last-message", s.last_notification.message || ""));
      last.append(this._el("div", "alert-meta", this._time(s.last_notification.at)));
      side.append(last);
    }
    if (s.suggestions?.length) side.append(this._ovSuggestions(s));
    grid.append(main, side);
    content.append(grid);
  }

  /**
   * The home's score and its tone, the header's (_comfort), so both always agree. With what the home's score wins
   * back once some alerts are over (`gain`, at least 1 point while it wins anything), each alert's gain, the counts by
   * severity, each room's own score, the rooms short of an alert and what fixing them wins, and the rooms fine (no
   * alert, nothing short of one). The annexes stay out of it.
   */
  _ovScore(s) {
    const { score, tone } = this._comfort(s);
    const rooms = s.rooms || [];
    const annex = new Set(rooms.filter((r) => r.is_annex).map((r) => r.room_id));
    const counted = (s.alerts || []).filter((a) => !annex.has(a.room));
    const living = rooms.filter((r) => !r.is_annex);
    const now = this._homeScore(s);
    const won = (after) => (after - now > 0 ? Math.max(1, Math.round(after - now)) : 0);
    const gain = (alerts) => won(this._homeScore(s, new Set(alerts)));
    const gains = new Map(counted.map((a) => [a, gain([a])]));
    const counts = { critical: 0, warning: 0, info: 0 };
    for (const a of counted) counts[a.severity in counts ? a.severity : "info"] += 1;
    const roomScore = (r) => Math.round(this._roomScore(s, r));
    const short = living.filter((r) => Number(r.score_penalty) > 0);
    const gaps = won(this._homeScore(s, null, false));
    const okRooms = living.filter((r) => !(r.alerts || []).length && !(Number(r.score_penalty) > 0)).length;
    return { score, tone, gain, gains, counts, roomScore, short, gaps, annex, okRooms };
  }

  /**
   * While a boost or a pause runs, the overview redrawn every minute, so the time left keeps counting down between two
   * evaluations; stopped once none is left, or the panel is gone (disconnectedCallback).
   */
  _ovClock(s) {
    const running = this._ovHolds(s).length > 0;
    if (running && !this._ovTimer && typeof setInterval === "function") {
      this._ovTimer = setInterval(() => {
        if (this._tab === "overview") this._refreshTab();
      }, 60000);
      this._ovTimer?.unref?.();
    } else if (!running && this._ovTimer) {
      clearInterval(this._ovTimer);
      this._ovTimer = null;
    }
  }

  /** The room groups counted in the score (living spaces, bedrooms, bathrooms), each with its rooms and score. */
  _ovGroupScores(s, c) {
    const rooms = s.rooms || [];
    return ["living_space", "bedroom", "bathroom"]
      .map((type) => {
        const mine = rooms.filter((r) => (r.type || (r.is_annex ? "annex" : "living_space")) === type);
        if (!mine.length) return null;
        const score = Math.round(mine.map(c.roomScore).reduce((x, y) => x + y, 0) / mine.length);
        return { type, rooms: mine, score, tone: score >= 80 ? "good" : score >= 50 ? "warn" : "bad" };
      })
      .filter(Boolean);
  }

  /**
   * The score card: a ring with the home's score, how many points to watch and their counts by severity, a bar per
   * room group with its score, and the rooms short of an alert with the points they cost.
   */
  _ovScoreCard(s, c) {
    const card = this._el("div", "card scorecard");
    const ring = this._el("div", `ring ${c.tone}`);
    ring.setAttribute("style", `--p: ${Math.max(0, Math.min(100, c.score))}`);
    ring.setAttribute("role", "img");
    ring.setAttribute("aria-label", `${this._t("ov_comfort")} ${c.score} / 100`);
    const value = this._el("span", "ring-value", String(c.score));
    value.append(this._el("small", "", "/100"));
    ring.append(value);
    const body = this._el("div", "score-body");
    const total = c.counts.critical + c.counts.warning + c.counts.info;
    body.append(this._el("div", "score-title", total ? this._t("ov_points", { n: total }) : this._t("ov_all_good")));
    const counts = this._el("div", "counts");
    for (const [key, n, tone] of [
      ["ov_critical", c.counts.critical, "bad"],
      ["ov_watch", c.counts.warning, "warn"],
      ["ov_info", c.counts.info, "info"],
      ["ov_rooms_ok", c.okRooms, "good"],
    ]) {
      if (n) counts.append(this._el("span", `kpi ${tone}`, `${n} ${this._t(key)}`));
    }
    body.append(counts);
    const groups = this._ovGroupScores(s, c);
    if (groups.length) {
      const bars = this._el("div", "gbars");
      for (const g of groups) {
        const bar = this._el("span", `gbar ${g.tone}`);
        const fill = this._el("i");
        fill.setAttribute("style", `width: ${g.score}%`);
        bar.append(fill);
        bars.append(this._el("span", "gbar-name", this._t(`grp_${g.type}`)), bar, this._el("b", `gbar-score ${g.tone}`, String(g.score)));
      }
      body.append(bars);
    }
    if (c.gaps > 0) {
      const gap = this._el("div", "gapline", `${this._t("ov_gap")} · ${c.short.map((r) => r.name).join(", ")} `);
      gap.append(this._el("span", "gain", this._t("ov_gain", { n: c.gaps })));
      body.append(gap);
    }
    card.append(ring, body);
    return card;
  }

  /** A switch as a pill: its state's icon and words, a click turns it the other way. */
  _ovToggle(on, onIcon, offIcon, onKey, offKey, key) {
    const b = this._el("button", `pill${on ? " on" : ""}`);
    const i = document.createElement("ha-icon");
    i.icon = on ? onIcon : offIcon;
    b.append(i, document.createTextNode(this._t(on ? onKey : offKey)));
    b.addEventListener("click", () => this._hass.callService("switch", on ? "turn_off" : "turn_on", { entity_id: this._switch(key) }));
    return b;
  }

  /**
   * Devices in action: every device Smart Comfort drives that is doing something, with its reason in words; then the
   * switches (notifications, device control, adaptive lighting, central heating, simulation).
   */
  _ovActive(s) {
    const card = this._card(this._t("ov_active"), "mdi:cog-play-outline");
    card.classList.add("active-card");
    const idle = new Set(["idle", "heat_off"]);
    const list = this._el("div", "active-list");
    for (const r of s.rooms || []) {
      for (const [entityId, d] of Object.entries(r.devices || {})) {
        if (!d.reason || idle.has(d.reason_code)) continue;
        const name = this._hass.states?.[entityId]?.attributes?.friendly_name || entityId;
        const line = this._el("div", "active-row");
        line.append(this._el("b", "", name), this._el("span", "why", d.reason));
        list.append(line);
      }
    }
    card.append(list.children.length ? list : this._el("div", "empty", this._t("ov_active_none")));
    const toggle = (...args) => this._ovToggle(...args);
    const row = this._el("div", "filters switches");
    row.append(
      toggle(s.notifications_enabled, "mdi:bell", "mdi:bell-off", "notifications_on", "notifications_off", "notifications"),
      this._controlMenu(s, toggle),
      ...(s.central_heating ? [this._centralPill(s)] : []),
      ...((s.rooms || []).some((r) => Object.keys(r.lights || {}).length)
        ? [toggle(s.lighting_enabled, "mdi:lightbulb-auto", "mdi:lightbulb-off-outline", "lighting_on", "lighting_off", "lighting")]
        : []),
      toggle(!!s.simulation, "mdi:test-tube", "mdi:test-tube-off", "simulation_on", "simulation_off", "simulation")
    );
    card.append(row);
    return card;
  }

  /** A duration in minutes, in words: "45 min", "1 h", "1 h 10". */
  _ovDuration(minutes) {
    if (minutes < 60) return this._t("dur_min", { n: minutes });
    const h = Math.floor(minutes / 60);
    const m = minutes % 60;
    return m ? this._t("dur_hm", { h, m: String(m).padStart(2, "0") }) : this._t("dur_h", { h });
  }

  _ovLeft(iso) {
    return this._ovDuration(Math.max(1, Math.ceil((Date.parse(iso) - Date.now()) / 60000)));
  }

  /** The boosts and pauses under way (of the room, when given), the time left still to come. */
  _ovHolds(s, roomId) {
    const now = Date.now();
    return (s.holds || []).filter((h) => Date.parse(h.until) > now && (roomId === undefined || h.room === roomId));
  }

  /**
   * An alert's button when a device of its room can work on it (too hot: cool, too cold: heat, polluted: purify, damp:
   * dry): a boost of an hour; while they run, the time left, and a tap ends it. None while the control is off. Too
   * cold offers the heaters only: a boosted air conditioner cools (control.boost).
   */
  _ovAction(s, a) {
    const action = OV_BOOST[a.kind];
    if (!action || !s.control_enabled) return null;
    const room = (s.rooms || []).find((r) => r.room_id === a.room);
    const families = action[1].filter((f) => (room?.families || []).includes(f) && (s.control_families || {})[f] !== false);
    if (!families.length) return null;
    const boosted = this._ovHolds(s, a.room).filter((h) => h.kind === "boost" && families.includes(h.family));
    const b = this._el("button", `act${boosted.length ? " on" : ""}`);
    b.append(
      this._iconOf("mdi:rocket-launch-outline"),
      document.createTextNode(
        boosted.length ? this._t("ov_boost_left", { left: this._ovLeft(boosted[0].until) }) : this._t(`act_${action[0]}`, { d: this._ovDuration(60) })
      )
    );
    b.setAttribute("aria-pressed", String(boosted.length > 0));
    // What a click acts on, in the markup: a block that shows the same is kept as it is (keep-drawn.js)
    b.dataset.on = JSON.stringify([boosted.map((h) => h.entity_id), a.room, families]);
    b.addEventListener("click", () =>
      boosted.length
        ? this._service("resume_control", { devices: boosted.map((h) => h.entity_id) })
        : this._service("boost", { rooms: [a.room], families, duration: 60 })
    );
    return b;
  }

  /**
   * To handle first: every alert, tinted by its severity, the most severe first, then the one that gains the most
   * points. A household alert (too hot or too cold in enough living spaces) stands for its rooms' alerts.
   */
  _ovPriority(s, c) {
    const groups = s.household_alerts || [];
    const grouped = new Set(groups.flatMap((g) => g.rooms.map((r) => `${r}|${g.kind}`)));
    const alerts = (s.alerts || []).filter((a) => !grouped.has(`${a.room}|${a.kind}`));
    const card = this._card(`${this._t("ov_first")} · ${alerts.length}`, "mdi:arrow-up-bold-circle-outline");
    card.classList.add("prio");
    card.children[0]?.append(this._el("span", "grow"), this._modeMenu(s));
    if (!alerts.length) card.append(this._el("div", "empty", this._t("no_alerts")));
    const rank = { critical: 3, warning: 2, info: 1 };
    alerts.sort((x, y) => (rank[y.severity] ?? 1) - (rank[x.severity] ?? 1) || (c.gains.get(y) ?? 0) - (c.gains.get(x) ?? 0));
    for (const g of groups) card.append(this._ovHousehold(s, c, g));
    for (const a of alerts) {
      const tone = a.severity === "critical" ? "bad" : a.severity === "warning" ? "warn" : "info";
      const row = this._el("div", `prow ${tone}`);
      const badge = this._el("span", "kbadge");
      badge.append(this._iconOf(KIND_ICONS[a.kind] || "mdi:alert"));
      const body = this._el("div", "alert-body");
      body.append(this._el("div", "alert-title", `${a.room_name} — ${this._kindName(a.kind)}`));
      const unit = unitOf(a);
      const value = a.kind === "ventilate" || a.kind === "close_windows" ? a.temperature : a.value;
      const digits = ["co2_high", "tvoc_high", "hcho_high", "polluted_air", "bad_air_outside"].includes(a.kind) ? 0 : 1;
      const parts = [unit === "°C" ? this._degrees(value, digits, a.kind === "condensation_risk") : `${this._format(value, digits)}${unit === "/6" ? "" : " "}${unit}`];
      parts.push(`${this._t("since")} ${this._time(a.since)}`);
      parts.push(a.notified_at ? `${this._t("notified")} ${this._time(a.notified_at)}` : this._t("pending"));
      for (const flag of ["snoozed", "acknowledged", "handled"]) if (a[flag]) parts.push(this._t(flag));
      if (a.flooded) parts.push(this._t("flooded"));
      if (a.reminders) parts.push(this._t("reminder_n", { n: a.reminders }));
      // An annex's alert: listed, but out of the score and of the counts above.
      if (c.annex.has(a.room)) parts.push(this._t("ov_not_counted"));
      body.append(this._el("div", "alert-meta", parts.join(" · ")));
      row.append(badge, body);
      const gain = c.gains.get(a);
      if (gain > 0) row.append(this._el("span", "gain", this._t("ov_gain", { n: gain })));
      const act = this._ovAction(s, a);
      if (act) row.append(act);
      row.append(
        this._iconButton("mdi:alarm-snooze", this._t("snooze"), () => this._service("snooze", { rooms: [a.room], kinds: [a.kind] })),
        this._iconButton("mdi:check", this._t("acknowledge"), () => this._service("acknowledge", { rooms: [a.room], kinds: [a.kind] }))
      );
      card.append(row);
    }
    const footer = this._el("div", "card-actions");
    footer.append(this._button(this._t("notify_now"), () => this._service("notify_now")));
    if (Object.keys(s.snoozes || {}).length || alerts.some((a) => a.snoozed)) {
      footer.append(this._button(this._t("unsnooze"), () => this._service("unsnooze")));
    }
    card.append(footer);
    return card;
  }

  /**
   * My day: the day's type and high from the forecast, the low, the change since yesterday and tomorrow's high; its
   * gestures as a timeline (to do or automatic); the expensive hours.
   */
  _ovToday(s) {
    const d = s.day;
    const hot = ["hot", "very_hot"].includes(d.type);
    const card = this._card(this._t("ov_day"), hot ? "mdi:weather-sunny" : "mdi:weather-partly-cloudy");
    card.classList.add("today");
    const tone = hot ? "warn" : ["cold", "cool"].includes(d.type) ? "info" : "good";
    card.append(this._el("div", `alert-title day-title ${tone}`, d.title || ""));
    const facts = [];
    if (d.low != null) facts.push(this._t("today_low", { low: this._format(d.low, 1) }));
    if (d.change != null && Math.abs(d.change) >= 0.5) facts.push(this._t(d.change > 0 ? "today_up" : "today_down", { n: this._format(Math.abs(d.change), 1) }));
    if (d.tomorrow_high != null) facts.push(this._t("today_tomorrow", { high: this._format(d.tomorrow_high, 1) }));
    if (facts.length) card.append(this._el("div", "alert-meta", facts.join(" · ")));
    const line = this._el("div", "dayline");
    for (const a of d.actions || []) {
      const row = this._el("div", `today-row${a.auto ? " auto" : ""}`);
      row.append(this._el("i", "tdot"), this._el("span", "today-text", a.text || a.key), this._el("span", `rhold${a.auto ? " boost" : ""}`, this._t(a.auto ? "auto" : "to_do")));
      line.append(row);
    }
    if (line.children.length) card.append(line);
    if (s.expensive) card.append(this._el("div", "gain", this._t("expensive_now")));
    return card;
  }

  /** The learned suggestions: what was spotted and the change each would make, applied or dismissed here. */
  _ovSuggestions(s) {
    const card = this._card(this._t("sg_title"), "mdi:lightbulb-on-outline");
    for (const g of s.suggestions) {
      const row = this._el("div", "today-row sg");
      const values = {
        room: g.room_name,
        alert: g.kind ? this._kindName(g.kind) : "",
        count: g.count,
        value: g.value != null ? this._format(g.value, 1) : "",
        device: this._hass.states?.[g.entity_id]?.attributes?.friendly_name || g.entity_id || "",
      };
      row.append(this._el("span", "today-text", this._t(`sg_${g.type}`, values)));
      const send = (accept) => this._hass.callWS({ type: `${DOMAIN}/suggestion`, suggestion: g.id, accept });
      row.append(this._button(this._t("sg_accept"), () => send(true), "primary"), this._button(this._t("sg_dismiss"), () => send(false)));
      card.append(row);
    }
    return card;
  }

  /** A household alert: one row for the living spaces too hot (or too cold) at once, their values listed. */
  _ovHousehold(s, c, g) {
    const members = g.rooms.map((r) => (s.alerts || []).find((a) => a.room === r && a.kind === g.kind)).filter(Boolean);
    const rank = { critical: 3, warning: 2, info: 1 };
    const top = members.reduce((x, y) => ((rank[y.severity] ?? 1) > (rank[x.severity] ?? 1) ? y : x), members[0]);
    const tone = top?.severity === "critical" ? "bad" : top?.severity === "warning" ? "warn" : "info";
    const row = this._el("div", `prow ${tone}`);
    const badge = this._el("span", "kbadge");
    badge.append(this._iconOf(g.kind === "too_cold" ? "mdi:home-thermometer-outline" : "mdi:home-thermometer"));
    const body = this._el("div", "alert-body");
    body.append(this._el("div", "alert-title", `${this._t("home")} — ${this._t(`household_${g.kind}`)}`));
    const values = members.map((a) => `${a.room_name} ${this._degrees(a.value)}`);
    body.append(this._el("div", "alert-meta", [...values, this._t("household_rooms", { n: members.length })].join(" · ")));
    row.append(badge, body);
    const gain = c.gain(members);
    if (gain > 0) row.append(this._el("span", "gain", this._t("ov_gain", { n: gain })));
    const rooms = members.map((a) => a.room);
    row.append(
      this._iconButton("mdi:alarm-snooze", this._t("snooze"), () => this._service("snooze", { rooms, kinds: [g.kind] })),
      this._iconButton("mdi:check", this._t("acknowledge"), () => this._service("acknowledge", { rooms, kinds: [g.kind] }))
    );
    return row;
  }

  /** The household mode: one pill (the mode in force, "Auto · …" when automatic) opening the five choices. */
  _modeMenu(s) {
    const modes = ["auto", "home", "away", "vacation", "guests"];
    const chosen = s.household_mode || "auto";
    const inForce = s.mode || "home";
    const icons = { auto: "mdi:home-automation", home: "mdi:home", away: "mdi:home-export-outline", vacation: "mdi:beach", guests: "mdi:account-group" };
    const menu = this._el("details", "more ctl");
    menu.open = !!this._modeOpen;
    menu.addEventListener("toggle", () => (this._modeOpen = menu.open));
    const sum = this._el("summary", `pill${inForce === "home" ? " on" : " part"}`);
    const label = chosen === "auto" ? this._t("mode_auto", { mode: this._t(`mode_${inForce}`) }) : this._t(`mode_${chosen}`);
    const chevron = this._iconOf("mdi:chevron-down");
    chevron.className = "chev";
    sum.append(this._iconOf(icons[inForce] || icons.home), document.createTextNode(label), chevron);
    sum.title = this._t("mode_title");
    const pop = this._el("div", "pop");
    for (const mode of modes) {
      const b = this._el("button", `crow${mode === chosen ? " on" : ""}`);
      b.setAttribute("role", "radio");
      b.setAttribute("aria-checked", String(mode === chosen));
      b.append(this._iconOf(icons[mode]), this._el("span", "cl", mode === "auto" ? this._t("mode_auto", { mode: this._t(`mode_${inForce}`) }) : this._t(`mode_${mode}`)));
      b.addEventListener("click", () => {
        const entity = Object.values(this._hass.entities || {}).find(
          (e) => e.platform === DOMAIN && e.entity_id.startsWith("select.") && e.translation_key === "household_mode"
        );
        this._hass.callService("select", "select_option", { entity_id: entity?.entity_id || "select.smart_comfort_household_mode", option: mode });
        menu.open = false;
      });
      pop.append(b);
    }
    menu.append(sum, pop);
    return menu;
  }

  /** The rooms card: every room, or only those to watch (an alert, or short of one), by group. */
  _ovRooms(s, c) {
    const card = this._card(this._t("ov_rooms"), "mdi:home-group");
    card.classList.add("rooms-card");
    const filter = this._el("span", "seg");
    for (const [key, on] of [["ov_all", !this._ovWatch], ["ov_watch_only", !!this._ovWatch]]) {
      const b = this._el("button", `pill${on ? " on" : ""}`, this._t(key));
      b.setAttribute("aria-pressed", String(on));
      b.addEventListener("click", () => {
        this._ovWatch = key === "ov_watch_only";
        this._renderTab();
      });
      filter.append(b);
    }
    card.children[0]?.append(this._el("span", "grow"), filter);
    card.append(this._ovGroups(s, c));
    return card;
  }

  /** The rooms by type (living spaces, bedrooms, bathrooms, annexes not counted), then the outdoors. */
  _ovGroups(s, c) {
    const watch = (r) => (r.alerts || []).length || Number(r.score_penalty) > 0;
    const rooms = (s.rooms || []).filter((r) => !this._ovWatch || watch(r));
    const wrap = this._el("div", "groups");
    const toneOf = (r) =>
      (r.alerts || []).length
        ? (s.alerts || []).some((a) => a.room === r.room_id && a.severity === "critical")
          ? "bad"
          : (s.alerts || []).some((a) => a.room === r.room_id && a.severity === "warning")
            ? "warn"
            : "info"
        : "good";
    for (const type of ["living_space", "bedroom", "bathroom", "annex"]) {
      const mine = rooms.filter((r) => (r.type || (r.is_annex ? "annex" : "living_space")) === type);
      if (!mine.length) continue;
      const annex = type === "annex";
      const scores = mine.map(c.roomScore);
      const gscore = Math.round(scores.reduce((a, b) => a + b, 0) / scores.length);
      const gtone = annex ? "idle" : gscore >= 80 ? "good" : gscore >= 50 ? "warn" : "bad";
      const section = this._el("section", "group");
      const h = this._el("h2", "gtitle");
      h.append(this._el("i", `dot ${gtone}`), this._el("span", "gname", annex ? `${this._t("grp_annex")} · ${this._t("ov_not_counted")}` : this._t(`grp_${type}`)));
      if (!annex) {
        const pill = this._el("span", `gscore ${gtone}`, String(gscore));
        pill.append(this._el("small", "", "/100"));
        h.append(pill);
      }
      section.append(h);
      for (const r of mine) {
        const tone = toneOf(r);
        const tile = this._el("button", `rtile ${tone}`);
        const open = this._ovOpen?.has(r.room_id) ?? false;
        const badge = this._el("span", "kbadge");
        const conf = (this._config.options.rooms || []).find((x) => x.name === r.name);
        badge.append(this._iconOf(this._roomIcon(conf || r)));
        const txt = this._el("span", "rtxt");
        txt.append(this._el("span", "rname", r.name));
        const state = (r.alerts || []).length ? r.alerts.map((k) => this._kindName(k)).join(", ") : this._t("ok");
        txt.append(this._el("span", "rstate", state));
        const values = [
          typeof r.temperature === "number" ? this._degrees(r.temperature) : "",
          typeof r.humidity === "number" ? `${this._format(r.humidity, 0)} %` : "",
          typeof r.co2 === "number" ? `${this._format(r.co2, 0)} ppm` : "",
        ].filter(Boolean);
        if (values.length) txt.append(this._el("span", "rdet", values.join(" · ")));
        const holds = this._ovHolds(s, r.room_id);
        const hold = holds.find((x) => x.kind === "boost") || holds[0];
        if (hold) {
          txt.append(this._el("span", `rhold ${hold.kind}`, this._t(hold.kind === "boost" ? "ov_boost_left" : "ov_paused_left", { left: this._ovLeft(hold.until) })));
        }
        tile.append(badge, txt);
        if (!annex) tile.append(this._el("span", "rscore", String(c.roomScore(r))));
        tile.setAttribute("aria-label", `${r.name}: ${state}`);
        tile.setAttribute("aria-expanded", String(open));
        tile.addEventListener("click", () => {
          this._ovOpen ??= new Set();
          if (open) this._ovOpen.delete(r.room_id);
          else this._ovOpen.add(r.room_id);
          this._renderTab();
        });
        section.append(tile);
        if (open) section.append(this._ovDetail(r));
      }
      wrap.append(section);
    }
    const places = s.outdoors || [];
    if (places.length) {
      const section = this._el("section", "group");
      const h = this._el("h2", "gtitle");
      h.append(this._el("i", "dot idle"), this._el("span", "gname", this._t("outdoors")));
      section.append(h);
      for (const place of places) {
        const conf = (this._config.options.outdoors || []).find((p) => p.name === place.name);
        const tile = this._el("button", `rtile ${typeof place.air_quality === "number" && place.air_quality >= 4 ? "warn" : "idle"}`);
        const badge = this._el("span", "kbadge");
        badge.append(this._iconOf(this._roomIcon(conf || place, true)));
        const txt = this._el("span", "rtxt");
        txt.append(this._el("span", "rname", place.name));
        txt.append(this._el("span", "rstate", typeof place.temperature === "number" ? this._degrees(place.temperature) : "–"));
        const det = [
          typeof place.air_quality === "number" ? `${this._t("outdoor_air")} ${this._format(place.air_quality, 0)}/6` : "",
          typeof place.noise === "number" ? `${this._format(place.noise, 0)} dB` : "",
        ].filter(Boolean);
        if (det.length) txt.append(this._el("span", "rdet", det.join(" · ")));
        tile.append(badge, txt);
        tile.addEventListener("click", () => this._goTab("outdoors"));
        section.append(tile);
      }
      wrap.append(section);
    }
    wrap.setAttribute("style", `--gcols: ${Math.min(5, Math.max(1, wrap.children.length))}`);
    return wrap;
  }

  /**
   * A room's tile unfolded: each of its devices and lights with its state, what Smart Comfort aims for and, changed by
   * hand, until when it is left alone; then a link to its settings in the Rooms tab.
   */
  _ovDetail(r) {
    const detail = this._el("div", "rdetail");
    const devices = [...Object.entries(r.devices || {}), ...Object.entries(r.lights || {})];
    if (devices.length) {
      const list = this._el("div", "devices");
      for (const [entityId, d] of devices) {
        const state = this._hass.states?.[entityId];
        const line = this._el("div", "device");
        line.append(this._el("span", "device-name", state?.attributes?.friendly_name || entityId));
        const info = [state ? (this._hass.formatEntityState?.(state) ?? state.state) : "–"];
        // Why it is in its state, in words (the server's); else its target and a change by hand.
        if (d.reason) info.push(d.reason);
        else {
          if (d.target) info.push(`${this._t("target")} ${this._targetLabel(d.target) ?? d.target}`);
          if (d.override_until) info.push(`${this._t("manual")} ${this._time(d.override_until)}`);
        }
        line.append(this._el("span", "device-state", info.join(" · ")));
        list.append(line);
      }
      detail.append(list);
    }
    const link = this._el("button", "link", this._t("ov_settings"));
    link.addEventListener("click", () => this._openRoom(r.name));
    detail.append(link);
    return detail;
  }

  /** The room opened in the Rooms tab. */
  _openRoom(name) {
    const index = (this._draft?.rooms || this._config.options.rooms || []).findIndex((x) => x.name === name);
    if (index >= 0) {
      this._expanded?.add(index);
      this._roomSel = index;
    }
    this._goTab("rooms");
  }

  // The central heating switch (#151): amber while on with the number of rooms calling for heat, plain while off,
  // "paused" once changed by hand; a click opens its more-info.
  _centralPill(s) {
    const c = s.central_heating;
    const on = c.on === true;
    const b = this._el("button", `pill${on ? " part" : ""}`);
    const i = document.createElement("ha-icon");
    i.icon = on ? "mdi:fire" : "mdi:fire-off";
    const n = (s.heat_demand || []).length;
    const text = c.on == null ? this._t("central_unavailable") : on ? (n ? this._t("central_on_rooms", { n }) : this._t("central_on")) : this._t("central_off");
    b.append(i, document.createTextNode(c.manual ? `${text} · ${this._t("central_manual")}` : text));
    if (n) b.title = s.heat_demand.join(", ");
    b.addEventListener("click", () => this._moreInfo(c.entity_id));
    return b;
  }

  // Device control: one pill opening a menu, the general switch and one per device family set up.
  _controlMenu(s, toggle) {
    const families = Object.entries(s.control_families || {});
    if (!families.length) {
      return toggle(s.control_enabled, "mdi:air-conditioner", "mdi:hand-back-right-off", "control_on", "control_off", "control");
    }
    const partial = s.control_enabled && families.some(([, on]) => !on);
    const menu = this._el("details", "more ctl");
    menu.open = !!this._controlOpen;
    menu.addEventListener("toggle", () => (this._controlOpen = menu.open));
    const sum = this._el("summary", `pill${s.control_enabled ? (partial ? " part" : " on") : ""}`);
    const icon = document.createElement("ha-icon");
    icon.icon = s.control_enabled ? "mdi:air-conditioner" : "mdi:hand-back-right-off";
    const chevron = document.createElement("ha-icon");
    chevron.icon = "mdi:chevron-down";
    chevron.className = "chev";
    sum.append(icon, document.createTextNode(this._t(s.control_enabled ? (partial ? "control_partial" : "control_on") : "control_off")), chevron);
    const pop = this._el("div", "pop");
    const row = (on, iconOn, iconOff, label, key, disabled) => {
      const b = this._el("button", `crow${on ? " on" : ""}`);
      b.disabled = !!disabled;
      b.setAttribute("role", "switch");
      b.setAttribute("aria-checked", String(on));
      const i = document.createElement("ha-icon");
      i.icon = on ? iconOn : iconOff;
      b.append(i, this._el("span", "cl", label), this._el("span", `knob${on ? " on" : ""}`));
      b.addEventListener("click", () =>
        this._hass.callService("switch", on ? "turn_off" : "turn_on", { entity_id: this._switch(key) })
      );
      return b;
    };
    const icons = {
      climate: ["mdi:air-conditioner", "mdi:snowflake-off"],
      fans: ["mdi:fan", "mdi:fan-off"],
      purifiers: ["mdi:air-purifier", "mdi:air-purifier-off"],
      dehumidifiers: ["mdi:air-humidifier", "mdi:air-humidifier-off"],
      heating: ["mdi:radiator", "mdi:radiator-disabled"],
      covers: ["mdi:window-shutter", "mdi:window-shutter-open"],
    };
    pop.append(row(s.control_enabled, "mdi:air-conditioner", "mdi:hand-back-right-off", this._t("control_all"), "control"));
    for (const [family, on] of families) {
      // Under the general switch: greyed out while it is off, its own state kept.
      pop.append(row(on, ...icons[family], this._t(`control_${family}`), `control_${family}`, !s.control_enabled));
    }
    menu.append(sum, pop);
    return menu;
  }

  _switch(key) {
    const entries = Object.values(this._hass.entities || {}).filter(
      (e) => e.platform === DOMAIN && e.entity_id.startsWith("switch.")
    );
    const found = entries.find((e) => e.translation_key === key);
    if (found) return found.entity_id;
    return {
      control: "switch.smart_comfort_device_control",
      control_climate: "switch.smart_comfort_air_conditioner_control",
      control_fans: "switch.smart_comfort_fan_control",
      control_purifiers: "switch.smart_comfort_purifier_control",
      control_dehumidifiers: "switch.smart_comfort_dehumidifier_control",
      control_heating: "switch.smart_comfort_heating_control",
      control_covers: "switch.smart_comfort_cover_control",
      lighting: "switch.smart_comfort_adaptive_lighting",
      simulation: "switch.smart_comfort_simulation",
    }[key] || "switch.smart_comfort_notifications";
  }
}
