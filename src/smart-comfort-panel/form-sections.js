// ── Form sections ──
// The form sections the tabs are made of (a title, a form, chips to add an item), shared by the tabs. Methods of
// SmartComfortPanel, copied onto its prototype at registration.
import { DOMAIN } from "./constants.js";
import { diff, merged } from "./configuration.js";
import { schemaKeys } from "./form.js";
import { formInUnit } from "./units.js";

export class SmartComfortPanelSections {

  _sectionTitle(step, section) {
    return this._labels?.[`component.${DOMAIN}.options.step.${step}.sections.${section}.name`] || section;
  }

  /** A card as in House Rules' settings: a tinted round icon and a bold title. */
  _hcard(title, icon) {
    const card = this._el("div", "card hcard");
    const head = this._el("div", "hhead");
    const badge = this._el("span", "hicon");
    const i = document.createElement("ha-icon");
    i.icon = icon;
    badge.append(i);
    head.append(badge, this._el("div", "httl", title));
    card.append(head);
    return card;
  }

  /** One setting on a row: its label and help on the left, its control on the right. */
  _settingRow(label, help, control) {
    const row = this._el("div", "srow");
    const text = this._el("div", "stext");
    text.append(this._el("div", "sname", label));
    if (help) text.append(this._el("div", "shelp", help));
    const ctl = this._el("div", "sctl");
    ctl.append(control);
    row.append(text, ctl);
    return row;
  }

  /** A schema as rows, as in House Rules' settings: each field a row with its selector, the fields of a grid one row
   *  each; an expandable a folded group of rows, its values under its name unless `flatten` (as in ha-form). */
  _rows(schema, data, onChange, label, helper) {
    [schema, data, onChange] = formInUnit(this._hass, schema, data, onChange);
    const box = this._el("div", "srows");
    const scope = schemaKeys(schema)[0] || "";
    let state = JSON.parse(JSON.stringify(data || {}));
    const read = (path, name) => path.reduce((o, key) => o?.[key], state)?.[name];
    const write = (path, name, value) => {
      state = JSON.parse(JSON.stringify(state));
      let o = state;
      for (const key of path) o = o[key] = { ...(o[key] || {}) };
      if (value === undefined) delete o[name];
      else o[name] = value;
      onChange(state);
      this._changed();
    };
    this._openGroups ||= new Set();
    const rowsOf = (fields, path, parent) => {
      for (const f of fields) {
        if (f.type === "grid") {
          rowsOf(f.schema, path, parent);
        } else if (f.type === "expandable") {
          const title = label(f);
          // Kept open across redraws, by its card and its place in it ("Advanced" is in more than one card).
          const key = `${scope}/${[...path, f.name].join(".")}/${title}`;
          const group = document.createElement("details");
          group.className = "sgroup";
          group.open = this._openGroups.has(key);
          group.addEventListener("toggle", () => (group.open ? this._openGroups.add(key) : this._openGroups.delete(key)));
          const summary = document.createElement("summary");
          if (f.icon) {
            const i = document.createElement("ha-icon");
            i.icon = f.icon;
            summary.append(i);
          }
          summary.append(this._el("span", "", title));
          const inner = this._el("div", "sgroup-body");
          rowsOf(f.schema, f.flatten || !f.name ? path : [...path, f.name], inner);
          group.append(summary, inner);
          parent.append(group);
        } else {
          const selector = document.createElement("ha-selector");
          selector.hass = this._hass;
          selector.selector = f.selector;
          selector.value = read(path, f.name);
          selector.required = false;
          // Its label inside the field too (as in Home Assistant's forms): what names it to a screen reader.
          // A switch keeps none: its formfield would print it a second time on the row.
          if (f.selector?.boolean) selector.setAttribute("aria-label", label(f));
          else selector.label = label(f);
          selector.addEventListener("value-changed", (ev) => {
            ev.stopPropagation();
            selector.value = ev.detail.value;
            write(path, f.name, ev.detail.value);
          });
          this._forms.push(selector);
          parent.append(this._settingRow(label(f), helper?.(f), selector));
        }
      }
    };
    rowsOf(schema, [], box);
    return box;
  }

