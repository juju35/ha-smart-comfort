#!/usr/bin/env node
// Builds the user manual (docs/*.md) into a static site in _site/, published on GitHub Pages by pages.yml.
// Same look as the showcase site (juju35.github.io/homeassistant-projects): the ha-* card charter, a 90 px
// illustrated header per page, light / dark / system theme. Usage: node scripts/build-docs.mjs [out-dir]
//
// Page front matter: title, order (navigation), icon (mdi name), subtitle. In the Markdown:
//   ![alt](shot:panel-overview|700)  a screenshot of screenshots/, its dark twin shown with a dark theme
//   > [!TIP] / [!NOTE] / [!WARNING]  callouts, as on GitHub
//   > [!EXAMPLE] / [!SUMMARY]        an example from real life / the page "in short"
//   <a class="btn" …>                buttons (the site's tinted pills)
import { cpSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import * as mdi from "@mdi/js";
import { Lexer, Marked } from "marked";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const SRC = join(ROOT, "docs");
const OUT = resolve(process.argv[2] || join(ROOT, "_site"));
const REPO = "https://github.com/juju35/ha-smart-comfort";
const RAW = "https://raw.githubusercontent.com/juju35/ha-smart-comfort/main";
const SITE = "https://juju35.github.io/homeassistant-projects/";
const COFFEE = "https://buymeacoffee.com/julienstep9";
const ACCENT = "#26a69a"; // the project's accent on the showcase site (projects.yaml)
const SCENE = ["mdiHomeThermometer", "mdiAirConditioner", "mdiFan"];

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const pathOf = (name) => {
  const d = mdi[name];
  if (!d) throw new Error(`Unknown icon ${name}`);
  return d;
};
const icon = (name, cls = "") =>
  `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="${pathOf(name)}"/></svg>`;
const slugify = (s) =>
  s
    .toLowerCase()
    .replace(/<[^>]+>/g, "")
    .replace(/&[a-z]+;/g, "")
    .replace(/[^\p{L}\p{N}\s-]/gu, "")
    .trim()
    .replace(/\s+/g, "-");

function frontMatter(text) {
  const m = text.match(/^---\n([\s\S]*?)\n---\n/);
  if (!m) throw new Error("Missing front matter");
  const data = {};
  for (const line of m[1].split("\n")) {
    const kv = line.match(/^(\w+):\s*(.*)$/);
    if (kv) data[kv[1]] = kv[2].replace(/^"(.*)"$/, "$1");
  }
  return { data, body: text.slice(m[0].length) };
}

function render(body) {
  const toc = [];
  const marked = new Marked({ gfm: true });
  marked.use({
    renderer: {
      heading({ tokens, depth }) {
        const html = this.parser.parseInline(tokens);
        const id = slugify(html);
        if (depth === 2) toc.push({ id, html });
        return `<h${depth} id="${id}">${html}<a class="hl" href="#${id}" aria-label="Link to this section">#</a></h${depth}>\n`;
      },
      image({ href, text }) {
        if (!href.startsWith("shot:")) return `<img src="${esc(href)}" alt="${esc(text)}" loading="lazy">`;
        const [name, width] = href.slice(5).split("|");
        const w = width ? ` width="${width}"` : "";
        return (
          `<span class="shot has-dark">` +
          `<img class="shot-light" src="${RAW}/screenshots/${name}.png" alt="${esc(text)}"${w} loading="lazy">` +
          `<img class="shot-dark" src="${RAW}/screenshots/${name}-dark.png" alt="${esc(text)}, dark theme"${w} loading="lazy">` +
          `</span>`
        );
      },
      blockquote({ tokens }) {
        const first = tokens[0];
        const m = first?.type === "paragraph" && first.raw.match(/^\[!(NOTE|TIP|WARNING|IMPORTANT|EXAMPLE|SUMMARY)\]\s*/);
        if (!m) return `<blockquote>${this.parser.parse(tokens)}</blockquote>\n`;
        first.raw = first.raw.slice(m[0].length);
        first.text = first.text.replace(/^\[!\w+\]\s*/, "");
        first.tokens = Lexer.lexInline(first.text);
        const kind = m[1].toLowerCase();
        const label = { note: "Note", tip: "Tip", warning: "Warning", important: "Important", example: "Example", summary: "In short" }[kind];
        return `<blockquote class="alert alert-${kind}"><p class="alert-title">${label}</p>${this.parser.parse(tokens)}</blockquote>\n`;
      },
      table(token) {
        const head = token.header.map((c) => `<th>${this.parser.parseInline(c.tokens)}</th>`).join("");
        const labels = token.header.map((c) => esc(c.text));
        const rows = token.rows
          .map(
            (r) =>
              `<tr>${r.map((c, i) => `<td data-label="${labels[i]}">${this.parser.parseInline(c.tokens)}</td>`).join("")}</tr>`,
          )
          .join("");
        return `<table class="stack"><thead><tr>${head}</tr></thead><tbody>${rows}</tbody></table>\n`;
      },
      code({ text, lang }) {
        return (
          `<div class="code-block"><pre><code class="language-${esc(lang || "text")}">${esc(text)}</code></pre>` +
          `<button class="icon-btn copy" type="button" aria-label="Copy" title="Copy">${icon("mdiContentCopy", "i-copy")}${icon("mdiCheck", "i-done")}</button></div>\n`
        );
      },
    },
  });
  const html = marked.parse(body);
  return { html, toc };
}

const scene = () => {
  const stars = [
    [740, 16, 1.3],
    [812, 34, 1],
    [880, 12, 1.2],
    [1010, 10, 1],
    [1110, 40, 1.1],
    [1186, 14, 1],
    [955, 30, 0.9],
  ];
  const [main, left, right] = SCENE;
  return (
    `<svg class="illus-art" viewBox="0 0 1200 90" preserveAspectRatio="xMaxYMax slice" aria-hidden="true" focusable="false">` +
    stars.map(([x, y, r]) => `<circle class="star" cx="${x}" cy="${y}" r="${r}"/>`).join("") +
    `<circle class="sun" cx="1080" cy="22" r="11"/>` +
    `<path class="hill" d="M620 84 Q760 58 880 70 T1090 60 T1200 64 V84 Z"/>` +
    `<path class="ink side" transform="translate(858 48) scale(1.5)" d="${pathOf(left)}"/>` +
    `<path class="ink main" transform="translate(918 18) scale(2.75)" d="${pathOf(main)}"/>` +
    `<path class="ink side" transform="translate(1010 48) scale(1.5)" d="${pathOf(right)}"/>` +
    `<rect class="ground" x="0" y="84" width="1200" height="6"/></svg>`
  );
};

const COFFEE_CUP = `<svg class="coffee-cup" aria-hidden="true" viewBox="0 0 24 24"><g fill="none" stroke="#0D0C22" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"><path d="M6.9 10.2 8.2 21.1c.1.6.5.9 1 .9h5.6c.5 0 .9-.3 1-.9l1.3-10.9" fill="#fff"/><path d="M7.4 12.6c1.6-.7 3.3.5 4.9-.1 1.4-.6 2.7-.6 4.1-.2L16.7 10.2H7.3Z" fill="#FFDD00" stroke="none"/><rect x="5.3" y="7.4" width="13.4" height="2.9" rx="1.45" fill="#FFDD00"/><path d="M8.4 7.3V5.6c0-.9 1.6-1.9 3.6-1.9s3.6 1 3.6 1.9v1.7" fill="#FFDD00"/></g></svg>`;

function page(p, pages) {
  const i = pages.indexOf(p);
  const prev = pages[i - 1];
  const next = pages[i + 1];
  const nav = pages
    .map(
      (q) =>
        `<a class="nav-item${q === p ? " active" : ""}" href="${q.href}"${q === p ? ' aria-current="page"' : ""}>` +
        `<span class="logo sm">${icon(q.icon)}</span><span class="nav-text"><b>${esc(q.title)}</b><span>${esc(q.subtitle)}</span></span></a>`,
    )
    .join("");
  const toc = p.toc.length > 1 ? `<nav class="toc" aria-label="On this page">${p.toc.map((t) => `<a class="chip neutral" href="#${t.id}">${t.html}</a>`).join("")}</nav>` : "";
  const pager =
    `<nav class="pager" aria-label="Previous and next page">` +
    (prev ? `<a class="btn ghost" href="${prev.href}">${icon("mdiChevronLeft")}${esc(prev.title)}</a>` : "<span></span>") +
    (next ? `<a class="btn" href="${next.href}">${esc(next.title)}${icon("mdiChevronRight")}</a>` : "") +
    `</nav>`;
  const title = p.order === 1 ? "Smart Comfort user manual" : `${p.title} · Smart Comfort user manual`;
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)}</title>
<meta name="description" content="${esc(p.subtitle)}">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(p.subtitle)}">
<meta property="og:type" content="website">
<meta property="og:image" content="${RAW}/screenshots/panel-overview.png">
<meta name="theme-color" content="#e9ecef" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#111315" media="(prefers-color-scheme: dark)">
<link rel="icon" href="${RAW}/custom_components/smart_comfort/brand/icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cookie&family=Roboto:wght@400;500;700&family=Roboto+Mono&display=swap">
<link rel="stylesheet" href="assets/site.css">
<script>{let t;try{t=localStorage.getItem("theme")}catch{}document.documentElement.dataset.theme=t==="light"||t==="dark"?t:matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"}</script>
</head>
<body style="--c:${ACCENT}">
<a class="skip-link" href="#main">Skip to content</a>
<header class="topbar">
  <div class="wrap bar">
    <button class="icon-btn menu-btn" id="menu-btn" type="button" aria-label="Pages" aria-expanded="false" aria-controls="side">${icon("mdiMenu")}</button>
    <a class="brand" href="./">
      <img class="brand-icon" src="${RAW}/custom_components/smart_comfort/brand/icon.png" alt="" width="32" height="32">
      <span class="brand-text"><b>Smart Comfort</b><span class="brand-sub"> user manual</span></span>
    </a>
    <nav class="actions">
      <a class="coffee-btn" href="${COFFEE}" target="_blank" rel="noopener" title="Buy me a coffee">${COFFEE_CUP}<span>Buy me a coffee</span></a>
      <a class="icon-btn" href="${REPO}" title="GitHub" aria-label="Smart Comfort on GitHub">${icon("mdiGithub")}</a>
      <button class="icon-btn" id="theme-toggle" type="button" aria-label="Theme: system" title="Theme: system" data-mode="auto">${icon("mdiThemeLightDark", "ic-auto")}${icon("mdiWhiteBalanceSunny", "ic-light")}${icon("mdiWeatherNight", "ic-dark")}</button>
    </nav>
  </div>
</header>
<div class="wrap layout">
  <aside class="side ha-card" id="side" aria-label="Pages">${nav}
    <a class="nav-item more" href="${SITE}projects/ha-smart-comfort/"><span class="logo sm">${icon("mdiHomeAssistant")}</span><span class="nav-text"><b>Home Assistant projects</b><span>Smart Comfort and the other ha-* projects</span></span></a>
  </aside>
  <main id="main" tabindex="-1">
    <article class="ha-card page">
      <div class="illus">${scene()}<div class="illus-row"><span class="logo">${icon(p.icon)}</span><div class="titles"><h1 class="name">${esc(p.title)}</h1><div class="sub">${esc(p.subtitle)}</div></div></div></div>
      <div class="md">${toc}${p.html}</div>
      <footer class="page-foot">${pager}<a class="edit muted" href="${REPO}/edit/main/docs/${p.file}">${icon("mdiPencilOutline")}Edit this page on GitHub</a></footer>
    </article>
  </main>
</div>
<button class="to-top icon-btn" id="to-top" type="button" aria-label="Back to top" title="Back to top">${icon("mdiArrowUp")}</button>
<footer class="wrap footer muted">
  <span>Smart Comfort is free and open source (<a href="${REPO}/blob/main/LICENSE">MIT</a>) · Part of the <a href="${SITE}">Home Assistant projects</a> of <a href="https://github.com/juju35">juju35</a></span>
  <span>Not affiliated with Home Assistant</span>
</footer>
<script src="assets/site.js"></script>
</body>
</html>
`;
}

const pages = readdirSync(SRC)
  .filter((f) => f.endsWith(".md"))
  .map((file) => {
    const { data, body } = frontMatter(readFileSync(join(SRC, file), "utf8"));
    const { html, toc } = render(body);
    const order = Number(data.order);
    const out = order === 1 ? "index.html" : file.replace(/\.md$/, ".html");
    return { file, out, href: order === 1 ? "./" : out, order, title: data.title, subtitle: data.subtitle, icon: data.icon, html, toc };
  })
  .sort((a, b) => a.order - b.order);

rmSync(OUT, { recursive: true, force: true });
mkdirSync(OUT, { recursive: true });
cpSync(join(SRC, "assets"), join(OUT, "assets"), { recursive: true });
for (const p of pages) writeFileSync(join(OUT, p.out), page(p, pages));
// Links between pages are written as "page.md" in the Markdown (so they also work on GitHub): point them to .html.
for (const p of pages) {
  const f = join(OUT, p.out);
  writeFileSync(
    f,
    readFileSync(f, "utf8").replace(/href="([\w-]+)\.md(#[\w-]+)?"/g, (_, name, hash = "") => {
      const target = pages.find((q) => q.file === `${name}.md`);
      if (!target) throw new Error(`${p.file}: link to a missing page ${name}.md`);
      return `href="${target.href}${hash}"`;
    }),
  );
}
writeFileSync(join(OUT, ".nojekyll"), "");
console.log(`User manual: ${pages.length} pages in ${OUT}`);
