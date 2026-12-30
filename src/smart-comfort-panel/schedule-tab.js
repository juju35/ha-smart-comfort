// ── Schedule tab ──
// The Schedule tab: every time window on one 24-hour line, with the time now. Methods of SmartComfortPanel, copied
// onto its prototype at registration.
import { isEmpty, merged } from "./configuration.js";
import { grid, minutesOf, time } from "./form.js";
import { scReplace } from "./keep-drawn.js";

export class SmartComfortPanelSchedule {

  // Schedule: every time window on one 24-hour line.

  _scheduleRows() {
    const control = merged(this._config.defaults.control, this._draft.control || {});
    const lighting = merged(this._config.defaults.lighting, this._draft.lighting || {});
    const general = merged(this._config.defaults.general, this._draft);
    // Today's night cooling (the briefing's gesture), until the end of the quiet night; the briefing at its time.
    const cooling = (this._status?.day?.actions || []).find((a) => a.key === "night_cooling" && a.at);
    const briefing = String(general.briefing_time || "").slice(0, 5);
    const after = (hhmm, minutes) => {
      const m = minutesOf(hhmm);
      if (m === null) return null;
      const t = (m + minutes) % 1440;
      return `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`;
    };
    return [
      { key: "quiet", group: "quiet", icon: "mdi:bell-sleep-outline", start: general.quiet_start, end: general.quiet_end },
      { key: "night", group: "quiet", icon: "mdi:weather-night", start: control.night_start, end: control.night_end },
      { key: "morning", group: "quiet", icon: "mdi:weather-sunset-up", start: control.night_end || "00:00", end: lighting.morning_end },
      // Energy: today's expensive hours so far (the tariff entity), the heaters lower and the air conditioners later.
      ...(general.tariff ? [{ key: "tariff", group: "energy", icon: "mdi:cash-clock", spans: this._status?.expensive_spans || [], ahead: this._status?.expensive_ahead || [], view: true }] : []),
      { key: "boost", group: "air", icon: "mdi:window-open-variant", start: control.start, end: control.end },
      ...(cooling ? [{ key: "night_cooling", group: "air", icon: "mdi:weather-windy", start: cooling.at, end: control.night_end || "07:00", view: true }] : []),
      ...(briefing ? [{ key: "briefing", group: "notify", icon: "mdi:message-text-clock-outline", start: briefing, end: after(briefing, 20), view: true }] : []),
      {
        key: "displays",
        group: "notify",
        icon: "mdi:led-off",
        // Unset: the quiet night.
        start: control.display_off && control.display_on ? control.display_off : control.night_start,
        end: control.display_off && control.display_on ? control.display_on : control.night_end,
        own: { start: control.display_off, end: control.display_on },
      },
    ];
  }

  /** The quiet window under way (the night first), with its times, as the state of the header. */
  _scheduleNow(rows) {
    const date = new Date();
    const now = date.getHours() * 60 + date.getMinutes();
    for (const key of ["night", "morning", "quiet"]) {
      const row = rows.find((r) => r.key === key);
      const [from, to] = [minutesOf(row?.start), minutesOf(row?.end)];
      if (from === null || to === null || from === to) continue;
      if (from < to ? now >= from && now < to : now >= from || now < to) {
        return { tone: "info", pill: `${this._t(`sched_${key}`)} · ${row.start.slice(0, 5)}–${row.end.slice(0, 5)}` };
      }
    }
    return {};
  }

  /** The header: the quiet window under way, and the choice between today and the week. */
  _scheduleHeader(rows = this._scheduleRows()) {
    // Today (the 24-hour line) or the week (the forecast's next days, their type and the household mode).
    const week = this._schedView === "week";
    const seg = this._el("div", "seg");
    for (const view of ["today", "week"]) {
      const b = this._el("button", `pill${(view === "week") === week ? " on" : ""}`, this._t(`sched_${view}`));
      b.setAttribute("aria-pressed", String((view === "week") === week));
      b.addEventListener("click", () => {
        this._schedView = view;
        this._renderTab();
      });
      seg.append(b);
    }
    return this._tabHeader("schedule", { ...this._scheduleNow(rows), help: this._t(week ? "sched_week_help" : "sched_help"), actions: [seg] });
  }

