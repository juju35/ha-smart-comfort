// What a new status leaves alone in the panel, in a real browser (Chrome, skipped without it but not in CI): the nodes, the
// focus, an open menu and the scroll of the page. <ha-card> shows its content a moment after it is drawn, as Home
// Assistant's, and without the browser's scroll anchoring, which Safari does not have.
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { test } from "node:test";

const executablePath = process.env.CHROMIUM_PATH || "/usr/bin/google-chrome";
if (process.env.CI && !existsSync(executablePath)) throw new Error(`No browser at ${executablePath}`);
const browser = existsSync(executablePath) ? await (await import("playwright-core")).chromium.launch({ executablePath }) : null;
test.after(() => browser?.close());

const source = readFileSync(new URL("../../custom_components/smart_comfort/frontend/smart-comfort-panel.js", import.meta.url), "utf8");
const HA_CARD = `customElements.define("ha-card", class extends HTMLElement {
  connectedCallback() {
    if (this.shadowRoot) return;
    this.attachShadow({ mode: "open" }).innerHTML = "<style>:host{display:block}</style>";
    Promise.resolve().then(() => this.shadowRoot.append(document.createElement("slot")));
  }
});`;

// A panel whose tab is filled by the test: `fill(content)`
const inPage = async (run) => {
  const page = await browser.newPage({ viewport: { width: 900, height: 400 } });
  await page.setContent('<!doctype html><style>*{overflow-anchor:none}</style><body style="margin:0"></body>');
  for (const content of [HA_CARD, source]) await page.addScriptTag({ content });
  await page.evaluate(() => {
    window.frames4 = async () => {
      for (let n = 0; n < 4; n++) await new Promise(requestAnimationFrame);
    };
    window.panelOf = (tab, fill) => {
      const el = document.createElement("smart-comfort-panel");
      Object.assign(el, { connectedCallback() {}, _renderHead() {}, _fillTab: (content) => (content.innerHTML = fill()) });
      el._tab = tab;
      if (!el.shadowRoot) el.attachShadow({ mode: "open" });
      el.shadowRoot.innerHTML = '<div class="content"></div>';
      document.body.append(el);
      el.shadowRoot.innerHTML = '<div class="content"></div>';
      el._renderTab();
      return el;
    };
  });
  const out = await page.evaluate(run);
  await page.close();
  return out;
};
const skip = !browser && "no Chrome";

test("a new status replaces only the blocks that show something else", { skip }, async () => {
  const out = await inPage(async () => {
    let [score, rooms] = [80, ["Kitchen", "Office"]];
    const el = panelOf("overview", () => `<div class="ovb"><div class="ovb-main"><ha-card class="score"><button class="pill">${score}</button></ha-card><ha-card class="devices"><details><summary>Devices</summary></details></ha-card></div></div>${rooms.map((r) => `<ha-card class="room">${r}</ha-card>`).join("")}`);
    await frames4();
    const at = (sel) => el.shadowRoot.querySelector(sel);
    const all = [...el.shadowRoot.querySelectorAll("*")];
    at("details").open = true;
    at(".pill").focus();
    el._refreshTab();
    const same = all.every((n) => n.isConnected);
    const score1 = at(".score");
    score = 70;
    rooms = ["Kitchen", "Bedroom", "Office"];
    el._refreshTab();
    await frames4();
    return {
      same,
      written: !score1.isConnected,
      menu: at("details").open,
      focus: el.shadowRoot.activeElement?.textContent,
      rooms: [...el.shadowRoot.querySelectorAll(".room")].map((r) => r.textContent),
      kitchen: all.includes(at(".room")),
    };
  });
  assert.deepEqual(out, { same: true, written: true, menu: true, focus: "70", rooms: ["Kitchen", "Bedroom", "Office"], kitchen: true });
});

test("a tab drawn again does not scroll the page up, though it is measured half drawn", { skip }, async () => {
  const out = await inPage(async () => {
    const el = panelOf("climate_tab", () => '<ha-card><button data-focus="room">Room</button><div style="height:1200px"></div></ha-card>');
    const fill = el._fillTab;
    el._fillTab = (content) => {
      // The house measured as the climate tab does
      void document.body.offsetHeight;
      fill(content);
      void document.body.offsetHeight;
    };
    await frames4();
    el.shadowRoot.querySelector("button").focus();
    window.scrollTo(0, 700);
    const drawn = el.shadowRoot.querySelector("ha-card");
    el._renderTab();
    await frames4();
    return { redrawn: !drawn.isConnected, focus: el.shadowRoot.activeElement?.dataset.focus, scroll: window.scrollY, height: el.shadowRoot.querySelector(".content").style.minHeight };
  });
  assert.deepEqual(out, { redrawn: true, focus: "room", scroll: 700, height: "" });
});