  /** A section of the options (control, lighting) as rows: redrawn when its schema depends on a value that changed
   *  (the lighting's warmth). */
  _sectionForm(section, schemaFor, label, helper) {
    const holder = this._el("div", "srows-holder");
    const draw = (data) => {
      const schema = schemaFor(data);
      const keys = schemaKeys(schema).join();
      holder.replaceChildren(
        this._rows(
          schema,
          data,
          (value) => {
            this._setSection(section, value);
            if (schemaKeys(schemaFor(value)).join() !== keys) draw(value);
          },
          label,
          helper
        )
      );
    };
    draw(merged(this._config.defaults[section], this._draft[section] || {}));
    return holder;
  }

  /** A form of top-level options: only what differs from the defaults is stored. `rows`: as rows (_rows). */
  _topForm(schema, rows = false) {
    const defaults = this._config.defaults.general;
    const keys = schemaKeys(schema);
    const own = Object.fromEntries(keys.filter((k) => k in this._draft).map((k) => [k, this._draft[k]]));
    const data = merged(defaults, own);
    // A field that takes several entities may hold a single one (an older option): shown as a list.
    for (const f of this._flatFields(schema)) {
      if (f.selector?.entity?.multiple && typeof data[f.name] === "string") data[f.name] = [data[f.name]];
    }
    return (rows ? this._rows : this._form).call(
      this,
      schema,
      data,
      (value) => {
        const changed = diff(Object.fromEntries(keys.map((k) => [k, value[k]])), defaults);
        for (const key of keys) delete this._draft[key];
        Object.assign(this._draft, changed);
      },
      (f) => (f.type === "expandable" ? f.title : this._label("general", f.name)),
      (f) => this._helper("general", f.name)
    );
  }

  /** Writes values into a section of the options (control, lighting), keeping only what differs from its defaults. */
  _setSection(section, values) {
    const defaults = this._config.defaults[section];
    const changed = diff({ ...merged(defaults, this._draft[section] || {}), ...values }, defaults);
    if (Object.keys(changed).length) this._draft[section] = changed;
    else delete this._draft[section];
  }



  /** A row that opens and closes its content (sections of a room, alert kinds). */
  _section(parent, key, icon, title, summary, build) {
    const open = this._openSections.has(key);
    const wrap = this._el("div", `section${open ? " open" : ""}`);
    const head = this._el("button", "section-head");
    head.setAttribute("aria-expanded", String(open));
    const i = document.createElement("ha-icon");
    i.icon = icon;
    const chevron = document.createElement("ha-icon");
    chevron.className = "chevron";
    chevron.icon = open ? "mdi:chevron-up" : "mdi:chevron-down";
    // A summary in words, or columns of its own (the Alerts tab's table).
    const sum = typeof summary === "string" ? this._el("span", "section-summary", summary) : summary;
    head.append(i, this._el("span", "section-name", title), sum, chevron);
    head.addEventListener("click", () => {
      if (open) this._openSections.delete(key);
      else this._openSections.add(key);
      this._renderTab();
    });
    wrap.append(head);
    if (open) {
      const body = this._el("div", "section-body");
      build(body);
      wrap.append(body);
    }
    parent.append(wrap);
  }

  /** "+ Something" buttons, for what isn't set yet. */
  _addChips(parent, items) {
    if (!items.length) return;
    const row = this._el("div", "add-chips");
    for (const [label, onClick] of items) {
      const b = this._el("button", "add-chip");
      const i = document.createElement("ha-icon");
      i.icon = "mdi:plus";
      b.append(i, document.createTextNode(label));
      b.addEventListener("click", onClick);
      row.append(b);
    }
    parent.append(row);
  }
}
