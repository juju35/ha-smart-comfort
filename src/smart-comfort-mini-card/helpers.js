// ── Helpers ──
export const KIND_ICONS = {
  too_hot: "mdi:thermometer-high",
  too_cold: "mdi:thermometer-low",
  ventilate: "mdi:window-open-variant",
  close_windows: "mdi:window-closed-variant",
  window_open_cold: "mdi:snowflake",
  can_close: "mdi:window-closed-variant",
  co2_high: "mdi:molecule-co2",
  tvoc_high: "mdi:spray",
  hcho_high: "mdi:molecule",
  polluted_air: "mdi:blur",
  humidity_high: "mdi:water-percent",
  condensation_risk: "mdi:mushroom-outline",
  air_to_dry: "mdi:weather-windy",
  tank_full: "mdi:cup-water",
  heating_fault: "mdi:radiator-off",
  pellets_low: "mdi:sack-percent",
  noise_high: "mdi:volume-high",
  noisy_outside: "mdi:ear-hearing",
  bad_air_outside: "mdi:air-filter",
};
export const NBSP = " ";

// The alerts a boost works on: the label of its button and the device families it runs (smart_comfort.boost).
export const BOOST_ACTIONS = {
  too_hot: ["cool", ["climate", "fans"]],
  too_cold: ["heat", ["heating"]],
  polluted_air: ["purify", ["purifiers"]],
  tvoc_high: ["purify", ["purifiers"]],
  hcho_high: ["purify", ["purifiers"]],
  humidity_high: ["dry", ["dehumidifiers"]],
  condensation_risk: ["dry", ["dehumidifiers"]],
};
// The durations offered in the device menu (minutes), with the card's hold_duration.
export const HOLD_CHOICES = [30, 60, 120];

// A click inside a dialog (more-info opened from the card, say) is not a click outside the card.
export const inDialog = (ev) => ev.composedPath().some((n) => ["ha-more-info-dialog", "ha-dialog", "dialog"].includes(n.localName));

// A click or tap outside of the card, and not in a Home Assistant dialog opened from it.
export const isOutside = (card, ev) => !ev.composedPath().includes(card) && !inDialog(ev);

// "A click elsewhere" is caught on the pointer, not only on the click event: on iOS (Safari and the companion app)
// a tap on something that is not clickable (the background, an empty spot, a card with no action) sends no click to
// the page. It counts when the press and the release are both outside the card (a slider dragged out of the card
// does not fold it), and a scroll does not count (the browser cancels the pointer). Keyboard clicks still go through
// the click event.
export const watchOutside = (card, handler) => {
  let downOutside = false;
  const onDown = (ev) => {
    downOutside = isOutside(card, ev);
  };
  const onUp = (ev) => {
    if (downOutside && isOutside(card, ev)) handler(ev);
    downOutside = false;
  };
  const onClick = (ev) => {
    if (ev.detail === 0 && isOutside(card, ev)) handler(ev);
  };
  return {
    on() {
      document.addEventListener("pointerdown", onDown, true);
      document.addEventListener("pointerup", onUp, true);
      document.addEventListener("click", onClick, true);
    },
    // A tap (press and release at the same spot), for the tests.
    tap(ev) {
      onDown(ev);
      onUp(ev);
    },
    off() {
      document.removeEventListener("pointerdown", onDown, true);
      document.removeEventListener("pointerup", onUp, true);
      document.removeEventListener("click", onClick, true);
    },
  };
};

// No rewrite of the card between a press and its click: Home Assistant updates the card several times a second, and a
// rewrite under the pointer replaces the element pressed, so that the click lands on the card itself and does nothing
// (a button or a row that does not react). While a press is in progress (`_pressing`), a render is left pending
// (`_dirty`): it is done at the click, or right after the release when no click follows (a drag, a scroll).
// `_byPointer` tells a mouse or touch use from the keyboard: after a rewrite, the focus is put back only for the
// keyboard (no focus ring after a click), and always in a text field.
export const holdUnderPress = (card, render) => {
  const root = card.shadowRoot;
  card._onPressEnd = () => {
    window.removeEventListener?.("pointerup", card._onPressEnd, true);
    window.removeEventListener?.("pointercancel", card._onPressEnd, true);
    setTimeout(() => card._endPress(), 0);
  };
  card._endPress = () => {
    card._pressing = false;
    if (!card._dirty) return;
    card._dirty = false;
    render();
  };
  // Left in the middle of a press (see disconnectedCallback).
  card._dropPress = () => {
    card._pressing = false;
    card._dirty = false;
    window.removeEventListener?.("pointerup", card._onPressEnd, true);
    window.removeEventListener?.("pointercancel", card._onPressEnd, true);
  };
  root.addEventListener?.("pointerdown", () => {
    card._byPointer = true;
    card._pressing = true;
    window.addEventListener?.("pointerup", card._onPressEnd, true);
    window.addEventListener?.("pointercancel", card._onPressEnd, true);
  });
  root.addEventListener?.("keydown", () => {
    card._byPointer = false;
  });
  // At the click (capture: before the card acts on it) the press is over, and what the click changes is drawn at once.
  card._pressClick = (ev) => {
    card._pressing = false;
    if (ev.detail === 0) card._byPointer = false;
  };
  root.addEventListener?.("click", card._pressClick, true);
};

// Whether the focus goes back to `el` after a rewrite (see holdUnderPress).
export const keepsFocus = (card, el) => !card._byPointer || typeof el?.selectionStart === "number";

/** The entities of Smart Comfort in the entity registry: the alerts sensor, the room sensors, the switches. */

/** The name of the room of a room sensor: its `room_name` attribute (set by the integration). */
export const roomName = (state) => state?.attributes?.room_name ?? state?.attributes?.friendly_name ?? state?.entity_id;
