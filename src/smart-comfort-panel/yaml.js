// ── YAML ──
// The YAML of the options: the view to copy it, the YAML file in use and its conflicts with the UI, its reload.
// Methods of SmartComfortPanel, copied onto its prototype at registration.
import { DOMAIN } from "./constants.js";
import { changedPaths, pathValue, toYaml } from "./configuration.js";

// Copies text to the clipboard. The Clipboard API exists only in a secure context (HTTPS, localhost): over plain HTTP
// (Home Assistant reached by its LAN address) it falls back to a hidden textarea and execCommand("copy"), then gives the
// focus back. Throws when neither works, so that the caller never shows a false "Copied".
export async function scCopyText(text, root) {
  try {
    if (!navigator.clipboard?.writeText) throw new Error("Clipboard API unavailable");
    await navigator.clipboard.writeText(text);
  } catch (error) {
    const previous = root?.activeElement || document.activeElement;
    const field = document.createElement("textarea");
    field.value = text;
    field.readOnly = true;
    field.style.cssText = "position:fixed;top:0;left:0;opacity:0;pointer-events:none";
    document.body.appendChild(field);
    try {
      field.focus({ preventScroll: true });
      field.select();
      if (!document.execCommand?.("copy")) throw error;
    } finally {
      field.remove();
      previous?.focus?.({ preventScroll: true });
    }
  }
}

export class SmartComfortPanelYaml {

  // YAML: the configuration of the integration, as it goes under `smart_comfort:` in configuration.yaml.

  _renderYaml(content) {
    // As in House Rules: a bar (where it comes from, what saving does, Copy), then the text. With smart_comfort.yaml,
    // the whole file as written, edited here (checked before it's written, .bak kept, applied at once); without it,
    // the configuration as it goes under smart_comfort: in configuration.yaml, to copy.
    const file = this._config.file;
    // Read again once the file changed (edited elsewhere, or saved from the panel), unless being edited here.
    const seen = this._yamlText;
    if (seen && seen.text === seen.original && !seen.conflict && seen.seen !== file?.mtime) this._yamlText = null;
    const y = this._yamlText;
    if (file && !y) {
      this._loadYamlText();
      content.append(this._el("div", "empty", "…"));
      return;
    }
    const text = file ? y.text : `smart_comfort:\n${toYaml(this._draft || {}, "  ")}\n`;
    const dirty = !!file && y.text !== y.original;
    const stack = this._el("div", "ystack");
    const bar = this._el("div", "srcbar ybar");
    let help;
    if (file) help = this._t("yaml_file_help", { path: y.path || `/config/${file.name}` });
    else help = this._t(this._config.yaml ? "yaml" : this._dirty ? "yaml_help_unsaved" : "yaml_help");
    // Without the file: kept by Home Assistant, or by configuration.yaml (smart_comfort:), reloaded from there.
    const source = file ? "YAML" : this._config.yaml ? "configuration.yaml" : this._t("yaml_ui");
    bar.append(this._el("span", `spill${file ? "" : " grey"}`, source), this._el("div", "grow shelp", help));
    const area = document.createElement("textarea");
    const copy = this._button(this._t("yaml_copy"), async () => {
      try {
        await scCopyText(area.value, this.shadowRoot);
        copy.textContent = this._t("yaml_copied");
      } catch (_err) {
        area.select(); // Neither the Clipboard API nor the fallback could copy: selected, to copy by hand.
      }
    });
    bar.append(copy);
    if (!file && this._config.yaml) {
      const reload = this._button(this._t("yaml_reload"), () => this._reloadYaml());
      reload.disabled = !!this._reloadingYaml;
      bar.append(reload);
    }
    if (!file) bar.append(this._button(this._t("src_create", { file: "smart_comfort.yaml" }), () => this._createFile(), "primary"));
    stack.append(bar);
    if (file && y.includes) stack.append(this._el("div", "ynote", this._t("yaml_includes")));
    // The panel's own unsaved changes would be written over by the file: saved or dropped first.
    const blocked = !!file && this._dirty;
    if (blocked) stack.append(this._el("div", "ynote", this._t("yaml_panel_unsaved")));
    if (y?.conflict) {
      const note = this._el("div", "ynote bad", this._t("yaml_conflict"));
      const acts = this._el("div", "filters");
      acts.append(
        this._button(this._t("yaml_take"), () => {
          this._yamlText = { ...y, text: y.conflict.text, original: y.conflict.text, hash: y.conflict.hash, conflict: null, error: null };
          this._renderTab();
        }),
        this._button(this._t("yaml_overwrite"), () => this._saveYamlText(y.conflict.hash), "primary")
      );
      note.append(acts);
      stack.append(note);
    }
    if (y?.error) stack.append(this._el("div", "ynote bad", y.error));
    area.className = "yfile";
    area.spellcheck = false;
    area.value = text;
    area.readOnly = !file || blocked || !!y?.failed;
    area.setAttribute("aria-label", "YAML");
    area.rows = Math.min(40, Math.max(12, text.split("\n").length + 1));
    area.addEventListener("input", () => {
      const was = y.text !== y.original;
      y.text = area.value;
      if (was !== (y.text !== y.original)) this._renderYamlBar(stack, y);
    });
    stack.append(area);
    if (file) this._renderYamlBar(stack, y, dirty);
    content.append(stack);
  }

