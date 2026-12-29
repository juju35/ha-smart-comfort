// ── What is drawn stays ──
// A status comes with every reading that moves: only the blocks that show something else are replaced, so an animation goes
// on, a menu stays open, the focus and the text selected are not lost.

// What a block showed when it was drawn (an icon is a property, not in the markup): a menu opened since is not a change.
const drawnAs = new WeakMap();
const looksLike = (el) => `${el.outerHTML}${[...el.querySelectorAll("ha-icon")].map((i) => i.icon || "").join()}`;
// The blocks that only hold others: compared child by child
const HOLDERS =
  ".ovb, .ovb-main, .ovb-side, .clim, .clim-house, .clim-cut, .clim-list, .clim-sheet, .clim-table, .clim-scroll, .clim-table table, .clim-table tbody";
// A drawing says itself what it shows (`scLook`): thousands of nodes, not to be read again for each status.
const lookOf = (el) => el.scLook ?? drawnAs.get(el);
const remember = (parent) => {
  for (const el of parent.children) {
    if (el.matches(HOLDERS)) remember(el);
    else if (el.scLook === undefined) drawnAs.set(el, looksLike(el));
  }
};

/** The blocks just drawn in `content`, to compare the next drawing with. */
export const scRemember = (content) => content.children && content.querySelectorAll && remember(content);

/** `now` replaced by `next` when it shows something else. */
export const scReplace = (now, next) => {
  drawnAs.set(next, looksLike(next));
  if (lookOf(now) !== lookOf(next)) now.replaceWith(next);
};

/** Brings `now` to what `next` shows, each block left alone when it shows the same. */
const patch = (now, next) => {
  // Listed first: a block put in the page leaves `next`
  const [old, fresh] = [[...now.children], [...next.children]];
  fresh.forEach((el, i) => {
    const was = old[i];
    if (!was) now.append(el);
    else if (el.matches(HOLDERS) && was.localName === el.localName && was.className === el.className) {
      if (was.style.cssText !== el.style.cssText) was.style.cssText = el.style.cssText;
      patch(was, el);
    } else if (lookOf(was) !== lookOf(el)) was.replaceWith(el);
  });
  for (const el of old.slice(fresh.length)) el.remove();
};

// Where the focus is: a control by its place among those of its kind, to give it back to the one drawn in its place
const CONTROLS = "button, a[href], summary, input, select";

/** The focus given back to `el`: at once, and at the next frame when its new <ha-card> does not show its content yet. */
export const scRefocus = (root, el) => {
  if (!el) return;
  el.focus({ preventScroll: true });
  if (root.activeElement) return;
  globalThis.requestAnimationFrame?.(() => root.activeElement || el.focus({ preventScroll: true }));
};

/** The tab drawn again from `next` (a detached element filled as `content` would be). */
export const scPatch = (root, content, next) => {
  remember(next);
  const active = root.activeElement;
  const controls = active && content.contains(active) ? [...content.querySelectorAll(CONTROLS)] : [];
  const at = controls.indexOf(active);
  patch(content, next);
  if (at < 0 || active.isConnected) return;
  const same = [...content.querySelectorAll(CONTROLS)][at];
  if (same?.localName === active.localName && same.className === active.className) scRefocus(root, same);
};

/** The top bar's banner `now` brought to what `next` shows: its picture is left alone when it is the same. */
export const scPatchBanner = (now, next) => {
  const split = (el) => {
    const head = el.querySelector(".shhead");
    return { scene: [...el.children].slice(0, [...el.children].indexOf(head)), head };
  };
  const [a, b] = [split(now), split(next)];
  if (now.className !== next.className) now.className = next.className;
  if (now.getAttribute("style") !== next.getAttribute("style")) now.setAttribute("style", next.getAttribute("style") || "");
  // (its ids are numbered anew at each drawing: header-scenes.js)
  const html = (list) => list.map((el) => el.outerHTML).join("").replace(/\bhs\d+x/g, "");
  if (html(a.scene) !== html(b.scene)) {
    for (const el of a.scene) el.remove();
    now.prepend(...b.scene);
  }
  const [titles, fresh] = [a.head.querySelector(".shtitles"), b.head.querySelector(".shtitles")];
  if (titles.outerHTML !== fresh.outerHTML) titles.replaceWith(fresh);
};