  _renderSchedule(content) {
    const rows = this._scheduleRows();
    const day = this._el("div", "card");
    const week = this._schedView === "week";
    day.append(week ? this._scheduleWeek() : this._timeline(rows));
    content.append(this._scheduleHeader(rows), day);
    this._renderScheduleForms(content, rows);
  }

  /** The time windows on one 24-hour line, with the time now. */
  _timeline(rows) {
    const line = this._el("div", "timeline");
    const scale = this._el("div", "tl-scale");
    for (const h of [0, 6, 12, 18, 24]) {
      const tick = this._el("span", "tl-tick", `${String(h).padStart(2, "0")}:00`);
      tick.style.left = `${(h / 24) * 100}%`;
      scale.append(tick);
    }
    line.append(this._el("span", ""), scale);
    const now = new Date();
    const nowLeft = `${((now.getHours() * 60 + now.getMinutes()) / 1440) * 100}%`;
    let group = null;
    for (const row of rows) {
      // The rows by group: quiet hours, air and shutters, notifications.
      if (row.group !== group) {
        group = row.group;
        line.append(this._el("span", "tl-group", this._t(`sched_group_${group}`)));
      }
      const label = this._el("span", "tl-label");
      const i = document.createElement("ha-icon");
      i.icon = row.icon;
      label.append(i, this._el("span", "", this._t(`sched_${row.key}`)));
      const bar = this._el("div", `tl-bar ${row.key}`);
      const from = minutesOf(row.start);
      const to = minutesOf(row.end);
      if (row.spans) {
        // Spans seen today, the last one still open until now.
        const nowMin = now.getHours() * 60 + now.getMinutes();
        for (const [a, b] of row.spans) {
          const s0 = minutesOf(a);
          const e0 = b ? minutesOf(b) : nowMin;
          if (s0 !== null && e0 !== null && e0 > s0) bar.append(this._segment(s0, e0));
        }
        // The likely rest of today: yesterday's expensive hours after now, lighter.
        for (const [a, b] of row.ahead || []) {
          const s0 = minutesOf(a);
          const e0 = b === "24:00" ? 1440 : minutesOf(b);
          if (s0 === null || e0 === null || e0 <= s0) continue;
          const seg = this._segment(s0, e0);
          seg.className = "tl-seg ahead";
          seg.title = this._t("sched_tariff_ahead");
          bar.append(seg);
        }
        if (!bar.children.length) bar.classList.add("unset");
      } else if (from === null || to === null || from === to) {
        // Unset (or equal bounds): never, except the window boost which then runs all day.
        if (row.key === "boost" && (from === null || from === to)) bar.append(this._segment(0, 1440));
        else bar.classList.add("unset");
      } else if (from < to) {
        bar.append(this._segment(from, to));
      } else {
        bar.append(this._segment(from, 1440), this._segment(0, to));
      }
      const marker = this._el("span", "tl-now");
      marker.style.left = nowLeft;
      bar.append(marker);
      line.append(label, bar);
    }
    return line;
  }

