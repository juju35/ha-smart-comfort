// ── Rooms and illustrations (Settings tab) ──
// What each room is drawn as in the Climate tab, floor by floor, with how it was found (told by its name, its icon or its
// type, not recognised, or picked here) and a window to pick another picture. A choice is the room's `illustration`,
// saved with the other settings. Methods of SmartComfortPanel, copied onto its prototype at registration.
import { roomGuess } from "./room-kinds.js";

// The families of the window and their pictures: ILLUSTRATIONS of const.py, a test keeps them the same.
const IL_GROUPS = {
  living: ["living", "lounge", "kitchen", "dining", "office", "games", "cinema", "gym"],
  bedrooms: ["bedroom", "baby", "kids", "teen", "guest"],
  water: ["bathroom", "toilet", "laundry"],
  passages: ["hall", "corridor", "garage", "workshop", "cellar", "attic"],
  outside: ["facade", "garden", "pool", "terrace", "balcony", "veranda"],
};
const IL_PICTURES = new Map();
const ilPlain = (s) => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

export class SmartComfortPanelIllustrations {

  _ilGuess(room) {
    return roomGuess(this, room, this._status?.rooms?.find((r) => r.name === room.name)?.type);
  }

  _ilIcon(icon) {
    const i = document.createElement("ha-icon");
    i.icon = icon;
    return i;
  }

  /** The picture of an illustration: empty until the houses' file is there. */
  _ilPicture(kind) {
    const img = this._el("img", "il-pic");
    img.alt = "";
    img.dataset.kind = kind;
    this._ilSource(img);
    return img;
  }

  _ilSource(img) {
    if (!this._clDrawRoom) return;
    const night = Boolean(this._hass.themes?.darkMode);
    const kind = img.dataset.kind;
    const key = `${kind}${night}`;
    if (!IL_PICTURES.has(key)) {
      const svg = this._clDrawRoom({ type: kind, on: true, night, w: 260, h: 156, u: "il" });
      IL_PICTURES.set(key, `data:image/svg+xml,${encodeURIComponent(svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ').replace('width="100%"', 'width="260" height="156"'))}`);
    }
    img.src = IL_PICTURES.get(key);
  }

  /** The pictures shown, drawn once their file is there, or again when the theme changes. */
  _ilPaint(root) {
    for (const img of root?.querySelectorAll?.(".il-pic") || []) this._ilSource(img);
  }

  _ilCard() {
    this._clLoad();
    const card = this._hcard(this._t("il_title"), "mdi:floor-plan");
    card.classList.add("il-card");
    this._ilFill(card);
    return card;
  }

  /** The card's rooms, drawn again by themselves after a choice: the forms around keep what is being typed. */
  _ilFill(card) {
    const rooms = this._draft.rooms || [];
    while (card.children.length > 1) card.children[card.children.length - 1].remove();
    card.append(this._el("p", "shelp", this._t(rooms.length ? "il_help" : "no_rooms")));
    // As they are drawn: by floor, from top to bottom, from left to right
    const levels = this._ilLevels().levels;
    for (const level of levels) {
      const title = level.name || (level.under ? this._t("il_basement") : level.attic ? this._t("il_attic") : "");
      if (levels.length > 1 && title) card.append(this._el("h3", "il-floor", title));
      const grid = this._el("div", "il-grid");
      const own = level.rooms.map((r) => r.room);
      for (const [n, room] of own.entries()) grid.append(this._ilRow(card, room, own[n - 1], own[n + 1]));
      card.append(grid);
    }
    if (rooms.some((r) => r.illustration || r.basement !== undefined)) {
      const acts = this._el("div", "srow-acts");
      acts.append(this._button(this._t("il_reset_all"), () => this._ilSet(card, rooms, "")));
      card.append(acts);
    }
  }

  /** The rooms being edited, where they are drawn. */
  _ilLevels() {
    return this._clLevels((this._draft.rooms || []).map((room) => ({ room, name: room.name, area: room.area, basement: room.basement, kind: room.illustration || this._ilGuess(room) || "living" })));
  }

