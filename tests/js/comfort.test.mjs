// The overview comfort score (_comfort): the mean of the living spaces' scores, annex rooms left out, so a cold cellar
// never pulls the home down and a bigger home is not marked lower for the same problems.
// Run by tests/test_frontend.py (pytest), or directly: node --test tests/js/
import assert from "node:assert/strict";
import { test } from "node:test";

globalThis.window = globalThis;
globalThis.HTMLElement = class {
  attachShadow() {
    this.shadowRoot = {};
    return this.shadowRoot;
  }
};
const registry = new Map();
globalThis.customElements = { get: (name) => registry.get(name), define: (name, cls) => registry.set(name, cls) };
globalThis.document = { createElement: () => ({}), querySelector: () => null };

await import("../../custom_components/smart_comfort/frontend/smart-comfort-panel.js");
const Panel = customElements.get("smart-comfort-panel");

const status = {
  rooms: [
    { room_id: "salon", is_annex: false, alerts: ["too_hot"] },
    { room_id: "chambre", is_annex: false, alerts: [] },
    { room_id: "cave", is_annex: true, alerts: ["too_cold"] },
  ],
  alerts: [
    { room: "salon", kind: "too_hot", severity: "warning" },
    { room: "cave", kind: "too_cold", severity: "warning" },
  ],
};

test("comfort score ignores annex rooms and their alerts", () => {
  const c = new Panel()._comfort(status);
  // The mean of salon (one warning: 75) and chambre (100); the annex is out.
  assert.equal(c.score, 88);
  assert.equal(c.points, 1);
  assert.deepEqual(c.byKind, { too_hot: 1 });
  // OK rooms counts living spaces only (chambre); the annex is not in the universe.
  assert.equal(c.okRooms, 1);
  assert.equal(c.tone, "warn");
});

test("a home with only an annex alert reads as all good", () => {
  const c = new Panel()._comfort({
    rooms: [{ room_id: "cave", is_annex: true, alerts: ["too_cold"] }],
    alerts: [{ room: "cave", kind: "too_cold", severity: "warning" }],
  });
  assert.equal(c.score, 100);
  assert.equal(c.points, 0);
  assert.equal(c.tone, "good");
});

test("the home's score does not depend on how many rooms it has", () => {
  const home = (n) => ({
    rooms: Array.from({ length: n }, (_, i) => ({ room_id: `r${i}`, is_annex: false, alerts: ["too_hot"] })),
    alerts: Array.from({ length: n }, (_, i) => ({ room: `r${i}`, kind: "too_hot", severity: "warning" })),
  });
  // One warning in each room: 75 for a studio as for a ten-room house (was 0 there).
  assert.equal(new Panel()._comfort(home(1)).score, 75);
  assert.equal(new Panel()._comfort(home(10)).score, 75);
});

test("a room's alerts each keep a share of its score, a room reaches 0 only when nothing goes", () => {
  const panel = new Panel();
  const s = {
    rooms: [{ room_id: "salon", is_annex: false, score_penalty: 0 }],
    alerts: [
      { room: "salon", kind: "too_hot", severity: "warning" },
      { room: "salon", kind: "co2_high", severity: "warning" },
    ],
  };
  // Two warnings: 100 × 0.75 × 0.75.
  assert.equal(panel._comfort(s).score, 56);
});

test("an alert's gain is what the home's score wins back once it is over", () => {
  const panel = new Panel();
  const s = {
    rooms: [0, 1, 2, 3].map((i) => ({ room_id: `r${i}`, is_annex: false, alerts: i ? [] : ["too_hot"], score_penalty: 0 })),
    alerts: [{ room: "r0", kind: "too_hot", severity: "warning" }],
  };
  const c = panel._ovScore(s);
  assert.equal(c.score, 94);
  // 75 → 100 in one room of four: about 6 points for the home, not 25.
  assert.equal(c.gains.get(s.alerts[0]), 6);
});