  /** The week: one column per forecast day, its type, high / low and household mode. */
  _scheduleWeek() {
    const s = this._status || {};
    const wrap = this._el("div", "sched-week");
    const days = s.forecast || [];
    if (!days.length) {
      wrap.append(this._el("div", "empty", this._t("od_no_forecast")));
      return wrap;
    }
    const lang = this._hass?.locale?.language || this._hass?.language;
    for (const [i, d] of days.entries()) {
      const col = this._el("div", `od-day ${["hot", "very_hot"].includes(d.type) ? "warn" : ["cold", "cool"].includes(d.type) ? "info" : "good"}`);
      col.append(this._el("b", "", d.date ? new Date(d.date).toLocaleDateString(lang, { weekday: "short" }) : ""));
      col.append(this._el("span", "od-type", d.type ? this._t(`od_${d.type}`) : "–"));
      col.append(this._el("small", "", [d.high, d.low].filter((v) => v != null).map((v) => `${this._format(this._inShownUnit(v), 0)}°`).join(" / ")));
      // Today the mode in force; ahead the one chosen, vacation from the calendar, else presence decides (Auto).
      const mode = d.mode || (i === 0 ? s.mode : null);
      col.append(this._el("small", `sched-mode${mode ? "" : " auto"}`, mode ? this._t(`mode_${mode}`) : this._t("sched_mode_auto")));
      // Tomorrow's tariff (a Tempo colour…), tinted when it has expensive hours.
      const tariff = s.tariff_tomorrow;
      if (i === 1 && tariff?.state) {
        const st = this._hass?.states?.[tariff.entity_id];
        const label = (st && this._hass.formatEntityState?.(st)) || tariff.state;
        const pill = this._el("span", `sched-tariff${tariff.expensive ? " expensive" : ""}`, label);
        pill.title = this._t(tariff.expensive ? "sched_tariff_expensive" : "sched_tariff_cheap");
        col.append(pill);
      }
      wrap.append(col);
    }
    return wrap;
  }

  _renderScheduleForms(content, rows) {
    const edit = this._card(this._t("sched_edit"), "mdi:clock-edit-outline");
    const range = [
      grid([
        { name: "start", selector: time },
        { name: "end", selector: time },
      ]),
    ];
    const labels = { start: this._t("sched_from"), end: this._t("sched_to") };
    const block = (row, schema, data, onChange) => {
      const box = this._el("div", "sched-row");
      const head = this._el("div", "sched-head");
      const i = document.createElement("ha-icon");
      i.icon = row.icon;
      head.append(i, this._el("span", "sched-name", this._t(`sched_${row.key}`)));
      box.append(head, this._el("div", "help", this._t(`sched_${row.key}_help`)));
      box.append(
        this._form(schema, data, (value) => {
          onChange(value);
          this._renderSchedulePreview();
        }, (f) => labels[f.name] || this._t(`sched_${f.name}`))
      );
      edit.append(box);
    };
    const [quiet, night, morning, boost, displays] = ["quiet", "night", "morning", "boost", "displays"].map((key) => rows.find((r) => r.key === key));
    block(quiet, range, { start: quiet.start, end: quiet.end }, (v) => {
      for (const [key, value] of [["quiet_start", v.start], ["quiet_end", v.end]]) {
        if (isEmpty(value)) delete this._draft[key];
        else this._draft[key] = value;
      }
    });
    block(night, range, { start: night.start, end: night.end }, (v) =>
      this._setSection("control", { night_start: v.start || null, night_end: v.end || null })
    );
    block(morning, [{ name: "morning_end", selector: time }], { morning_end: morning.end }, (v) =>
      this._setSection("lighting", { morning_end: v.morning_end || null })
    );
    block(boost, range, { start: boost.start, end: boost.end }, (v) =>
      this._setSection("control", { start: v.start || null, end: v.end || null })
    );
    block(displays, range, displays.own, (v) =>
      this._setSection("control", { display_off: v.start || null, display_on: v.end || null })
    );
    content.append(edit);
  }

  /** The timeline follows the times being edited, without rebuilding the forms. */
  _renderSchedulePreview() {
    const shown = this.shadowRoot.querySelector(".timeline");
    if (shown) scReplace(shown, this._timeline(this._scheduleRows()));
  }

  _segment(from, to) {
    const seg = this._el("span", "tl-seg");
    seg.style.left = `${(from / 1440) * 100}%`;
    seg.style.width = `${((to - from) / 1440) * 100}%`;
    return seg;
  }
}
