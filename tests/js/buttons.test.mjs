// ha-* charter: no filled button. Every button of the panel and the cards is an outline on a see-through face
// (18 % of the text colour at rest); the active or main one shows by an accent outline and text, never a fill.
// Run by tests/test_frontend.py (pytest), or directly: node --test tests/js/
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";

const source = (name) => readFile(new URL(`../../custom_components/smart_comfort/frontend/${name}`, import.meta.url), "utf8");
const OUTLINE = /border: 1px solid color-mix\(in srgb, var\(--primary-text-color, #212121\) 18%, transparent\)/;

/** Every rule whose selector names one of `classes`, outside hover and focus: [selector, body]. */
function rules(css, classes) {
  // The class on the element styled itself (the last compound of a selector), not on an ancestor.
  const re = new RegExp(`(?:^|\\s)[\\w-]*\\.(?:${classes.join("|")})(?![\\w-])[^\\s]*$`);
  return [...css.replace(/\/\*[\s\S]*?\*\//g, "").matchAll(/([^{}]*)\{([^{}]*)\}/g)]
    .map(([, sel, body]) => [sel.trim(), body])
    .filter(([sel]) => sel.split(",").some((s) => re.test(s.trim())) && !/:hover|:focus/.test(sel));
}

const CASES = [
  ["smart-comfort-panel.js", ["btn", "fchip", "retry"], ".btn", ".btn.primary"],
  ["smart-comfort-mini-card.js", ["switch"], ".switch", ".switch.on"],
  ["smart-comfort-activity-card.js", ["chip"], ".chip", ".chip.active"],
];

for (const [file, classes, base, active] of CASES) {
  test(`${file}: no filled button, at rest or active`, async () => {
    const css = await source(file);
    const found = rules(css, classes);
    assert.ok(found.length, "no button rule found");
    for (const [sel, body] of found) {
      const bg = body.match(/background(?:-color)?:\s*([^;]+)/);
      if (bg) assert.match(bg[1].trim(), /^(transparent|none)$/, `${sel} is filled: ${bg[1]}`);
    }
    const rest = found.find(([sel]) => sel === base)?.[1] ?? "";
    assert.match(rest, OUTLINE, `${base} has the charter outline`);
    assert.match(rest, /border-radius: 18px/);
    const on = found.find(([sel]) => sel === active)?.[1] ?? "";
    assert.match(on, /border-color: color-mix\(in srgb, var\(--[a-z-]+\) 60%, transparent\)/, `${active} has an accent outline`);
    assert.match(on, /color: color-mix\(in srgb, var\(--[a-z-]+\) 40%, var\(--primary-text-color/);
  });
}

test("panel: the kind filter reads as tabs, the active one underlined, not a filled pill", async () => {
  const css = await source("smart-comfort-panel.js");
  const active = css.match(/\.seg button\[aria-checked="true"\] \{([^}]*)\}/)?.[1] ?? "";
  assert.doesNotMatch(active, /background|box-shadow/);
  assert.match(active, /border-bottom-color: var\(--sc-accent\)/);
});
