// ── Activity tab ──
// The Activity tab: what Smart Comfort did and why, day by day, live, with its filters. Methods of
// SmartComfortPanel, copied onto its prototype at registration.
import { intlLocale } from "./language.js";
import { ACTIVITY_GROUPS, ACTIVITY_ICONS, ACTIVITY_MAX, inActivityGroup } from "./tabs.js";

export class SmartComfortPanelActivity {

  /** Everything Smart Comfort did and why, live, by day, with filters: drawn by the panel, not by a card. */
  _renderActivity(content) {
    const figures = this._el("div", "act-kpis");
    content.append(this._tabHeader("activity", { tone: "info", help: this._t("activity_help"), actions: [figures] }));
    this._activityFigures = figures;
    const card = this._el("div", "card activity");
    const tools = this._el("div", "act-tools");
    const chips = this._el("div", "seg");
    chips.setAttribute("role", "radiogroup");
    for (const group of ["all", ...Object.keys(ACTIVITY_GROUPS)]) {
      const chip = this._el("button", "", this._t(group === "all" ? "a_all" : `a_group_${group}`));
      chip.type = "button";
      chip.setAttribute("role", "radio");
      chip.setAttribute("aria-checked", String(group === (this._activityGroup || "all")));
      chip.addEventListener("click", () => {
        this._activityGroup = group;
        chips.querySelectorAll("button").forEach((b) => {
          b.setAttribute("aria-checked", String(b === chip));
        });
        this._drawActivity();
      });
      chips.append(chip);
    }
    const rooms = [...new Set((this._config?.options?.rooms || []).map((r) => r.name).filter(Boolean))];
    const select = this._el("select", "act-room");
    select.setAttribute("aria-label", this._t("rooms"));
    for (const [value, label] of [["", this._t("a_all_rooms")], ...rooms.map((r) => [r, r])]) {
      const option = this._el("option", "", label);
      option.value = value;
      option.selected = value === (this._activityRoom || "");
      select.append(option);
    }
    select.addEventListener("change", () => {
      this._activityRoom = select.value;
      this._drawActivity();
    });
    tools.append(chips, select);
    const list = this._el("div", "act-list");
    list.addEventListener("click", (ev) => {
      const row = ev.target.closest?.("[data-entity]");
      if (row) this._moreInfo(row.dataset.entity);
    });
    list.addEventListener("keydown", (ev) => {
      const row = ev.target.closest?.("[data-entity]");
      if (!row || (ev.key !== "Enter" && ev.key !== " ")) return;
      ev.preventDefault();
      this._moreInfo(row.dataset.entity);
    });
    card.append(tools, list);
    // The list, and beside it the devices that acted the most today (one column on a narrow screen, or without any).
    const grid = this._el("div", "actb");
    const side = this._el("div", "actb-side");
    grid.append(card, side);
    content.append(grid);
    this._activitySide = side;
    this._activityList = list;
    this._drawActivity();
    this._startActivity();
  }