  /** The save bar of the YAML tab, while the text differs from the file: Revert, Save. */
  _renderYamlBar(stack, y, dirty = y.text !== y.original) {
    stack._ysave?.remove();
    stack._ysave = null;
    if (!dirty) return;
    const bar = (stack._ysave = this._el("div", "ysave"));
    bar.append(
      this._el("span", "grow shelp", this._t("unsaved")),
      this._button(this._t("discard"), () => {
        y.text = y.original;
        y.error = null;
        this._renderTab();
      }),
      this._button(this._t("save"), () => this._saveYamlText(y.hash), "primary")
    );
    stack.append(bar);
  }

  async _loadYamlText() {
    if (this._loadingYaml) return;
    this._loadingYaml = true;
    const seen = this._config?.file?.mtime;
    try {
      const res = await this._hass.callWS({ type: `${DOMAIN}/yaml/get` });
      // The file gone meanwhile: shown failed (not asked again in a loop), until the panel reloads.
      this._yamlText = res.mode === "yaml" ? { ...res, original: res.text, seen } : { text: "", original: "", seen, failed: true, error: "smart_comfort.yaml?" };
    } catch (err) {
      this._yamlText = { text: "", original: "", seen, failed: true, error: err?.message || String(err) };
    }
    this._loadingYaml = false;
    if (this._tab === "yaml_tab") this._renderTab();
  }

  /** Writes the whole file; a conflict (changed meanwhile) or an invalid file is shown, nothing written. */
  async _saveYamlText(hash) {
    const y = this._yamlText;
    try {
      const res = await this._hass.callWS({ type: `${DOMAIN}/yaml/save`, text: y.text, hash });
      if (res.result === "conflict") {
        y.conflict = { text: res.text, hash: res.hash };
      } else if (res.result === "invalid") {
        y.error = this._t("yaml_invalid", { error: res.error });
        y.conflict = null;
      } else {
        this._yamlText = null;
        this._message = { type: "info", text: this._t("saved") };
        await this._reload();
        return;
      }
    } catch (err) {
      y.error = err?.message || String(err);
    }
    this._renderTab();
  }

  /** Settings: smart_comfort.yaml, kept in sync both ways (or how to start it). */
  _sourceCard() {
    const card = this._hcard(this._t("src_title"), "mdi:file-code-outline");
    card.classList.add("source");
    const file = this._config.file;
    const name = file?.name || "smart_comfort.yaml";
    if (!file) {
      const row = this._el("div", "srow");
      const text = this._el("div", "stext");
      text.append(this._el("div", "sname", this._t("src_none", { file: name })), this._el("div", "shelp", this._t("src_create_help", { file: name })));
      const create = this._button(this._t("src_create", { file: name }), () => this._createFile(), "primary");
      row.append(text, create);
      card.append(row);
      return card;
    }
    const head = this._el("div", "srcbar");
    head.append(this._el("span", "spill", "YAML"), this._el("code", "grow", `/config/${name}`));
    const time = file.mtime ? new Date(file.mtime * 1000).toLocaleTimeString(this._hass.language, { hour: "2-digit", minute: "2-digit" }) : "—";
    const rooms = (this._config.options.rooms || []).length;
    const status = file.invalid ? this._t("src_status_invalid", { time, error: file.invalid }) : this._t("src_status", { time, rooms });
    head.append(this._el("span", `sstatus${file.invalid ? " bad" : ""}`, status));
    const reload = this._button(this._t("src_reload"), () => this._reloadYaml(), "small");
    const icon = document.createElement("ha-icon");
    icon.icon = "mdi:refresh";
    reload.prepend(icon);
    reload.disabled = !!this._reloadingYaml;
    head.append(reload);
    card.append(head);
    if (this._yamlNote) card.append(this._el("div", "shelp note", this._yamlNote));
    const toggle = (key, label, help) => {
      const row = this._el("div", "srow");
      const text = this._el("div", "stext");
      text.append(this._el("div", "sname", label), this._el("div", "shelp", help));
      const sw = this._el("label", "sw");
      const input = document.createElement("input");
      input.type = "checkbox";
      input.checked = this._draft[key] !== false;
      input.setAttribute("aria-label", label);
      input.addEventListener("change", () => {
        if (input.checked) delete this._draft[key];
        else this._draft[key] = false;
        this._changed();
      });
      sw.append(input, this._el("span"));
      row.append(text, sw);
      card.append(row);
    };
    toggle("file_write", this._t("src_write"), this._t("src_write_help"));
    toggle("file_watch", this._t("src_watch"), this._t("src_watch_help"));
    if (file.included?.length) {
      const row = this._el("div", "srow");
      const text = this._el("div", "stext");
      text.append(this._el("div", "sname", this._t("src_included")), this._el("div", "shelp", this._t("src_included_help", { files: file.included.join(", ") })));
      row.append(text, this._el("span", "pill", String(file.included.length)));
      card.append(row);
    }
    return card;
  }