  /** The room trades places with its neighbour, in the list of the rooms as well: it is its order everywhere. */
  _ilSwap(card, room, other, right) {
    const { rooms } = this._draft;
    this._swapRooms(rooms, rooms.indexOf(room), rooms.indexOf(other));
    this._ilDone(card, room, right ? ".il-right" : ".il-left");
  }

  _ilDone(card, room, button) {
    this._changed();
    this._ilFill(card);
    const row = [...(card.querySelectorAll?.(".il-row") || [])].find((r) => r.dataset.room === room.name);
    (row?.querySelector(`${button}:not([disabled])`) || row?.querySelector(".il-pick"))?.focus({ preventScroll: true });
  }

  _ilRow(card, room, before, after) {
    const told = this._ilGuess(room);
    const kind = room.illustration || told || "living";
    const [icon, status] = room.illustration ? ["mdi:account-check-outline", "chosen"] : told ? ["mdi:auto-fix", "auto"] : ["mdi:alert-outline", "unknown"];
    const row = this._el("div", "il-row");
    const text = this._el("div", "il-text");
    const state = this._el("span", `il-state ${status}`);
    state.append(this._ilIcon(icon), this._el("span", "", this._t(`il_${status}`)));
    text.append(this._el("b", "", room.name), state);
    const pick = this._el("button", "il-pick");
    pick.type = "button";
    pick.dataset.room = room.name;
    pick.setAttribute("aria-haspopup", "dialog");
    pick.setAttribute("aria-label", `${this._t("il_pick", { name: room.name })} · ${this._t(`il_${kind}`)}`);
    pick.append(this._el("span", "", this._t(`il_${kind}`)), this._ilIcon("mdi:chevron-down"));
    pick.addEventListener("click", () => this._ilOpen(card, room));
    const tool = (cls, icon, text, act, on = true) => {
      const b = this._iconButton(icon, this._t(text, { name: room.name }), act);
      b.classList.add(cls);
      b.disabled = !on;
      return b;
    };
    const eye = tool("il-eye", room.hidden ? "mdi:eye-off-outline" : "mdi:eye-outline", "il_shown", () => {
      if (room.hidden) delete room.hidden;
      else room.hidden = true;
      this._ilDone(card, room, ".il-eye");
    });
    eye.setAttribute("aria-pressed", String(!room.hidden));
    const tools = this._el("span", "il-tools");
    tools.append(tool("il-left", "mdi:arrow-left", "il_left", () => this._ilSwap(card, room, before), !!before), tool("il-right", "mdi:arrow-right", "il_right", () => this._ilSwap(card, room, after, true), !!after), eye);
    const acts = this._el("div", "il-do");
    acts.append(pick, tools);
    row.dataset.room = room.name;
    if (room.hidden) row.classList.add("out");
    row.append(this._ilPicture(kind), text, acts);
    return row;
  }

  /** The illustration of these rooms ("": automatic), in the basement or not, then the keyboard back on the room. */
  _ilSet(card, rooms, kind, under) {
    for (const room of rooms) {
      if (kind) room.illustration = kind;
      else delete room.illustration;
      delete room.basement;
      // Said only when it is not what goes by itself, with the picture just picked
      if (under !== undefined && under !== this._ilLevels().auto.has(room.name)) room.basement = under;
    }
    this._changed();
    this._ilFill(card);
    this._ilFocus(card, rooms[0]);
  }

  _ilFocus(card, room) {
    [...(card.querySelectorAll?.(".il-pick") || [])].find((b) => b.dataset.room === room.name)?.focus({ preventScroll: true });
  }

