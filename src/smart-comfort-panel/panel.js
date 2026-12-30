// ── Panel ──
import { ccWatchCars } from "./catalogue.js";
import { DOMAIN, ROOM_ICONS, SCORE_FACTOR } from "./constants.js";
import { intlLocale, stringsFor } from "./language.js";
import { OLD_TABS, TABS } from "./tabs.js";
import { clone, prune } from "./configuration.js";
import { loadHaForm } from "./form.js";
import { smartComfortPanelFold } from "./folded-top-bar.js";
import { SMART_COMFORT_CLIMATE_CSS } from "./climate-styles.js";
import { SCB_ICONS, SCB_TONES, scbBanner } from "./illustrated-header.js";
import { scPatch, scPatchBanner, scRefocus, scRemember, scReplace } from "./keep-drawn.js";
import { STYLE } from "./styles.js";
import { SMART_COMFORT_PHONE_CSS } from "./phone.js";
import { STRINGS } from "./i18n/strings.js";
import { fillFahrenheit, formInUnit, isFahrenheit, toFahrenheit } from "./units.js";

// Contrast (ha-* charter: soft-shadowed cards): the cards stand out from the page and their rows from the cards, in a
// light theme (deeper soft shadow, rows tinted from the text colour) as in a dark one (cards raised a step with a thin
// edge). An adopted stylesheet, so it survives every render and comes after the panel's own styles.
const HA_PANEL_CONTRAST_CSS = `:host { --ha-card-box-shadow:0 1px 3px rgba(31,35,40,.10), 0 12px 30px rgba(47,111,222,.16); --secondary-background-color:color-mix(in srgb, var(--primary-text-color, #1f2328) 7%, var(--card-background-color, #fff)); }
:host(.contrast-dark) { --card-background-color:color-mix(in srgb, #fff 12%, var(--primary-background-color, #111)); --ha-card-background:var(--card-background-color); --secondary-background-color:color-mix(in srgb, #fff 19%, var(--primary-background-color, #111)); --ha-card-box-shadow:inset 0 0 0 1px rgba(255,255,255,.08), 0 10px 26px rgba(0,0,0,.45); }`;

/** Applies the contrast stylesheet once the shadow root exists, and follows Home Assistant's dark mode. */
function haPanelContrast(el, hass) {
  el.classList?.toggle("contrast-dark", Boolean(hass?.themes?.darkMode));
  const root = el.shadowRoot;
  if (el._contrastSheet) return;
  if (!root) {
    // The shadow root comes with the first render: try again right after it
    setTimeout(() => el.shadowRoot && !el._contrastSheet && haPanelContrast(el, hass), 0);
    return;
  }
  try {
    const sheet = new CSSStyleSheet();
    sheet.replaceSync(HA_PANEL_CONTRAST_CSS);
    root.adoptedStyleSheets = [...root.adoptedStyleSheets, sheet];
    el._contrastSheet = sheet;
  } catch (_err) {
    // No constructable stylesheet (tests): the panel keeps its own styles
  }
}

/**
 * Smart Comfort — configuration panel.
 *
 * A plain web component (no build step) that Home Assistant loads in the sidebar. It reads and saves
 * the integration options over the WebSocket API (smart_comfort/config, smart_comfort/config/save),
 * follows the status (smart_comfort/subscribe) and renders the forms with Home Assistant's ha-form,
 * whose labels come from the integration's own translations (options flow strings).
 */

