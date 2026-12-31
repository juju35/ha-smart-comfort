# Repository guide for agents

## Commits
- Write every commit message in **English**, following **Conventional Commits**:
  `type(scope): subject` — types: `feat`, `fix`, `chore`, `docs`, `style`, `refactor`,
  `perf`, `test`, `build`, `ci`, `revert`. Subject in imperative mood, lower case,
  no trailing period, ≤ 72 chars.
- Author identity must be **juju35** (`juju35 <julienstephan29@gmail.com>`), never an assistant identity.
- Messages are checked by **commitlint** (Conventional Commits) via the pre-commit
  `commit-msg` hook; run `pre-commit install` once so the hook is active locally.
- **External contributions**: add the contributor as a commit **co-author** (their GitHub
  noreply address) **only** when they supplied a patch/PR or a translation — never for a
  mere idea or feature issue.
- Keep history clean and linear: small, focused commits, one logical change each.
- `main` is protected by a ruleset: **squash-merge only**, the commit message is the PR
  **title + description** (not the commit list, so the screenshots bot's commits never
  reach `main`); tags follow a `v*` ruleset.

## Before opening a PR — run the checks locally
CI mirrors these; running them first avoids round-trips:
```sh
npm ci && node scripts/build-frontend.mjs   # assembles the frontend files (not committed) the checks below read
pre-commit run -a
vulture custom_components .vulture_whitelist.py --min-confidence 60
npx --yes jscpd@5.4.2 .
pytest
(cd docs && npm ci && npm run build)       # the user guide (Astro): update docs/content/ for any user-facing change (see below)
```

## Releasing — how it works here
**No merge publishes a release**, a `feat` or a `fix` included: a release is started by hand only, with the Release
workflow (`gh workflow run release.yml`), when the maintainer asks for it. It publishes the version of `main` if it
has no tag yet. The notes
gather the CHANGELOG sections of every version since the previous tag.
`release-notes.sh` opens them with a call for support (Buy Me a Coffee, a star): never write these in the CHANGELOG.
**Never create a tag by hand.**

The `Version consistency` check (validate.yml) requires the **same version in every place**,
or the release fails.

## Bumping the version
This is an **INTEGRATION** repo. A bump is complete only when **every** file below
carries the new version, updated together in one commit:
1. `CHANGELOG.md` → add a "## X.Y.Z - YYYY-MM-DD" section at the top (`### Features` | `Fixes` | `Performance` | `Maintenance`).
2. `custom_components/smart_comfort/manifest.json` → `"version": "X.Y.Z"`.
- Bump rule: `fix` → patch, `feat` → minor, breaking change → major.
- **Bump only when what users install changes** (shipped code, translations, assets of the
  release). CI, workflows, tests, screenshots, README, lint config, CLAUDE.md: no bump, no
  CHANGELOG entry, no version in the title (e.g. `ci: …`, `docs: …`, `test: …`, `chore: …`).
- A change that waits for the next version goes under `## Unreleased` at the top of the changelog, without a
  bump; the next bump turns that heading into its own `## X.Y.Z - YYYY-MM-DD` section.
- A bumping PR/commit title carries the version in parentheses, e.g. `feat: new option (X.Y.Z)`.

## README layout
- Header order: H1, then the badge row, then the repo's **own logo** centered under the badges —
  `<p align="center"><img src=".../custom_components/smart_comfort/brand/icon.png" width="120"></p>`.
- Keep the call for support under the logo (the Buy Me a Coffee button and a star, short): the Marketplace hides the badge row.
- **Brand logos**: right after the own logo, a centered `<p align="center">` row of the
  vendor logo(s) this integration targets
  (`images/*.png|svg`), each linking to the brand site where relevant.
