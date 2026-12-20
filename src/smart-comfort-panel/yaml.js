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

// The plan of a YAML document: its top-level keys, their line, and how many items a list under one holds.
export function scYamlPlan(text) {
  let lines = String(text || "").split("\n");
  // Under smart_comfort: alone (as it goes in configuration.yaml): the plan of what it holds.
  const tops = lines.filter((l) => /^[A-Za-z_][\w-]*:/.test(l));
  if (tops.length === 1 && /^smart_comfort:\s*$/.test(tops[0])) lines = lines.map((l) => (l.startsWith("  ") ? l.slice(2) : ` ${l}`));
  const plan = [];
  lines.forEach((line, i) => {
    const m = /^([A-Za-z_][\w-]*):(.*)$/.exec(line);
    if (!m) return;
    const item = { key: m[1], line: i, count: null, items: [] };
    const inline = m[2].replace(/\s+#.*$/, "").trim();
    if (inline.startsWith("[") && inline.endsWith("]")) item.count = inline.slice(1, -1).trim() ? inline.slice(1, -1).split(",").length : 0;
    else if (!inline) {
      // A list under the key: its items at the indentation of the first one.
      let j = i + 1;
      while (j < lines.length && /^\s*(#.*)?$/.test(lines[j])) j += 1;
      const first = /^(\s*)- /.exec(lines[j] || "");
      if (first && first[1].length < 3) {
        item.count = 0;
        item.items = [];
        for (; j < lines.length && !/^[A-Za-z_][\w-]*:/.test(lines[j]); j++) {
          if (lines[j].startsWith(`${first[1]}- `)) item.count += 1;
          // The named items (rooms, outdoor places): each under its key, a click goes to it.
          // Only the item's own name, not one nested deeper in it.
          const own = lines[j].startsWith(`${first[1]}- name:`) || lines[j].startsWith(`${first[1]}  name:`);
          const named = own && /name:\s*["']?(.+?)["']?\s*(#.*)?$/.exec(lines[j]);
          if (named && item.count) item.items.push({ name: named[1], line: j });
        }
      }
    }
    plan.push(item);
  });
  return plan;
}

// How many lines differ between two texts, line by line.
export function scYamlLines(a, b) {
  const x = String(a).split("\n");
  const y = String(b).split("\n");
  let n = 0;
  for (let i = 0; i < Math.max(x.length, y.length); i++) if (x[i] !== y[i]) n += 1;
  return n;
}

// Export: the text downloaded as a file.
function scDownload(text, name) {
  const url = URL.createObjectURL(new Blob([text], { type: "text/yaml;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export class SmartComfortPanelYaml {

  // YAML: the configuration of the integration, as it goes under `smart_comfort:` in configuration.yaml.

  _renderYaml(content) {
    // As System Hub: a band (valid or not, the lines changed, Discard, Check, Apply asked first), a bar (where the
    // document comes from, Copy, Export, Import), then the editor with, beside it, its plan and what the last check
    // found. With smart_comfort.yaml, the whole file as written (checked, .bak kept, applied at once); without it,
    // every option as one document, kept in Home Assistant; with smart_comfort: in configuration.yaml, read only.
    const file = this._config.file;
    const fromConfig = !file && !!this._config.yaml;
    const stamp = file ? file.mtime : JSON.stringify(this._config.options);
    // Read again once the document changed (the file edited elsewhere, the settings saved), unless edited here.
    const seen = this._yamlText;
    if (seen && seen.text === seen.original && !seen.conflict && seen.seen !== stamp) this._yamlText = null;
    if (!fromConfig && !this._yamlText) {
      this._loadYamlText(stamp);
      content.append(this._el("div", "empty", "…"));
      return;
    }
    const y = fromConfig
      ? { text: `smart_comfort:\n${toYaml(this._draft || {}, "  ")}\n`, original: null, readOnly: true }
      : this._yamlText;
    if (fromConfig) y.original = y.text;
    const blocked = !fromConfig && this._dirty;
    const readOnly = fromConfig || blocked || !!y.failed;
    const edited = y.text !== y.original;
    // The last check holds for the text it read: edited since, it is to do again.
    const check = y.check && y.check.text === y.text ? y.check : null;
    const stack = this._el("div", "ystack");

    // The band: the state, the lines changed; Discard, Check, Apply (asked first).
    const lines = edited ? scYamlLines(y.original, y.text) : 0;
    const state = !check
      ? ["mdi:help-circle-outline", this._t(edited ? "yaml_to_check" : "yaml_saved"), edited ? "" : "good"]
      : check.valid
        ? ["mdi:check-circle-outline", this._t("yaml_valid"), "good"]
        : ["mdi:alert-circle-outline", this._t("yaml_not_valid"), "bad"];
    const tiles = this._el("div", "kpis ytiles");
    tiles.append(
      this._yamlTile(state[0], state[1], this._t(check ? "yaml_checked" : "yaml_not_checked"), state[2]),
      this._yamlTile("mdi:file-document-edit-outline", String(lines), this._t("yaml_lines_changed"), lines ? "warn" : "")
    );
    stack.append(tiles);
    if (!readOnly) {
      const acts = this._el("div", "yacts");
      const discard = this._button(this._t("discard"), () => {
        y.text = y.original;
        y.check = null;
        y.ask = false;
        y.error = null;
        this._renderTab();
      });
      discard.disabled = !edited;
      const checkBtn = this._button(this._t("yaml_check"), () => this._checkYamlText());
      checkBtn.disabled = !!y.busy;
      const apply = this._button(this._t("yaml_apply"), () => {
        y.ask = true;
        this._renderTab();
      }, "primary");
      // With the file, a valid edit is written even when no option changes (a comment, the layout).
      apply.disabled = !(check?.valid && (check.changes.length || (file && edited))) || !!y.busy;
      acts.append(this._el("span", "grow"), discard, checkBtn, apply);
      stack.append(acts);
      if (y.ask && check?.valid) {
        const ask = this._el("div", "ynote yconfirm");
        ask.setAttribute("role", "alertdialog");
        ask.append(
          this._el("span", "grow", this._t("yaml_confirm", { n: check.changes.length })),
          this._button(this._t("yaml_apply"), () => this._saveYamlText(y.hash), "primary"),
          this._button(this._t("yaml_cancel"), () => {
            y.ask = false;
            this._renderTab();
          })
        );
        stack.append(ask);
      }
    }

    // The bar: where it comes from, Copy, Export, Import.
    const bar = this._el("div", "srcbar ybar");
    const help = file
      ? this._t("yaml_file_help", { path: y.path || `/config/${file.name}` })
      : this._t(fromConfig ? "yaml" : "yaml_storage_help");
    const source = file ? "YAML" : fromConfig ? "configuration.yaml" : this._t("yaml_ui");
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
    const exportBtn = this._button(this._t("yaml_export"), () => scDownload(area.value, file?.name || "smart_comfort.yaml"));
    bar.append(copy, exportBtn);
    if (!readOnly) bar.append(this._button(this._t("yaml_import"), () => this._importYaml()));
    if (fromConfig) {
      const reload = this._button(this._t("yaml_reload"), () => this._reloadYaml());
      reload.disabled = !!this._reloadingYaml;
      bar.append(reload);
    }
    if (!file) bar.append(this._button(this._t("src_create", { file: "smart_comfort.yaml" }), () => this._createFile(), "primary"));
    stack.append(bar);

    // Notes.
    if (file && y.includes) stack.append(this._el("div", "ynote", this._t("yaml_includes")));
    // The panel's own unsaved changes would be written over: saved or dropped first.
    if (blocked) stack.append(this._el("div", "ynote", this._t("yaml_panel_unsaved")));
    if (y.conflict) {
      const note = this._el("div", "ynote bad", this._t(file ? "yaml_conflict" : "yaml_conflict_storage"));
      const acts = this._el("div", "filters");
      acts.append(
        this._button(this._t(file ? "yaml_take" : "yaml_take_storage"), () => {
          this._yamlText = { ...y, text: y.conflict.text, original: y.conflict.text, hash: y.conflict.hash, conflict: null, error: null, check: null, ask: false };
          this._renderTab();
        }),
        this._button(this._t("yaml_overwrite"), () => this._saveYamlText(y.conflict.hash), "primary")
      );
      note.append(acts);
      stack.append(note);
    }
    if (y.error) stack.append(this._el("div", "ynote bad", y.error));

    // The editor, and beside it the plan and what the last check found.
    const grid = this._el("div", "ygrid");
    area.className = "yfile";
    area.spellcheck = false;
    area.setAttribute("autocapitalize", "off");
    area.setAttribute("autocomplete", "off");
    area.value = y.text;
    area.readOnly = readOnly;
    area.setAttribute("aria-label", "YAML");
    area.rows = Math.min(40, Math.max(16, y.text.split("\n").length + 1));
    area.addEventListener("input", () => {
      const was = y.text !== y.original;
      y.text = area.value;
      // Edited (or back as saved), or a check now stale: redrawn once; otherwise the caret stays where it is.
      const stale = !!y.check;
      y.check = null;
      if (was !== (y.text !== y.original) || stale || y.ask) {
        y.ask = false;
        this._renderTab();
        const again = this.shadowRoot?.querySelector?.("textarea.yfile");
        if (again && again !== area) {
          again.focus({ preventScroll: true });
          again.setSelectionRange(area.selectionStart, area.selectionEnd);
          again.scrollTop = area.scrollTop;
        }
      }
    });
    const side = this._el("div", "yside");
    const plan = scYamlPlan(y.text);
    if (plan.length) {
      const card = this._hcard(this._t("yaml_plan"), "mdi:file-tree-outline");
      card.className += " yplan";
      const keys = this._el("nav", "ykeys");
      keys.setAttribute("aria-label", this._t("yaml_plan"));
      for (const p of plan) {
        const key = this._el("button", `ykey${this._yamlAt === p.key ? " on" : ""}`);
        key.dataset.key = p.key;
        key.append(this._el("code", "", p.key));
        if (p.count != null) key.append(this._el("span", "ycount", ` · ${p.count}`));
        key.addEventListener("click", () => this._yamlJump(area, p.line, p.key, keys));
        keys.append(key);
        for (const sub of p.items) {
          const id = `${p.key}/${sub.line}`;
          const b = this._el("button", `ykey sub${this._yamlAt === id ? " on" : ""}`, sub.name);
          b.dataset.key = id;
          b.addEventListener("click", () => this._yamlJump(area, sub.line, id, keys));
          keys.append(b);
        }
      }
      card.append(keys);
      side.append(card);
    }
    if (!readOnly) side.append(this._yamlBefore(check, !!file && edited));
    grid.append(area, side);
    stack.append(grid);
    content.append(stack);
  }

  _yamlTile(icon, value, label, tone) {
    const tile = this._el("div", `kpi${tone ? ` ${tone}` : ""}`);
    const badge = this._el("span", "kbadge");
    badge.append(this._iconOf(icon));
    const txt = this._el("div", "ktxt");
    txt.append(this._el("b", "", value), this._el("span", "", label));
    tile.append(badge, txt);
    return tile;
  }

  /** Before applying: what the last check found, path by path (or that it is to do). */
  _yamlBefore(check, written) {
    const card = this._hcard(this._t("yaml_before"), "mdi:clipboard-check-outline");
    if (check) card.children[0].append(this._el("span", "spill grey ycnt", String(check.valid ? check.changes.length : check.errors.length)));
    const row = (icon, title, meta, tone = "") => {
      const r = this._el("div", `prow yrow${tone ? ` ${tone}` : ""}`);
      const badge = this._el("span", "kbadge");
      badge.append(this._iconOf(icon));
      const body = this._el("div", "alert-body");
      if (title) body.append(this._el("code", "alert-title", title));
      body.append(this._el("div", "alert-meta", meta));
      r.append(badge, body);
      return r;
    };
    const value = (v) => (v === null || v === undefined ? "—" : typeof v === "string" ? v : JSON.stringify(v));
    if (!check) card.append(row("mdi:information-outline", "", this._t("yaml_check_first")));
    else if (!check.valid) {
      for (const e of check.errors) {
        const what = ["syntax", "not_a_map"].includes(e.code) ? this._t(`yaml_err_${e.code}`, { detail: e.detail }) : e.detail || e.code;
        card.append(row("mdi:alert-circle-outline", e.path || this._t("yaml_document"), what, "bad"));
      }
    } else if (!check.changes.length) card.append(row("mdi:check-circle-outline", "", this._t(written ? "yaml_no_change_file" : "yaml_no_change"), "good"));
    else for (const c of check.changes) card.append(row("mdi:pencil-outline", c.path, `${value(c.old)} → ${value(c.new)}`, "warn"));
    return card;
  }

  /** The editor on a key of the plan: its line at the top, the caret at its start. */
  _yamlJump(area, line, key, keys) {
    const at = area.value.split("\n").slice(0, line).reduce((n, l) => n + l.length + 1, 0);
    const height = parseFloat(getComputedStyle(area).lineHeight) || 20;
    area.focus({ preventScroll: true });
    area.setSelectionRange(at, at);
    area.scrollTop = line * height;
    this._yamlAt = key;
    for (const b of keys.children) b.classList.toggle("on", b.dataset.key === key);
  }

  /** Import: a file read into the editor (nothing applied), then checked. */
  async _importYaml() {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = ".yaml,.yml,text/yaml,text/plain";
    input.style.display = "none";
    document.body.appendChild(input);
    const picked = await new Promise((resolve) => {
      input.onchange = () => {
        resolve(input.files?.[0] || null);
        input.remove();
      };
      input.click();
    });
    if (!picked || !this._yamlText) return;
    this._yamlText.text = await picked.text();
    this._yamlText.ask = false;
    await this._checkYamlText();
  }

  async _loadYamlText(stamp) {
    if (this._loadingYaml) return;
    this._loadingYaml = true;
    try {
      const res = await this._hass.callWS({ type: `${DOMAIN}/yaml/get` });
      this._yamlText = { ...res, original: res.text, seen: stamp };
    } catch (err) {
      // Not read: shown failed (not asked again in a loop), until the document changes.
      this._yamlText = { text: "", original: "", seen: stamp, failed: true, error: err?.message || String(err) };
    }
    this._loadingYaml = false;
    if (this._tab === "yaml_tab") this._renderTab();
  }

  /** Check: the document read as it would be applied, nothing saved: what is wrong, or what it changes. */
  async _checkYamlText() {
    const y = this._yamlText;
    if (!y) return;
    const text = y.text;
    y.busy = true;
    this._renderTab();
    try {
      const res = await this._hass.callWS({ type: `${DOMAIN}/yaml/check`, text });
      y.check = { ...res, text };
      y.error = null;
    } catch (err) {
      y.error = err?.message || String(err);
    }
    y.busy = false;
    this._renderTab();
  }

  /** Applies the document; a conflict (changed meanwhile) or an invalid document is shown, nothing written. */
  async _saveYamlText(hash) {
    const y = this._yamlText;
    const n = y.check?.changes?.length || 0;
    y.ask = false;
    try {
      const res = await this._hass.callWS({ type: `${DOMAIN}/yaml/save`, text: y.text, hash });
      if (res.result === "conflict") {
        y.conflict = { text: res.text, hash: res.hash };
      } else if (res.result === "invalid") {
        y.error = this._t("yaml_invalid", { error: res.error });
        y.conflict = null;
      } else {
        this._yamlText = null;
        this._message = { type: "info", text: this._t("yaml_applied", { n }) };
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
