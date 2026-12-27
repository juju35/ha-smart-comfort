// A part of the card that shows the same as before stays on the page; only the others are replaced.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

test("only the parts that changed are replaced", () => {
  const source = readFileSync(new URL("../../src/smart-comfort-mini-card/card.js", import.meta.url), "utf8");
  const place = new Function("findEntities", "box", "parts", source.match(/\n {2}_place\(box, parts\) \{\n([\s\S]*?)\n {2}\}\n/)[1]);
  const card = { _holds: () => [], _alerts: () => [], _state: () => null };
  const box = {
    childNodes: [],
    append: (part) => box.childNodes.push(part),
    get lastChild() {
      return box.childNodes.at(-1);
    },
  };
  const part = (outerHTML) => ({
    outerHTML,
    querySelectorAll: () => [],
    replaceWith(next) {
      box.childNodes[box.childNodes.indexOf(this)] = next;
    },
    remove() {
      box.childNodes.splice(box.childNodes.indexOf(this), 1);
    },
  });
  const draw = (...html) => place.call(card, () => ({}), box, html.map(part));
  draw("header", "19 °C", "switches");
  const [header, value, switches] = box.childNodes;
  draw("header", "20 °C", "switches");
  assert.equal(box.childNodes[0], header);
  assert.notEqual(box.childNodes[1], value);
  assert.equal(box.childNodes[2], switches);
  card._holds = () => [{ entity_id: "fan.a" }];
  draw("header", "20 °C");
  assert.equal(box.childNodes.length, 2);
  assert.notEqual(box.childNodes[0], header, "its buttons act on other devices");
});