- Keep image `width`/`height` bounded so it doesn't render oversized (HACS/Marketplace).
- The README is consumed by the **homeassistant-projects** showcase site at build — keep its
  structure intact. Keep the **Marketplace** install section (badge/button, "Settings →
  Marketplace → Add from link", `/local/community/` resources) and the **Buy Me a Coffee**
  link; the public description must not mention the author's city.

## Supported integrations
This is a **standalone integration** (its own integration, with its own card) — it talks to its device/service directly, not on top of other Home Assistant integrations — so it has **no** `## Supported integrations` section (that section is only for cards/integrations that sit on top of others). If it does build on external integrations, add the section (title verbatim).

## Source layout
- The large hand-written frontend files are split into ES modules: `src/smart-comfort-panel/`,
  `src/smart-comfort-activity-card/`, `src/smart-comfort-mini-card/`, `src/smart-comfort-houses/` (entry `src/<stem>/index.js`). The houses of the Climate tab are a
  module of their own, imported by the panel when that tab is first opened.
  `scripts/build-frontend.mjs` (`scripts/bundle.mjs`) assembles each into `custom_components/smart_comfort/frontend/<stem>.js`:
  modules concatenated in the order of the entry file, import lines removed, `export` keywords dropped. The assembled
  files are **not committed** (`.gitignore`): build them before the tests, the screenshots and `scripts/split-frontend.mjs`.
  Smaller frontend files (badge, header, icons) stay hand-written in `custom_components/smart_comfort/frontend/`.
- Modules are cut by role: constants, language, configuration, form, the folded top bar, the panel, one module per
  tab, the illustrated header, the styles, the registration; for the cards, helpers, card, shared, styles, register.
  No number in a file name: a new module gets a name that says what it holds.
- The panel class (`panel.js`) keeps its lifecycle, loading, saving and rendering; each tab's methods live in their own
  class (`SmartComfortPanelRooms` in `rooms-tab.js`…), copied onto `SmartComfortPanel.prototype` by `register.js`
  before the element is defined. A new tab method goes in its tab's class; a method used by several tabs stays in
  `panel.js` (or `form-sections.js` for the form building blocks).
- A new status draws the Overview and the Climate again with `_refreshTab()`, which replaces only the blocks that show something else
  (`keep-drawn.js`); `_renderTab()` writes the whole tab. A tab's content is made in `_fillTab(content)`, given a detached element
  for these two: what it draws there measures nothing (the house is measured once in the page, `_clSettle`) and holds no
  data in a listener that its look does not show. A drawing says what it shows in `scLook`.
- The activity card is loaded as an ES module and the mini card imports helpers from it: those keep their `export`,
  listed in its entry (`export { … } from "./card.js";`). Any other `export` only links the modules and is dropped.
- The release adds a `.gz` next to each frontend file: Home Assistant serves it in the file's place. Replacing a file of
  an installed release by hand means removing its `.gz` too.
- Modules share one scope once assembled, so keep top-level names unique across modules; a new module must be listed
  in its `index.js`.
- Translations: one file per language in `src/<stem>/i18n/<lang>.js` (`export default { … };`), gathered by
  `i18n/strings.js` next to them and rebuilt into a single object literal at build for `scripts/i18n-split.mjs`.
- The release minifies the frontend with `scripts/minify.mjs` (esbuild) before the zip; sources, tests and screenshots keep the readable files.
- **Only English is in the panel once released**, each other language is its own file (`scripts/split-frontend.mjs`). The panel is defined at once, never after its language file (Home Assistant would lose its values), and draws itself again in `languageLoaded()`: a text kept from an earlier drawing must be made again there.

## User manual — keep it up to date in every PR
- `docs/content/*.md` (front matter: `title`, `order`, `icon`, `subtitle`) is the user manual, built with Astro
  (`cd docs && npm ci && npm run build`, into `docs/dist/`, not committed) to check it; `pages.yml` publishes the old addresses, which lead there,
  at each merge on `main` that touches `docs/` and at each release (`release.yml` calls it):
  https://juju35.github.io/homeassistant-projects/projects/ha-smart-comfort/manual/. Same look as the
  showcase site, and the same layout as every ha-* user guide (`docs/src/`, shared: change only
  `docs/guide.config.mjs` and `docs/content/` here; see `docs/README.md`).
- **Any PR that changes what a user sees or does updates the manual in the same PR** — never in a follow-up.
  This covers a new or removed feature, alert, device family, option, default value, panel tab, button or
  label, card or card option, action, entity, notification behaviour, Discover rule, and any change of the
  install or setup steps. Before opening the PR, go through this checklist:
  1. Find every page that mentions what changed (`grep -rn "<option|label|value>" docs/content/ README.md`) and fix it.
  2. Defaults, thresholds and times quoted in the manual must match `const.py` (`DEFAULT_*`); panel labels must
     be quoted exactly as in `src/smart-comfort-panel/i18n/en.js` or `translations/en.json`.
  3. Where it goes: setup steps → `getting-started.md`; a tab or button of the panel → `panel.md`; an alert or
     a notification rule → `alerts.md` (table + "Common adjustments" if it answers a frequent need); a device
     behaviour → `devices.md`; lights, naps → `lighting.md`; cards → `cards.md`; YAML syntax → `yaml.md`; a
     known pitfall or a frequent question → `troubleshooting.md`. A new major area gets its own page (`order`
     after the existing ones; glossary then troubleshooting stay last).
  4. The manual explains how to use a feature in plain words, with an example; the exhaustive option tables
     stay in the README (link to them, don't copy them).
  5. A new screenshot shown in the manual must also be shown in the README (`check_screenshots.py`).
  6. Build it (`cd docs && npm run build`: fails on a link to a missing page) and look at the pages you
     changed (`npm run dev`).
  The README and the manual are updated together; in the PR description, list the manual pages updated (or say
  "manual: nothing user-facing changed").
- Writing: English, second person, short sentences; screenshots `![alt](shot:<name>|<width>)` (dark twin
  switched with the theme); each page opens with `> [!SUMMARY]` (in short), each feature gets a `> [!EXAMPLE]`; callouts `> [!TIP]` / `> [!NOTE]` / `> [!WARNING]`; links between pages as
  `page.md`. Manual-only changes are `docs:` PRs: no bump, no CHANGELOG entry.

## Translations
- English is the source. Keep every language in sync when a user-facing string changes.
- Languages to keep in sync: en, fr, de, es, it, nl, pt, pl, sr, sr-Latn, ro, da, sv, bg, ru, uk, hu, sk, cs, sl, lv, el (no Irish or Maltese).
- Integration strings: `custom_components/smart_comfort/translations/*.json` (all languages).
- Card UI strings are split per language by `scripts/i18n-split.mjs`; the non-English outputs are generated — **do not hand-edit them**; a CI check fails if the split is stale.

## Screenshots — do not edit or commit them by hand
The Screenshots workflow regenerates them on the PR branch and commits them as the
`juju35-screenshots[bot]` GitHub App, so the PR checks re-run on that commit by themselves.
Comparison is exact. They are English, with light/dark twins, neutral/mock data, and never
real family names. **One GIF per distinct animation/state/variant** (not one per repo).
No capture that serves no purpose: every file in `screenshots/` is shown in the README, and the README shows only captures the scripts render — `scripts/check_screenshots.py` (pre-commit hook `screenshots-used`, run in CI) fails otherwise. A capture no longer shown is removed from the screenshot list and deleted; a new one is added to the README with its twin. Tests on `screenshots/` flag only orphan files, never a capture just listed and not rendered yet (the workflow commits it after the first push).

## Cards — UX & rendering
- Check rendering under **WebKit/Safari** (a `subgrid`-at-`:hover` bug has bitten before).
- New card or visual rework: **propose design options to choose from** before implementing.
- Visual editor: a mini-card's editor also exposes the **full-card options its expanded view
  uses** (README marks them "both"); complex options (lists/objects) stay **YAML-only**,
  flagged in the README.

## Conventions
- Prefer YAML over UI configuration; keep configurations minimal; test iteratively.
- Keep `ha-*` repos **independent**: no shared/factored code across repos — duplication is fine.
- English-only README and screenshots; mock/neutral data in any published screenshot.
- Call it the **Marketplace** (Home Assistant 2026.11), not HACS, in docs, issue comments
  and user replies.
- Reply to GitHub issues in the **language of the issue / reporter**, not French by default.