test("the banner keeps its picture when it shows the same, whatever the numbers of its ids", { skip }, async () => {
  const out = await inPage(() => {
    const banner = (id, title, sky) => {
      const el = document.createElement("div");
      el.className = "shbanner";
      el.innerHTML = `<svg class="sky"><g id="hs${id}xa" fill="${sky}"></g></svg><div class="shhead"><button>Menu</button><div class="shtitles">${title}</div></div>`;
      return el;
    };
    const now = banner(1, "Good", "blue");
    const [picture, menu] = [now.querySelector(".sky"), now.querySelector("button")];
    scPatchBanner(now, banner(2, "To watch", "blue"));
    const kept = [now.querySelector(".sky") === picture, now.querySelector(".shtitles").textContent];
    scPatchBanner(now, banner(3, "To watch", "grey"));
    return { kept, replaced: now.querySelector(".sky") !== picture, menu: now.querySelector("button") === menu };
  });
  assert.deepEqual(out, { kept: [true, "To watch"], replaced: true, menu: true });
});

test("the page brought up to date is the one drawn whole", { skip }, async () => {
  const wrong = await inPage(async () => {
    let seed = 11;
    const rnd = (n) => (seed = (seed * 48271) % 2147483647) % n;
    const [main, side, cards] = [[], [], []];
    const card = (n) => `<ha-card class="c${n % 3}"><b>${n}</b></ha-card>`;
    const el = panelOf("overview", () => `<div class="ovb"><div class="ovb-main">${main.map(card).join("")}</div>${side.length ? `<div class="ovb-side">${side.map(card).join("")}</div>` : ""}</div>${cards.map(card).join("")}`);
    const shown = () => el.shadowRoot.querySelector(".content").innerHTML;
    const out = [];
    for (let n = 0; n < 200; n++) {
      const list = [main, side, cards][rnd(3)];
      if (rnd(3)) list.splice(rnd(list.length + 1), rnd(2), rnd(50));
      else list.splice(rnd(list.length + 1), 1 + rnd(2));
      el._refreshTab();
      const patched = shown();
      el._renderTab();
      if (patched !== shown()) out.push(n);
    }
    return out;
  });
  assert.deepEqual(wrong, []);
});

test("the drawing of the house stays in the page, and gives way to another one", { skip }, async () => {
  const out = await inPage(async () => {
    let [look, room] = ["country", "20°"];
    const el = panelOf("climate_tab", () => "");
    const draw = (spec) => ({ svg: `<svg data-look="${spec.look}"></svg>`, ratio: spec.look === "country" ? 2 : 3 });
    el._fillTab = (content) => {
      const box = el._el("div", "clim-cut");
      el._clArt = el._clPut(box, el._clArt, { look }, draw);
      box.append(el._el("button", "clim-room", room));
      content.append(box);
    };
    el._renderTab();
    const at = (sel) => el.shadowRoot.querySelector(sel);
    const [svg, button] = [at("svg"), at(".clim-room")];
    el._refreshTab();
    const same = at("svg") === svg && at(".clim-room") === button;
    room = "21°";
    el._refreshTab();
    const warmer = [at("svg") === svg, at(".clim-room").textContent];
    look = "chalet";
    el._refreshTab();
    return { same, warmer, look: at("svg").dataset.look, ratio: at(".clim-cut").style.aspectRatio, held: !!at(".clim-held"), drawings: el.shadowRoot.querySelectorAll("svg").length };
  });
  assert.deepEqual(out, { same: true, warmer: [true, "21°"], look: "chalet", ratio: "3 / 1", held: false, drawings: 1 });
});

test("the timeline of the schedule is replaced only when it shows something else", { skip }, async () => {
  const out = await inPage(() => {
    let text = "22:00";
    const el = panelOf("schedule", () => '<div class="timeline"></div>');
    Object.assign(el, { _scheduleRows: () => [], _timeline: () => el._el("div", "timeline", text) });
    el._renderSchedulePreview();
    const shown = () => el.shadowRoot.querySelector(".timeline");
    const first = shown();
    el._renderSchedulePreview();
    const same = shown() === first;
    text = "23:00";
    el._renderSchedulePreview();
    return { same, text: shown().textContent };
  });
  assert.deepEqual(out, { same: true, text: "23:00" });
});
