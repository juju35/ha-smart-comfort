// ── Rooms and illustrations (Settings tab) ──
// What each room is drawn as in the Climate tab, floor by floor, where it is (house, basement, outdoors)
// and a window to pick another picture. A choice is the room's `illustration`,
// saved with the other settings. Methods of SmartComfortPanel, copied onto its prototype at registration.
import { ccCarOf, ccWritten } from "./catalogue.js";
import { roomGuess } from "./room-kinds.js";
import { clDeal, clDragRow } from "./room-drag.js";
import { CL_PLACES, clChoices } from "./room-places.js";

// The families of the window and their pictures: ILLUSTRATIONS of const.py, a test keeps them the same.
const IL_GROUPS = {
  living: ["living", "lounge", "open_plan", "kitchen", "dining", "office", "games", "cinema", "gym"],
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
    // Out of the page for an instant, the lists of the car pickers would go back to their start
    const lists = [...(card.querySelectorAll?.(".il-car") || [])].flatMap((el) => [...(el.shadowRoot?.querySelectorAll(".grid, .brands, .row") || [])]).map((el) => [el, el.scrollLeft, el.scrollTop]);
    while (card.children.length > 1) card.children[card.children.length - 1].remove();
    card.append(this._el("p", "shelp", this._t(rooms.length ? "il_help" : "no_rooms")));
    // As they are drawn: by floor, from top to bottom, from left to right, then outside, and those left out
    const placed = this._ilLevels();
    const autos = this._ilLevels(true);
    const title = (l) => l.name || this._t(l.under ? "il_basement" : l.attic ? "il_attic" : "il_inside");
    const every = [...placed.levels.map((l) => ({ name: title(l), place: l.under ? "basement" : "inside", rooms: l.rooms })), { name: this._t("il_out"), place: "outside", rooms: placed.outside }].map((l) => ({ ...l, rooms: l.rooms.map((r) => r.room) }));
    const groups = [...every.map((l) => ({ ...l, rooms: l.rooms.filter((r) => !r.hidden) })), { name: this._t("il_left_out"), rooms: every.flatMap((l) => l.rooms).filter((r) => r.hidden) }];
    for (const { name, place, rooms: own } of groups) {
      if (!own.length) continue;
      const grid = this._el("div", "il-grid");
      for (const [n, room] of own.entries()) grid.append(this._ilRow(card, room, own[n - 1], own[n + 1], place, autos));
      card.append(this._el("h3", "il-floor", name), grid);
    }
    if (rooms.some((r) => r.illustration || r.basement !== undefined)) {
      const acts = this._el("div", "srow-acts");
      acts.append(this._button(this._t("il_reset_all"), () => this._ilReset(card, rooms)));
      card.append(acts);
    }
    for (const [el, scrollLeft, scrollTop] of lists) Object.assign(el, { scrollLeft, scrollTop });
  }

  /** The rooms being edited, where they are drawn; `auto`: where they go by themselves. */
  _ilLevels(auto = false) {
    return this._clLevels((this._draft.rooms || []).map((room) => {
      const known = room.illustration || this._ilGuess(room);
      return { room, name: room.name, area: room.area, basement: auto ? undefined : room.basement, known, kind: known || "living" };
    }));
  }

  /** The room trades places with its neighbour, in the list of the rooms as well: it is its order everywhere. */
  _ilSwap(card, room, other, right) {
    const { rooms } = this._draft;
    this._swapRooms(rooms, rooms.indexOf(room), rooms.indexOf(other));
    this._ilDone(card, room, right ? ".il-right" : ".il-left");
  }

  /** The rooms of a group in their new order (their names), in the list of the rooms as well: the others keep their place. */
  _ilDrop(card, names) {
    const { rooms } = this._draft;
    const before = rooms.map((r) => r.name);
    const order = clDeal(before, names);
    if (order.join("\n") === before.join("\n")) return;
    for (const [n, name] of order.entries()) {
      const from = rooms.findIndex((r, i) => i >= n && r.name === name);
      if (from !== n) this._swapRooms(rooms, n, from);
    }
    this._changed();
    this._ilFill(card);
  }

  _ilDone(card, room, button) {
    this._changed();
    this._ilFill(card);
    const row = [...(card.querySelectorAll?.(".il-row") || [])].find((r) => r.dataset.room === room.name);
    (row?.querySelector(`${button}:not([disabled])`) || row?.querySelector(".il-pick"))?.focus({ preventScroll: true });
  }

  /** A room in a line: its picture, its name, the drawing to change, then its place among those it can have (`place`: where it is now, one of
   *  CL_PLACES), its order (the handle, the arrows) and the eye; with no place, a room left out, to show again. */
  _ilRow(card, room, before, after, place, autos) {
    const told = this._ilGuess(room);
    const kind = room.illustration || told || "living";
    const row = this._el("div", `il-row${place ? "" : " out"}`);
    row.dataset.room = room.name;
    const text = this._el("div", "il-text");
    const pick = this._el("button", "il-pick", `${this._t(`il_${kind}`)} · ${this._t("il_change").toLocaleLowerCase(this._hass.language)}`);
    pick.type = "button";
    pick.dataset.room = room.name;
    pick.setAttribute("aria-haspopup", "dialog");
    pick.setAttribute("aria-label", `${this._t("il_pick", { name: room.name })} · ${this._t(`il_${kind}`)}`);
    pick.addEventListener("click", () => this._ilOpen(card, room));
    text.append(this._el("b", "", room.name), pick);
    if (!room.illustration && !told) text.append(this._el("span", "il-state", this._t("il_unknown")));
    const tools = this._el("div", "il-tools");
    tools.append(...(place ? this._ilTools(card, room, before, after, place, autos) : [this._ilShow(card, room)]));
    if (place) row.append(this._ilGrip(card));
    row.append(this._ilPicture(kind), text, tools);
    if (place && kind === "garage") row.append(this._ilCar(room));
    return row;
  }

  /** The car in a garage: the one of the drawing, or one of the catalogue. The same picker each time the rooms are drawn
   *  again (another one moved, the settings saved): its catalogue stays open, with its search. */
  _ilCar(room) {
    this._ilCars ??= new Map();
    let picker = this._ilCars.get(room.name);
    if (!picker) {
      picker = document.createElement("smart-comfort-car-picker");
      picker.className = "il-car";
      picker.addEventListener("car-changed", (ev) => {
        ev.stopPropagation();
        const { room: own } = picker;
        delete own.model;
        delete own.paint;
        Object.assign(own, ccWritten(ev.detail.value));
        this._changed();
      });
      this._ilCars.set(room.name, picker);
    }
    // The options are copied when saved or discarded: always the room being edited
    picker.room = room;
    picker.setup?.({ t: (key, vars) => this._t(key, vars), lang: this._hass.language, value: ccCarOf(room) });
    return picker;
  }

  /** The handle a row is dragged by. */
  _ilGrip(card) {
    const grip = this._el("span", "rgrip");
    grip.setAttribute("aria-hidden", "true");
    grip.append(this._ilIcon("mdi:drag-vertical"));
    grip.addEventListener("pointerdown", (ev) => clDragRow(ev, ".il-row", (rows) => this._ilDrop(card, rows.map((r) => r.dataset.room))));
    return grip;
  }

  _ilHide(card, room, hidden) {
    if (hidden) room.hidden = true;
    else delete room.hidden;
    this._ilDone(card, room, hidden ? ".il-show" : ".il-eye");
  }

  _ilShow(card, room) {
    const b = this._button(this._t("il_show"), () => this._ilHide(card, room, false));
    b.classList.add("il-show");
    b.setAttribute("aria-label", `${this._t("il_show")} · ${room.name}`);
    return b;
  }

  /** The place of a room, its arrows and its eye; `autos`: where the rooms go by themselves. */
  _ilTools(card, room, before, after, place, autos) {
    const tool = (cls, icon, label, act, on = true) => {
      const b = this._iconButton(icon, this._t(label, { name: room.name }), act);
      b.classList.add(cls);
      b.disabled = !on;
      return b;
    };
    const where = this._el("div", "il-place");
    where.setAttribute("role", "group");
    where.setAttribute("aria-label", this._t("il_place", { name: room.name }));
    const labels = { inside: "il_inside", basement: "il_basement", outside: "il_out" };
    const choices = clChoices(room.illustration || this._ilGuess(room), this._ilWhere(room, autos));
    for (const to of choices) {
      const b = this._el("button", "", this._t(labels[to]));
      b.type = "button";
      b.setAttribute("aria-pressed", String(to === place));
      b.addEventListener("click", () => this._ilPut(card, room, to));
      where.append(b);
    }
    const moves = this._el("span", "il-ud");
    moves.append(tool("il-left", "mdi:chevron-up", "il_left", () => this._ilSwap(card, room, before), !!before), tool("il-right", "mdi:chevron-down", "il_right", () => this._ilSwap(card, room, after, true), !!after));
    return [...(choices.length > 1 ? [where] : []), moves, tool("il-eye", "mdi:eye-off-outline", "il_shown", () => this._ilHide(card, room, true))];
  }

  /** The illustration of these rooms ("": automatic), then the keyboard back on the room. */
  _ilSet(card, rooms, kind) {
    for (const room of rooms) {
      if (kind) room.illustration = kind;
      else delete room.illustration;
    }
    this._changed();
    this._ilFill(card);
    this._ilFocus(card, rooms[0]);
  }

  /** Every room as it goes by itself: its picture and its place. */
  _ilReset(card, rooms) {
    for (const room of rooms) delete room.basement;
    this._ilSet(card, rooms, "");
  }

  /** Where a room is drawn, one of CL_PLACES. */
  _ilWhere(room, { levels, outside } = this._ilLevels()) {
    if (outside.some((r) => r.room === room)) return "outside";
    return levels.some((l) => l.under && l.rooms.some((r) => r.room === room)) ? "basement" : "inside";
  }

  /** The room put at a place, one of CL_PLACES. */
  _ilPut(card, room, place) {
    if (place !== this._ilWhere(room)) {
      // Nothing is kept of where it goes by itself
      delete room.basement;
      if (place !== this._ilWhere(room)) room.basement = CL_PLACES[place];
    }
    this._ilDone(card, room, ".il-place [aria-pressed=true]");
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
      this._ilSet(card, [room], picked);
    };
    acts.append(this._button(this._t("il_cancel"), close), this._button(this._t("il_apply"), apply, "primary"));
    box.append(head, search, list, acts);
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