  /** The window to pick from: automatic first, then the families, narrowed by the search. */
  _ilOpen(card, room) {
    const layer = this._el("div", "il-layer");
    const box = this._el("div", "il-box");
    const title = this._t("il_pick", { name: room.name });
    // A click between its buttons keeps the keyboard in it
    box.tabIndex = -1;
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.setAttribute("aria-label", title);
    let picked = room.illustration || "";
    const choices = [];
    const choose = (kind) => {
      picked = kind;
      for (const b of choices) {
        const on = b.dataset.kind === kind;
        b.classList.toggle("on", on);
        b.setAttribute("aria-pressed", String(on));
      }
    };
    const choice = (cls, kind, ...content) => {
      const b = this._el("button", cls);
      b.type = "button";
      b.dataset.kind = kind;
      b.append(...content);
      b.addEventListener("click", () => choose(kind));
      choices.push(b);
      return b;
    };
    const close = () => {
      layer.remove();
      this._ilFocus(card, room);
    };

    const head = this._el("div", "il-head");
    const x = this._iconButton("mdi:close", this._t("il_close"), close);
    head.append(this._el("h2", "", title), x);
    const search = this._el("input", "il-search");
    search.type = "search";
    search.placeholder = this._t("il_search");
    search.setAttribute("aria-label", this._t("il_search"));

    const level = this._ilLevels().levels.find((l) => l.rooms.some((r) => r.room === room));
    const basement = this._el("label", "il-under");
    const under = this._el("input", "");
    under.type = "checkbox";
    under.checked = !!level?.under;
    basement.append(under, this._el("span", "", this._t("il_basement")));

    const list = this._el("div", "il-list");
    const told = this._ilGuess(room);
    const auto = this._el("span", "");
    auto.append(this._el("b", "", this._t("il_auto")), this._el("small", "", told ? this._t("il_told", { kind: this._t(`il_${told}`) }) : this._t("il_untold", { name: room.name })));
    list.append(choice("il-auto", "", this._ilIcon("mdi:auto-fix"), auto));
    const families = Object.entries(IL_GROUPS).map(([group, kinds]) => {
      const name = this._t(`il_group_${group}`);
      const family = this._el("div", "il-family");
      const tiles = this._el("div", "il-tiles");
      const shown = kinds.map((kind) => {
        const label = this._t(`il_${kind}`);
        const tile = choice("il-tile", kind, this._ilPicture(kind), this._el("span", "", label));
        tiles.append(tile);
        return [tile, ilPlain(`${name} ${label}`)];
      });
      family.append(this._el("h3", "il-floor", name), tiles);
      list.append(family);
      return [family, shown];
    });
    const none = this._el("p", "shelp", this._t("il_none"));
    none.hidden = true;
    list.append(none);
    search.addEventListener("input", () => {
      const q = ilPlain(search.value.trim());
      for (const [family, tiles] of families) {
        for (const [tile, words] of tiles) tile.hidden = !words.includes(q);
        family.hidden = tiles.every(([tile]) => tile.hidden);
      }
      none.hidden = families.some(([family]) => !family.hidden);
    });

    const acts = this._el("div", "il-acts");
    const apply = () => {
      layer.remove();
      this._ilSet(card, [room], picked, under.checked);
    };
    acts.append(this._button(this._t("il_cancel"), close), this._button(this._t("il_apply"), apply, "primary"));
    box.append(head, search, basement, list, acts);
    layer.append(box);
    layer.addEventListener("click", (ev) => {
      if (ev.target === layer) close();
    });
    // Escape closes; Tab stays in the window
    layer.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape") close();
      if (ev.key !== "Tab") return;
      const fields = [...box.querySelectorAll("button, input")].filter((el) => el.offsetParent);
      const at = fields.indexOf(this.shadowRoot.activeElement);
      if (at >= 0 && at !== (ev.shiftKey ? 0 : fields.length - 1)) return;
      ev.preventDefault();
      fields.at(ev.shiftKey ? -1 : 0)?.focus();
    });
    choose(picked);
    // In the card: a tab drawn again takes its window with it
    card.append(layer);
    x.focus?.({ preventScroll: true });
    if (picked) choices.find((b) => b.dataset.kind === picked)?.scrollIntoView?.({ block: "nearest" });
  }
}
