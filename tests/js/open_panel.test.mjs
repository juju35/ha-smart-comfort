// The header's round button to the panel: the card's own tab, only with the panel in `hass.panels` (Home Assistant
// leaves it out for a user who is not an administrator).
import assert from "node:assert/strict";
import { test } from "node:test";

globalThis.HTMLElement ??= class {};
globalThis.document ??= {};
document.createElement = (tag) => ({
  tag,
  attributes: {},
  children: [],
  setAttribute(name, value) {
    this.attributes[name] = value;
  },
  append(...nodes) {
    this.children.push(...nodes);
  },
});
const { openPanel } = await import("../../src/smart-comfort-activity-card/shared.js");

test("the button opens the panel on the card's tab", () => {
  const link = openPanel({ panels: { "smart-comfort": {} } }, "activity", "Open the panel");
  assert.equal(link.tag, "a");
  assert.equal(link.className, "open-panel");
  assert.equal(link.href, "/smart-comfort/activity");
  assert.equal(link.title, "Open the panel");
  assert.equal(link.attributes["aria-label"], "Open the panel");
  assert.equal(link.children[0].icon, "mdi:open-in-new");
});

test("no button without the panel", () => {
  assert.equal(openPanel({ panels: {} }, "overview", "Open the panel"), null);
  assert.equal(openPanel(undefined, "overview", "Open the panel"), null);
});