  async _createFile() {
    try {
      await this._hass.callWS({ type: `${DOMAIN}/file/create` });
      this._yamlNote = null;
    } catch (err) {
      this._message = { type: "error", text: err.message };
    }
    this._reload();
  }

  /** Saving found options changed elsewhere: what changed there, the file's value against the panel's. */
  _conflictCard() {
    const c = this._conflict;
    const card = this._card(this._t("conflict_title"), "mdi:file-alert-outline");
    card.classList.add("conflict");
    const paths = changedPaths(c.base, c.options);
    const time = c.file?.mtime ? new Date(c.file.mtime * 1000).toLocaleTimeString(this._hass.language, { hour: "2-digit", minute: "2-digit" }) : "";
    card.append(
      this._el("div", "shelp", c.file ? this._t("conflict_sub", { n: paths.length, file: c.file.name, time }) : this._t("conflict_sub_other", { n: paths.length }))
    );
    const show = (source) =>
      paths
        .slice(0, 8)
        .map((path) => `${path.join(".")}: ${JSON.stringify(pathValue(source, path)) ?? "—"}`)
        .join("\n");
    const grid = this._el("div", "cgrid");
    const side = (cls, title, text) => {
      const box = this._el("div", `cbox ${cls}`);
      box.append(this._el("div", "ctitle", title), this._el("pre", "", text));
      return box;
    };
    grid.append(side("file", this._t("conflict_file"), show(c.options)), side("panel", this._t("conflict_panel"), show(this._draft)));
    const actions = this._el("div", "cactions");
    actions.append(
      this._button(this._t("conflict_keep_file"), () => {
        this._conflict = null;
        this._reload();
      }),
      this._button(this._t("conflict_keep_panel"), () => this._save(true), "primary")
    );
    card.append(grid, actions);
    return card;
  }

  /** The configuration comes from YAML: what that means, and Reload the YAML (the result stays shown until the next one). */
  _yamlBanner() {
    const file = this._config.file;
    const text = file ? this._t("yaml_file", { file: file.name }) : this._t("yaml");
    const banner = this._el("div", "banner info", text);
    const reload = this._el("button", "retry", this._t("yaml_reload"));
    reload.type = "button";
    reload.disabled = !!this._reloadingYaml;
    reload.addEventListener("click", () => this._reloadYaml());
    banner.append(reload);
    if (this._yamlNote) banner.append(this._el("div", "note", this._yamlNote));
    return banner;
  }

  async _reloadYaml() {
    this._reloadingYaml = true;
    this._render();
    let applied = false;
    try {
      const { response } = await this._hass.callService(DOMAIN, "reload", {}, undefined, true, true);
      applied = response.applied;
      if (!applied) this._yamlNote = this._t("yaml_unchanged");
      else if (response.conflicts.length) this._yamlNote = this._t("yaml_conflicts", { paths: response.conflicts.join(", ") });
      else this._yamlNote = this._t("yaml_reloaded");
    } catch (err) {
      this._yamlNote = err.message;
    }
    this._reloadingYaml = false;
    // Applied: the options changed, load them again; otherwise the unsaved edits stay.
    if (applied) this._reload();
    else this._render();
  }
}
