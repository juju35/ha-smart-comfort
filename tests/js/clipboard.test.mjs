// The YAML copy over plain HTTP: the Clipboard API is missing there, so the panel falls back to a hidden textarea and
// execCommand("copy"). Run by tests/test_frontend.py (pytest), or directly: node --test tests/js/
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";

const source = readFileSync(new URL("../../custom_components/smart_comfort/frontend/smart-comfort-panel.js", import.meta.url), "utf8");

// A fresh context per test: its own navigator and document stubs.
const load = ({ clipboard, execCommand }) => {
  const body = [];
  const focused = [];
  const field = () => ({
    value: "",
    style: {},
    focus() {},
    select() {},
    remove() {
      body.splice(body.indexOf(this), 1);
    },
  });
  const previous = { focus: (o) => focused.push(o) };
  const context = {
    HTMLElement: class {},
    customElements: { get: () => undefined, define() {}, whenDefined: () => new Promise(() => {}) },
    window: {},
    console: { ...console, error() {} },
    setTimeout() {},
    clearTimeout() {},
    navigator: clipboard === undefined ? {} : { clipboard },
    document: {
      activeElement: previous,
      body: { appendChild: (el) => body.push(el) },
      createElement: () => field(),
      execCommand,
    },
  };
  vm.createContext(context);
  const { scCopyText } = vm.runInContext(`${source}\n;({ scCopyText })`, context);
  return { scCopyText, body, focused };
};

test("a secure context copies through the Clipboard API", async () => {
  const written = [];
  let exec = 0;
  const { scCopyText, body } = load({ clipboard: { writeText: async (t) => written.push(t) }, execCommand: () => ++exec });
  await scCopyText("smart_comfort:\n");
  assert.deepEqual(written, ["smart_comfort:\n"]);
  assert.equal(exec, 0);
  assert.equal(body.length, 0);
});

test("over plain HTTP (no Clipboard API) the hidden textarea copies, is removed and the focus comes back", async () => {
  const copied = [];
  const ctx = load({
    clipboard: undefined,
    execCommand(cmd) {
      copied.push([cmd, ctx.body[0]?.value]);
      return true;
    },
  });
  await ctx.scCopyText("rooms: []\n");
  assert.deepEqual(copied, [["copy", "rooms: []\n"]]);
  assert.equal(ctx.body.length, 0, "no textarea left behind");
  assert.equal(ctx.focused.length, 1, "focus given back");
});

test("a refused Clipboard API falls back too", async () => {
  let exec = 0;
  const { scCopyText } = load({ clipboard: { writeText: async () => { throw new Error("NotAllowedError"); } }, execCommand: () => ++exec > 0 });
  await scCopyText("x");
  assert.equal(exec, 1);
});

test("when nothing can copy it throws: no false Copied, the caller selects the YAML instead", async () => {
  const { scCopyText, body } = load({ clipboard: undefined, execCommand: () => false });
  await assert.rejects(scCopyText("x"));
  assert.equal(body.length, 0);
});