  _moreInfo(entityId) {
    this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true }));
  }

  /** The live activity, from its first opening while the panel is shown: the last lines, then each new one. */
  async _startActivity() {
    if (this._activitySub || !this._hass?.connection) return;
    const sub = {};
    this._activitySub = sub;
    try {
      const unsub = await this._hass.connection.subscribeMessage(
        (msg) => {
          if (this._activitySub !== sub) return;
          if (msg.entries) this._activityEntries = msg.entries;
          if (msg.added) this._activityEntries = [...[...msg.added].reverse(), ...(this._activityEntries || [])].slice(0, ACTIVITY_MAX);
          this._drawActivity();
        },
        { type: "smart_comfort/activity", limit: ACTIVITY_MAX }
      );
      if (this._activitySub === sub) sub.unsub = unsub;
      else unsub();
    } catch (_err) {
      if (this._activitySub !== sub) return;
      this._activitySub = null;
      this._activityEntries = null;
      this._activityFailed = true;
      this._drawActivity();
    }
  }

  _stopActivity() {
    this._activitySub?.unsub?.();
    this._activitySub = null;
  }

  /** "Today", "Yesterday", else the date. */
  _activityDay(date) {
    const today = new Date();
    const yesterday = new Date(today.getFullYear(), today.getMonth(), today.getDate() - 1);
    if (date.toDateString() === today.toDateString()) return this._t("a_today");
    if (date.toDateString() === yesterday.toDateString()) return this._t("a_yesterday");
    return date.toLocaleDateString(intlLocale(this._hass), { weekday: "long", day: "numeric", month: "long" });
  }

  /** What happened, in a few words, with its icon and the notification text. */
  _activityText(entry) {
    const data = entry.data || {};
    const pct = data.brightness_pct ?? data.value;
    const target = (t) => {
      const label = this._targetLabel(t);
      if (label !== null) return label;
      if (t === "presence") return this._t("a_presence_on");
      if (t === "display_off" || t === "display_on") return this._t(`a_${t}`);
      return `${this._t("a_lighting")} · ${t}`;
    };
    let icon = ACTIVITY_ICONS[entry.kind] || "mdi:information-outline";
    let text;
    if (entry.kind === "device") {
      text = target(entry.target);
      icon = String(entry.target || "").startsWith("heat:")
        ? "mdi:radiator"
        : ["dry", "dry_night", "off_night", "shower"].includes(entry.target)
          ? "mdi:air-humidifier"
          : { climate: "mdi:air-conditioner", fan: "mdi:fan", humidifier: "mdi:air-humidifier", cover: "mdi:window-shutter" }[String(entry.entity_id).split(".")[0]] || icon;
      const setting = data.preset_mode ?? data.option ?? data.fan_mode;
      if (setting) text += ` · ${setting}`;
      // A cover: its position, and the outdoor temperature it closed at.
      if (data.position !== undefined) text += ` · ${data.position} %`;
      if (typeof entry.info?.outdoor === "number") text += ` · ${this._t("a_outdoors", { t: entry.info.outdoor })}`;
    } else if (entry.kind === "lighting" || entry.kind === "presence_on") {
      text = this._t(`a_${entry.kind}`) + (pct === undefined ? "" : ` · ${pct} %`);
    } else if (entry.kind === "display") {
      text = this._t(entry.target === "display_on" ? "a_display_on" : "a_display_off");
      if (entry.target === "display_on") icon = "mdi:led-on";
    } else if (entry.kind === "notified") {
      return { icon, text: entry.title || this._t("a_notified"), detail: entry.message };
    } else if (entry.kind === "manual") {
      const until = entry.until && new Date(entry.until).toLocaleTimeString(intlLocale(this._hass), { hour: "2-digit", minute: "2-digit" });
      text = until ? this._t("a_manual_until", { time: until }) : this._t("a_manual");
    } else if (entry.kind === "failed") {
      // Sent, but never shown by the device after confirm_tries tries; else a command that could not be sent.
      text = this._t(entry.unconfirmed ? "a_unconfirmed" : "a_failed") + (entry.target ? ` · ${target(entry.target)}` : "");
    } else {
      text = this._t(`a_${entry.kind}`);
    }
    // The simulation mode: decided, never sent.
    if (entry.simulated) text = `${text} · ${this._t("simulated")}`;
    return { icon, text };
  }

  _drawActivity() {
    const list = this._activityList;
    if (!list) return;
    list.innerHTML = "";
    if (!this._activityEntries) {
      list.append(this._el("div", "act-empty", this._activityFailed ? this._t("a_not_loaded") : "…"));
      return;
    }
    const group = this._activityGroup || "all";
    this._drawActivityFigures();
    const entries = this._activityEntries.filter((e) => inActivityGroup(e, group) && (!this._activityRoom || e.room === this._activityRoom));
    if (!entries.length) {
      list.append(this._el("div", "act-empty", this._t("a_empty")));
      return;
    }
    let day = null;
    let block = null;
    const perDay = new Map();
    for (const entry of entries) {
      const key = this._activityDay(new Date(entry.at));
      const n = perDay.get(key) || { actions: 0, notifications: 0 };
      if (entry.kind === "notified") n.notifications += 1;
      else if (!["cleared", "manual"].includes(entry.kind)) n.actions += 1;
      perDay.set(key, n);
    }
    for (const entry of entries) {
      const date = new Date(entry.at);
      const thisDay = this._activityDay(date);
      if (thisDay !== day) {
        day = thisDay;
        block = this._el("div", "act-day");
        const head = this._el("div", "act-date", thisDay);
        head.append(this._el("span", "act-counts", ` · ${this._t("a_day_counts", perDay.get(thisDay))}`));
        block.append(head);
        list.append(block);
      }
      const { icon, text, detail } = this._activityText(entry);
      const row = this._el("div", `act-row k-${entry.kind}${entry.severity ? ` ${entry.severity}` : ""}`);
      const badge = this._el("span", "act-icon");
      const i = document.createElement("ha-icon");
      i.icon = icon;
      badge.append(i);
      const main = this._el("div", "act-main");
      const who = entry.entity_id ? this._hass?.states?.[entry.entity_id]?.attributes?.friendly_name || entry.entity_id : "";
      main.append(this._el("div", "act-what", who ? `${who} — ${text}` : text));
      if (detail) main.append(this._el("div", "act-detail", detail));
      if (entry.room) main.append(this._el("div", "act-room-name", entry.room));
      const time = this._el("time", "act-time", date.toLocaleTimeString(intlLocale(this._hass), { hour: "2-digit", minute: "2-digit" }));
      row.append(badge, main, time);
      if (entry.entity_id) {
        row.dataset.entity = entry.entity_id;
        row.tabIndex = 0;
        row.setAttribute("role", "button");
      }
      block.append(row);
    }
  }

  /** Today's figures in the header (actions, notifications, changes by hand, simulated), and the devices that acted the
   *  most today beside the list. */
  _drawActivityFigures() {
    const side = this._activitySide;
    const kpis = this._activityFigures;
    if (!side || !kpis) return;
    side.innerHTML = "";
    kpis.innerHTML = "";
    const today = new Date().toDateString();
    const mine = (this._activityEntries || []).filter((e) => new Date(e.at).toDateString() === today);
    for (const [key, n] of [
      ["a_fig_actions", mine.filter((e) => !["notified", "cleared", "manual"].includes(e.kind)).length],
      ["a_fig_notifications", mine.filter((e) => e.kind === "notified").length],
      ["a_fig_manual", mine.filter((e) => e.kind === "manual").length],
      ["a_fig_simulated", mine.filter((e) => e.simulated).length],
    ]) {
      const k = this._el("div", "act-kpi");
      k.append(this._el("b", "", String(n)), this._el("small", "", this._t(key)));
      kpis.append(k);
    }
    kpis.title = this._t("a_today");
    const counts = new Map();
    for (const e of mine) if (e.entity_id && ["device", "lighting", "display"].includes(e.kind)) counts.set(e.entity_id, (counts.get(e.entity_id) || 0) + 1);
    if (!counts.size) return;
    const top = this._card(this._t("a_by_device"), "mdi:format-list-numbered");
    const list = this._el("div", "act-top");
    for (const [entityId, n] of [...counts].sort((a, b) => b[1] - a[1]).slice(0, 6)) {
      const name = this._hass?.states?.[entityId]?.attributes?.friendly_name || entityId;
      list.append(this._el("span", "", name), this._el("b", "", String(n)));
    }
    top.append(list);
    side.append(top);
  }
}