export class SmartComfortPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    // A car of the catalogue came, or could not: the same function every time, drawn again once
    this._carDrawn = () => this._tab === "climate_tab" && this._renderTab();
    ccWatchCars(this.shadowRoot, this._carDrawn);
    this._tab = "overview";
    this._config = null; // smart_comfort/config result
    this._draft = null; // options being edited
    this._status = undefined; // undefined: not received yet, null: not loaded
    this._labels = {};
    this._selector = {};
    this._forms = [];
    this._message = null;
    this._saving = false;
    this._expanded = new Set();
    this._expandedOutdoors = new Set();
    // Open sections ("room index:section", "alert:kind") and fields shown before they have a value.
    this._openSections = new Set();
    this._shown = new Set();
  }

  set hass(hass) {
    haPanelContrast(this, hass);
    const first = !this._hass;
    const dark = Boolean(this._hass?.themes?.darkMode);
    this._hass = hass;
    for (const form of this._forms) form.hass = hass;
    if (first) this._init();
    else if (dark !== Boolean(hass?.themes?.darkMode)) this._followTheme();
  }

  /** Drawn in English until its language file is in (scripts/i18n-split.mjs), then again in that language. */
  languageLoaded() {
    if (this._config !== null || this._error) this._render();
  }

  /** Switched between light and dark: the scenes follow. The tabs with a form keep it as it is, only their headers change. */
  _followTheme() {
    if (!this._config) return;
    if (["overview", "climate_tab"].includes(this._tab)) {
      this._renderTab();
      return;
    }
    if (this._tab === "settings") this._ilPaint(this.shadowRoot);
    this._renderHead();
    const night = Boolean(this._hass.themes?.darkMode);
    for (const banner of this.shadowRoot.querySelectorAll(".content .shbanner")) banner.classList.toggle("night", night);
  }

  get hass() {
    return this._hass;
  }

  /** /smart-comfort/<tab> opens that tab. */
  set route(route) {
    const path = (route?.path || "").split("/").filter(Boolean)[0];
    const tab = OLD_TABS[path] || path;
    if (TABS.includes(tab) && tab !== this._tab) {
      this._tab = tab;
      if (this._config !== null || this._error) this._render();
    }
  }

  set narrow(narrow) {
    this._narrow = narrow;
    if (this._menu) this._menu.narrow = narrow;
  }

  connectedCallback() {
    this._upgradeProperties();
    if (!this._fold && this.shadowRoot?.querySelector?.(".topbar")) this._attachFold();
    if (this._hass && !this._unsub) this._subscribe();
    this._watchConnection(true);
    // Back on the panel after a failed load: try again now.
    if (this._hass && this._failed) this._reload();
    // The popovers of the overview (device control, + N OK) close at a click elsewhere.
    this._closePopovers ??= (ev) => {
      const path = ev.composedPath();
      for (const menu of this.shadowRoot?.querySelectorAll?.("details.more[open]") || []) {
        if (path.includes(menu)) continue;
        menu.open = false;
        if (menu.classList.contains("ctl")) this._controlOpen = false;
      }
    };
    this.shadowRoot?.addEventListener?.("click", this._closePopovers, true);
    // The house of the Climate tab goes by the height of the window
    this._onHeight ??= () => this._tab === "climate_tab" && this._clFit?.();
    globalThis.addEventListener?.("resize", this._onHeight);
  }

  // Home Assistant creates the panel as soon as its file has run and sets narrow, route and hass right away. In the
  // release, the element is only defined once the page's language file is in (scripts/i18n-split.mjs): the values
  // set before land as plain properties on the not-yet-defined element and hide the setters, so the panel stayed
  // empty on its first opening. They are passed through the setters now (narrow and route before hass, which draws).
  _upgradeProperties() {
    for (const name of ["narrow", "route", "hass"]) {
      if (!Object.hasOwn(this, name)) continue;
      const value = this[name];
      delete this[name];
      this[name] = value;
    }
  }

  disconnectedCallback() {
    if (this._ovTimer) clearInterval(this._ovTimer);
    this._ovTimer = null;
    this.shadowRoot?.removeEventListener?.("click", this._closePopovers, true);
    globalThis.removeEventListener?.("resize", this._onHeight);
    this._controlOpen = false;
    this._watchConnection(false);
    this._fold?.detach();
    this._fold = null;
    clearTimeout(this._retryTimer);
    this._stopActivity();
    if (this._unsub) {
      this._unsub.then((unsub) => unsub()).catch(() => {});
      this._unsub = null;
    }
  }

  // The connection back (Home Assistant restarted, the app resumed): load again, the data may have changed meanwhile.
  _watchConnection(on) {
    const connection = this._hass?.connection;
    if (!connection?.addEventListener) return;
    // Unsaved edits are kept: only a failed load is redone then.
    this._onReady ||= () => {
      if (this._failed || !this._dirty) this._reload();
    };
    connection.removeEventListener("ready", this._onReady);
    if (on) connection.addEventListener("ready", this._onReady);
  }

  // A load that failed (Home Assistant still starting, the connection dropped) is tried again after 2 s, 5 s, 15 s,
  // then every 30 s while the panel is shown, instead of leaving it empty.
  _retry(failed) {
    clearTimeout(this._retryTimer);
    this._failed = failed;
    if (!failed) {
      this._retries = 0;
      return;
    }
    const delay = [2000, 5000, 15000, 30000][Math.min(this._retries || 0, 3)];
    this._retries = (this._retries || 0) + 1;
    this._retryTimer = setTimeout(() => {
      if (this.isConnected) this._reload();
    }, delay);
  }

  _reload() {
    this._load().then(() => this._subscribe());
  }

  // Strings.

  _t(key, values = {}) {
    let s = stringsFor(this._hass?.language)[key] ?? STRINGS.en[key] ?? key;
    if (isFahrenheit(this._hass)) s = fillFahrenheit(key, s, values, this._mark());
    for (const [k, v] of Object.entries(values)) s = s.replace(`{${k}}`, v);
    return s;
  }

  /** The decimal mark of the numbers shown. */
  _mark() {
    return (1.5).toLocaleString(intlLocale(this._hass)).charAt(1);
  }

  /** A temperature in °C as the number shown, in Home Assistant's unit; `difference`: a gap, not a temperature. */
  _inShownUnit(value, difference = false) {
    return typeof value === "number" && isFahrenheit(this._hass) ? toFahrenheit(value, difference) : value;
  }

  /** A temperature in °C in words, in Home Assistant's unit. */
  _degrees(value, digits = 1, difference = false) {
    return `${this._format(this._inShownUnit(value, difference), digits)} ${isFahrenheit(this._hass) ? "°F" : "°C"}`;
  }

  /** A label or a help of the settings, in Home Assistant's unit (the day types' list keeps °C: so do its values). */
  _inUnit(name, text) {
    return text && name !== "day_cutoffs" && isFahrenheit(this._hass) ? fillFahrenheit(name, text, {}, this._mark()) : text;
  }

  _label(step, name, section) {
    const base = `component.${DOMAIN}.options.step.${step}`;
    const r = this._labels || {};
    return this._inUnit(name, (section && r[`${base}.sections.${section}.data.${name}`]) || r[`${base}.data.${name}`] || name);
  }

  _helper(step, name, section) {
    const base = `component.${DOMAIN}.options.step.${step}`;
    const r = this._labels || {};
    return this._inUnit(name, (section && r[`${base}.sections.${section}.data_description.${name}`]) || r[`${base}.data_description.${name}`]);
  }

  /** A device target in words: "heat:eco:17" -> "Heating: eco · 17 °C", "cool:eco:27" -> "Cooling: eco · 27 °C",
   *  "dry" -> "Drying"; null when unknown. */
  _targetLabel(target) {
    const [prefix, mode, setpoint] = String(target || "").split(":");
    const set = (prefix === "heat" || prefix === "cool") && mode;
    const key = set ? `a_t_${prefix}_${mode}` : `a_t_${target}`;
    const text = this._t(key);
    if (text === key) return null;
    return set && setpoint ? `${text} · ${this._degrees(Number(setpoint))}` : text;
  }

  _kindName(kind) {
    return this._selector?.[`component.${DOMAIN}.selector.kind.options.${kind}`] || kind;
  }

  _options(selector, values) {
    return values.map((value) => ({
      value,
      label: this._selector?.[`component.${DOMAIN}.selector.${selector}.options.${value}`] || value,
    }));
  }

  // Data.

  async _init() {
    // The toolbar and tabs right away, whatever answers next.
    this._render();
    this._watchConnection(this.isConnected);
    const language = this._hass.language || "en";
    const get = (category) =>
      this._hass
        .callWS({ type: "frontend/get_translations", language, category, integration: [DOMAIN] })
        .then((r) => r?.resources || {})
        .catch(() => ({}));
    // ha-form (lazy-loaded by Home Assistant) only draws the settings forms: no waiting for it, they are drawn
    // again once it is there. Waiting held the whole panel empty until another page had loaded it.
    if (!customElements.get("ha-form")) {
      loadHaForm().catch(() => {});
      customElements.whenDefined("ha-form").then(() => {
        if (this._config) this._renderTab();
      });
    }
    // The settings are requested alongside the translations, not after them: labels fall back to the field
    // names until the translations are in, then the panel is drawn again.
    const translations = Promise.all([get("options"), get("selector")]).then(([labels, selector]) => {
      this._labels = labels;
      this._selector = selector;
      if (this._config) this._render();
    });
    await Promise.all([this._load().then(() => this._subscribe()), translations]);
  }

  async _load() {
    try {
      this._config = await this._hass.callWS({ type: `${DOMAIN}/config` });
      this._draft = clone(this._config.options);
      this._error = null;
      this._retry(false);
    } catch (err) {
      this._config = null;
      this._error = err.code === "not_found" ? this._t("not_setup") : err.message;
      // Not set up stays so; anything else (still starting, connection lost) is tried again.
      this._retry(err.code !== "not_found");
    }
    this._render();
  }

  _subscribe() {
    if (this._unsub || !this._hass) return;
    this._unsub = this._hass.connection.subscribeMessage(
      (msg) => {
        const first = !this._status;
        this._status = msg.status;
        // The options changed elsewhere (the file, the YAML, another window): load them, unless edits are pending.
        if (msg.revision && this._config && msg.revision !== this._config.revision && !this._dirty && !this._saving) {
          this._reload();
          return;
        }
        // The file changed without changing the options (a comment): the YAML tab reads it again.
        const file = this._config?.file;
        if (file && msg.file_mtime && msg.file_mtime !== file.mtime) {
          file.mtime = msg.file_mtime;
          if (this._tab === "yaml_tab") {
            this._renderTab();
            return;
          }
        }
        if (["overview", "climate_tab"].includes(this._tab)) this._refreshTab();
        else {
          this._renderHead();
          // Opened before the first status: drawn without it. Later on, its header alone (the forms are left alone).
          if (first && this._filledTab === this._tab && !["settings", "yaml_tab"].includes(this._tab)) this._renderTab();
          else this._refreshTabHeader();
          // The schedule's line shows today's night cooling, briefing and expensive hours: redrawn with each status.
          if (this._tab === "schedule") this._renderSchedulePreview();
        }
      },
      { type: `${DOMAIN}/subscribe` }
    );
    this._unsub.catch(() => {
      this._unsub = null;
    });
  }

  get _dirty() {
    if (!this._config) return false;
    return JSON.stringify(prune(this._draft)) !== JSON.stringify(prune(this._config.options));
  }

  async _save(force = false) {
    this._saving = true;
    this._message = null;
    this._renderToolbar();
    try {
      const result = await this._hass.callWS({
        type: `${DOMAIN}/config/save`,
        options: prune(this._draft),
        revision: this._config.revision,
        force,
      });
      if (result.conflict) {
        // Changed meanwhile (the file, the YAML, another window): both shown, the user chooses.
        this._conflict = { ...result.conflict, base: this._config.options };
        this._saving = false;
        this._render();
        return;
      }
      this._conflict = null;
      this._config.options = result.options;
      this._config.revision = result.revision;
      this._draft = clone(result.options);
      window.dispatchEvent(new CustomEvent("smart-comfort-header", { detail: { hide_header: result.options.hide_header || "off" } }));
      this._message = { type: "success", text: this._t("saved") };
      this._discovered = null;
    } catch (err) {
      this._message = { type: "error", text: err.message };
    }
    this._saving = false;
    this._render();
  }

  _discard() {
    this._draft = clone(this._config.options);
    this._discovered = null;
    this._message = null;
    this._render();
  }

  _changed() {
    this._renderToolbar();
  }

  // Rendering.

  /** The top bar folds on scroll into one bar with the tabs as icon pills (see smartComfortPanelFold). */
  _attachFold() {
    this._fold?.detach();
    this._fold = smartComfortPanelFold(this, {
      top: ".topbar",
      tabs: ".tabs",
      tab: ".tab",
      key: (b) => b.dataset.tab,
      icons: SCB_ICONS,
      badge: ".cnt",
      name: ".topbar .shtitle",
      sub: ".topbar .shsub",
      icon: ".topbar .shbadge",
      status: ".topbar .shpill",
      acts: ".topbar .hacts > *",
      accent: "#26a69a",
      menu: () => ({ hass: this._hass, narrow: this._narrow, show: true }),
    });
  }

  _render() {
    const root = this.shadowRoot;
    // The same tab again (saved, discarded, changed elsewhere): the page keeps its height while it is empty, or it would
    // scroll back to its top. Another tab opens at its top.
    const again = this._drawnTab === this._tab;
    this._drawnTab = this._tab;
    if (!again) this._ilCars = null;
    if (again && this.offsetHeight) this.style.minHeight = `${this.offsetHeight}px`;
    // The top bar is the living room across the page (as on the ENT ONE panel); the tabs under it. The unsaved
    // changes get a bar of their own under the content, sticky at the bottom so it stays in reach (as on System Hub).
    root.innerHTML = `<style>${STYLE}${SMART_COMFORT_CLIMATE_CSS}${SMART_COMFORT_PHONE_CSS}</style>
      <div class="topbar"></div>
      <div class="tabs"><span class="tabmenu"></span><div class="tablist" role="tablist"></div></div>
      <div class="content"></div>
      <div class="savebar" role="region" hidden></div>`;
    const menu = document.createElement("ha-menu-button");
    menu.hass = this._hass;
    menu.narrow = this._narrow;
    this._menu = menu;
    const tabs = root.querySelector(".tablist");
    for (const tab of TABS) {
      const b = document.createElement("button");
      b.className = `tab${tab === this._tab ? " active" : ""}`;
      b.dataset.tab = tab;
      b.setAttribute("role", "tab");
      b.textContent = this._t(tab);
      b.addEventListener("click", () => this._goTab(tab));
      tabs.append(b);
    }
    // With the settings there, the tab draws the top bar itself.
    if (!this._config) this._renderHead();
    this._renderToolbar();
    this._renderTab();
    this._attachFold();
    if (again && this.style) this.style.minHeight = "";
  }

  /** Whether the panel's top bar is hidden for this user: the dashboards' "Hide the top bar" option applies here too. */
  _bare() {
    const mode = this._config?.options?.hide_header || "off";
    return mode === "everyone" || (mode === "non_admins" && this._hass?.user?.is_admin === false);
  }

  /**
   * The top bar: Smart Comfort, the points to watch as a pill, the comfort score, the outdoor temperature and the
   * quiet night under it, the living room picturing the worst state with the open tab's own piece in front; Notify now and the integration as round buttons.
   * Hidden (option): the tabs alone, the menu button in front of them. The menu button is kept across redraws.
   */
  _renderHead() {
    const root = this.shadowRoot;
    const bar = root?.querySelector?.(".topbar");
    if (!bar) return;
    const bare = this._bare();
    this.toggleAttribute("bare", bare);
    this._phone?.();
    const menu = this._menu;
    if (bare) {
      bar.replaceChildren();
      if (menu) root.querySelector(".tabmenu")?.append(menu);
    } else {
      const banner = scbBanner(this);
      // The buttons the bar shows, in words: with the same ones, the banner in place is kept
      const acting = JSON.stringify([this._config?.file?.name, !!this._config?.yaml, !!this._reloadingYaml, !!this._status, this._hass?.language]);
      const shown = this._headBanner;
      if (shown?.isConnected && this._headActs === acting) {
        scPatchBanner(shown, banner);
        this._renderAlertsCount();
        return;
      }
      this._headBanner = banner;
      this._headActs = acting;
      const slot = banner.querySelector(".shhead");
      const hmenu = this._el("span", "hmenu");
      if (menu) hmenu.append(menu);
      slot?.prepend(hmenu);
      const acts = this._el("div", "hacts");
      // YAML or a configuration file: a badge instead of a banner on every tab; a click reloads it.
      if (this._config?.file || this._config?.yaml) {
        const badge = this._el("button", "ybadge", this._reloadingYaml ? "…" : this._t("yaml_badge"));
        badge.type = "button";
        badge.title = this._config.file ? this._t("yaml_file", { file: this._config.file.name }) : this._t("yaml");
        badge.addEventListener("click", () => this._reloadYaml());
        acts.append(badge);
      }
      if (this._status) {
        const notify = this._iconButton("mdi:bell-ring-outline", this._t("notify_now"), () => this._service("notify_now"));
        acts.append(notify);
      }
      const cog = document.createElement("a");
      cog.href = `/config/integrations/integration/${DOMAIN}`;
      cog.className = "icon-btn";
      cog.title = this._t("settings");
      cog.setAttribute("aria-label", this._t("settings"));
      const ci = document.createElement("ha-icon");
      ci.icon = "mdi:cog";
      cog.append(ci);
      acts.append(cog);
      banner.append(acts);
      bar.replaceChildren(banner);
    }
    this._renderAlertsCount();
  }

  /** The active alerts on the Alerts tab, like the sidebar badge. */
  _renderAlertsCount() {
    const root = this.shadowRoot;
    const points = this._status ? this._comfort(this._status).points : 0;
    const alertsTab = root.querySelector('.tab[data-tab="alerts"]');
    const html = `${this._t("alerts").replace(/[&<>"]/g, (ch) => `&#${ch.charCodeAt(0)};`)}${points ? `<span class="cnt">${points}</span>` : ""}`;
    if (!alertsTab || alertsTab.dataset.html === html) return;
    alertsTab.innerHTML = html;
    alertsTab.dataset.html = html;
  }

  _renderToolbar() {
    const actions = this.shadowRoot.querySelector(".savebar");
    if (!actions) return;
    actions.innerHTML = "";
    actions.hidden = !this._dirty;
    actions.setAttribute("aria-label", this._t("unsaved"));
    if (this._dirty) {
      const note = document.createElement("span");
      note.className = "dirty";
      note.textContent = this._t("unsaved");
      actions.append(note, this._button(this._t("discard"), () => this._discard()));
      const save = this._button(this._saving ? this._t("saving") : this._t("save"), () => this._save(), "primary");
      save.disabled = this._saving;
      actions.append(save);
    }
  }

  _button(label, onClick, kind = "") {
    const b = document.createElement("button");
    b.className = `btn ${kind}`;
    b.textContent = label;
    b.addEventListener("click", onClick);
    return b;
  }

  _iconButton(icon, label, onClick) {
    const b = document.createElement("button");
    b.className = "icon-btn";
    b.title = label;
    b.setAttribute("aria-label", label);
    const i = document.createElement("ha-icon");
    i.icon = icon;
    b.append(i);
    b.addEventListener("click", onClick);
    return b;
  }

  _el(tag, cls, content) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (content !== undefined) e.textContent = content;
    return e;
  }

  /** Readings as small tiles: [label key, value, unit, digits] each, only those with a number. */
  _kpis(items) {
    const kpis = this._el("div", "od-kpis");
    for (const [key, value, unit, digits] of items) {
      if (typeof value !== "number") continue;
      const k = this._el("div", "act-kpi");
      k.dataset.key = key;
      k.append(this._el("b", "", unit === " °C" ? this._degrees(value, digits) : `${this._format(value, digits)}${unit}`), this._el("small", "", this._t(key)));
      kpis.append(k);
    }
    return kpis;
  }

  /** The header card of a tab: its icon, its name and state (`pill`, in its `tone`) and what it is for (`help`, a text or
   *  an element); its controls or figures at the right, under them on a narrow screen; then `below`, at full width. */
  _tabHeader(tab, { tone = "idle", pill = "", help = "", actions = [], below = [] } = {}) {
    const card = this._el("div", `card tabhead${this._hass?.themes?.darkMode ? " night" : ""}`);
    card.style?.setProperty?.("--tone", SCB_TONES[tone] || SCB_TONES.idle);
    const row = this._el("div", "th-row");
    const badge = this._el("span", "shbadge");
    badge.append(this._iconOf(SCB_ICONS[tab]));
    const main = this._el("div", "th-main");
    const title = this._el("div", "shtrow");
    title.append(this._el("span", "shtitle", this._t(tab)));
    if (pill) title.append(this._el("span", "shpill", pill));
    main.append(title);
    if (help) main.append(typeof help === "string" ? this._el("div", "th-help", help) : help);
    row.append(badge, main, ...actions);
    card.append(row, ...below);
    return card;
  }

  _card(title, icon) {
    const card = this._el("div", "card");
    if (title) {
      const h = this._el("div", "card-header");
      if (icon) {
        const i = document.createElement("ha-icon");
        i.icon = icon;
        h.append(i);
      }
      h.append(this._el("span", "", title));
      card.append(h);
    }
    return card;
  }

  _form(schema, data, onChange, label, helper) {
    [schema, data, onChange] = formInUnit(this._hass, schema, data, onChange);
    const form = document.createElement("ha-form");
    form.hass = this._hass;
    form.schema = schema;
    form.data = data;
    form.computeLabel = label;
    if (helper) form.computeHelper = helper;
    form.addEventListener("value-changed", (ev) => {
      ev.stopPropagation();
      const value = ev.detail.value;
      form.data = value;
      onChange(value);
      this._changed();
    });
    this._forms.push(form);
    return form;
  }

  _renderTab() {
    const content = this.shadowRoot.querySelector(".content");
    if (!content) return;
    // The top bar first: it measures the page, which must not be empty then (it would scroll back to its top).
    if (this._config) this._renderHead();
    // What is redrawn keeps the keyboard's focus and its sideways scroll (the elements that name themselves in data-focus).
    const focused = this.shadowRoot.activeElement?.dataset?.focus;
    const aside = content.querySelector?.(".clim-scroll")?.scrollLeft;
    // The same tab again: the page keeps its height while it is empty or half drawn (the house is measured then), or it
    // would scroll up.
    const tall = this._filledTab === this._tab && content.style && content.offsetHeight;
    this._filledTab = this._tab;
    if (tall) content.style.minHeight = `${tall}px`;
    content.innerHTML = "";
    this._fillTab(content);
    if (["overview", "climate_tab"].includes(this._tab)) scRemember(content);
    if (focused) scRefocus(this.shadowRoot, [...content.querySelectorAll("[data-focus]")].find((el) => el.dataset.focus === focused));
    if (aside) content.querySelector(".clim-scroll")?.scrollTo(aside, 0);
    if (tall) content.style.minHeight = "";
  }

  /** The tab shown, drawn again for a new status: only the blocks that show something else are replaced. */
  _refreshTab() {
    const content = this.shadowRoot.querySelector(".content");
    if (!content?.childElementCount || this._filledTab !== this._tab) {
      this._renderTab();
      return;
    }
    this._renderHead();
    const next = this._el("div");
    this._fillTab(next);
    scPatch(this.shadowRoot, content, next);
    if (this._tab === "climate_tab") this._clSettle(content);
  }

  /** The header of the tab shown, brought up to date with a new status. */
  _refreshTabHeader() {
    const now = this.shadowRoot.querySelector(".content > .tabhead");
    const next = { rooms: () => this._roomsHeader(), outdoors: () => this._outdoorsHeader(), alerts: () => this._alertsHeader(), schedule: () => this._scheduleHeader() }[this._tab];
    if (now && next && this._config) scReplace(now, next());
  }

  /** The tab's blocks, appended to `content`. */
  _fillTab(content) {
    this._forms = [];
    this._activityList = null;
    if (this._message) {
      content.append(this._el("div", `banner ${this._message.type}`, this._message.text));
    }
    if (!this._config) {
      // Loading: a quiet "…"; a failed load (not "not set up"): its error and Retry, tried again on its own meanwhile.
      const banner = this._el("div", this._error ? "banner error" : "banner", this._error || "…");
      if (this._error && this._failed) {
        const retry = this._el("button", "retry", this._t("retry"));
        retry.addEventListener("click", () => this._reload());
        banner.append(" ", retry);
      }
      content.append(banner);
      return;
    }
    const render = {
      overview: () => this._renderOverview(content),
      climate_tab: () => this._renderClimate(content),
      rooms: () => this._renderRooms(content),
      outdoors: () => this._renderOutdoors(content),
      alerts: () => this._renderAlerts(content),
      schedule: () => this._renderSchedule(content),
      settings: () => this._renderSettings(content),
      yaml_tab: () => this._renderYaml(content),
      activity: () => this._renderActivity(content),
    }[this._tab];
    // The card of the blocks that open the tab (summary tiles, discover), left out without any. Activity, Rooms, Outdoors,
    // Alerts and Schedule open with a header of their own (_tabHeader); the top bar is the header of the other tabs.
    const top = this._el("div", "card shtop");
    content.append(top);
    if (this._conflict) content.append(this._conflictCard());
    // Settings shows the file in its Source card.
    // The YAML banner on the YAML tab only (the top bar's badge stands for it elsewhere), and while a reload says so.
    const banner = (this._config.file || this._config.yaml) && this._yamlNote;
    if (banner) content.append(this._yamlBanner());
    render();
    const body = this._el("div", "shbody");
    while (top.nextElementSibling?.matches(".banner.info, .summary, .discover, .start")) body.append(top.nextElementSibling);
    if (body.childElementCount) top.append(body);
    if (!top.childElementCount) top.remove();
  }

  _format(value, digits = 1) {
    if (typeof value !== "number") return "–";
    return value.toLocaleString(intlLocale(this._hass), { maximumFractionDigits: digits, minimumFractionDigits: 0 });
  }

  _service(service, data = {}) {
    return this._hass.callService(DOMAIN, service, data);
  }

  _goTab(tab) {
    this._tab = tab;
    const base = (this.panel?.url_path || "smart-comfort").replace(/^\//, "");
    history.replaceState(history.state, "", `/${base}${tab === "overview" ? "" : `/${tab}`}`);
    this._render();
  }

  /** A room's comfort score, unrounded: 100 less what is short of an alert (score_penalty), then each of its alerts
   *  under way keeps a share of it by its severity (SCORE_FACTOR), like comfort_score in sensor.py. `skip`: alerts left
   *  out, and `gap: false` leaves out what is short of an alert — the score once they are over. */
  _roomScore(s, r, skip = null, gap = true) {
    let score = 100 - (gap ? Number(r.score_penalty) || 0 : 0);
    for (const a of s.alerts || []) {
      if (a.room === r.room_id && !skip?.has(a)) score *= SCORE_FACTOR[a.severity] ?? SCORE_FACTOR.info;
    }
    return Math.max(0, score);
  }

  /** The home's comfort score, unrounded: half the mean of its living spaces' scores, half its worst one (100 without
   *  any). It does not depend on how many rooms the home has, and a room in a bad way is not lost among the rooms that
   *  are fine. Annex rooms (cellar, garage…) stay out of it. */
  _homeScore(s, skip = null, gap = true) {
    const scores = (s.rooms || []).filter((r) => !r.is_annex).map((r) => this._roomScore(s, r, skip, gap));
    if (!scores.length) return 100;
    return (scores.reduce((sum, x) => sum + x, 0) / scores.length + Math.min(...scores)) / 2;
  }

  /** The comfort score shown in the overview hero (half the living spaces' mean, half the worst, _homeScore), the tone from
   *  the worst alert, the active alerts grouped by kind, and how many rooms have nothing active. Annex rooms stay out
   *  of it, so a cold cellar never pulls the home down. */
  _comfort(s) {
    const annex = new Set((s.rooms || []).filter((r) => r.is_annex).map((r) => r.room_id));
    const rooms = (s.rooms || []).filter((r) => !r.is_annex);
    const alerts = (s.alerts || []).filter((a) => !annex.has(a.room));
    const points = alerts.length;
    const score = Math.round(this._homeScore(s));
    const tone = !points ? "good" : alerts.some((a) => a.severity === "critical") ? "bad" : "warn";
    const byKind = {};
    for (const a of alerts) byKind[a.kind] = (byKind[a.kind] || 0) + 1;
    const okRooms = rooms.filter((r) => !(r.alerts || []).length).length;
    return { score, tone, points, byKind, okRooms };
  }

  // Notifications (general options).

  // Shared form helpers.

  _advanced(schema) {
    return { type: "expandable", name: "", flatten: true, title: this._t("advanced"), icon: "mdi:tune-variant", schema };
  }

  async _discover() {
    this._discovering = true;
    this._renderTab();
    try {
      const result = await this._hass.callWS({ type: `${DOMAIN}/discover`, options: prune(this._draft) });
      const r = result.report;
      this._draft = result.options;
      // Marked in the list (collapsed, with a summary of what was found) until saved.
      this._discovered = {
        added: new Set(r.added),
        updated: new Set(r.updated),
        outdoorsAdded: new Set(r.outdoors_added),
        outdoorsUpdated: new Set(r.outdoors_updated),
      };
      const outdoors = r.outdoors_added.length + r.outdoors_updated.length;
      const sensors = r.outdoor.length + r.outdoor_noise.length + r.outdoor_air.length;
      this._message =
        r.added.length || r.updated.length || outdoors || sensors
          ? {
              type: "info",
              text: this._t("discover_result", {
                added: r.added.length,
                updated: r.updated.length,
                outdoors,
                outdoor: sensors ? this._t("discover_outdoor") : "",
              }),
            }
          : { type: "info", text: this._t("discover_none") };
    } catch (err) {
      this._message = { type: "error", text: err.message };
    }
    this._discovering = false;
    this._renderToolbar();
    this._renderTab();
  }

  /** The icon of a room or outdoor place: its area's, else one guessed from its name. */
  _roomIcon(item, outdoor = false) {
    const area = item?.area ? this._hass.areas?.[item.area] : undefined;
    if (area?.icon) return area.icon;
    const name = (item?.name || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();
    const found = ROOM_ICONS.find(([words]) => words.some((w) => name.includes(w)));
    return found ? found[1] : outdoor ? "mdi:tree-outline" : "mdi:home-outline";
  }

  _iconOf(icon) {
    const i = document.createElement("ha-icon");
    i.className = "room-icon";
    i.icon = icon;
    return i;
  }

  /** Icons with how many of each, and a badge after a discovery (an outdoor place has its own wording). */
  _summary(entries, added, updated, outdoor = false) {
    const box = this._el("div", "room-summary");
    const count = (v) => (Array.isArray(v) ? v.length : v ? 1 : 0);
    for (const [icon, value] of entries) {
      const n = count(value);
      if (!n) continue;
      const chip = this._el("span", "summary-item");
      const i = document.createElement("ha-icon");
      i.icon = icon;
      chip.append(i);
      if (n > 1) chip.append(document.createTextNode(String(n)));
      box.append(chip);
    }
    const suffix = outdoor ? "_outdoor" : "";
    if (added) box.append(this._el("span", "badge new", this._t(`discovered_new${suffix}`)));
    else if (updated) box.append(this._el("span", "badge new", this._t(`discovered_updated${suffix}`)));
    return box;
  }
}
