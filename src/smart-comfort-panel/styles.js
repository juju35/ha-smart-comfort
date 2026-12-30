// ── Styles ──
export const STYLE = `
  :host {
    display: block;
    min-height: 100vh;
    background: transparent;
    color: var(--primary-text-color);
    font-family: var(--paper-font-body1_-_font-family, Roboto, sans-serif);
  }
  /* The top bar: the living room across the page (as on the ENT ONE panel); the tabs under it on the page background,
     sticky; the unsaved changes in a bar sticky at the bottom of the page */
  :host { --sc-accent: #21b7b6; }
  .topbar .shbanner { height: 90px; }
  /* The picture is 780 px wide: it slides under the edge on a narrower page, its own piece staying clear of the title. */
  .topbar .shhead { padding-left: 4px; right: auto; width: max(min(404px, 100cqw - 446px), 100cqw - 696px); }
  .topbar .shscene { width: 780px; right: clamp(-250px, 100cqw - 1100px, 0px); }
  .topbar .shtitle { font-size: 20px; }
  .hmenu { flex: none; color: inherit; }
  .hacts { position: absolute; z-index: 2; top: calc((100% - 10px) / 2 - 17px); right: 12px; display: flex; gap: 6px; }
  .hacts .icon-btn { width: 34px; height: 34px; padding: 0; border-radius: 50%; display: grid; place-items: center; box-sizing: border-box; text-decoration: none;
    color: #33506b; background: rgba(255, 255, 255, 0.55); box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.7); --mdc-icon-size: 20px; }
  .hacts .icon-btn:hover { background: rgba(255, 255, 255, 0.82); }
  .night .hacts .icon-btn { color: #fff; background: rgba(255, 255, 255, 0.12); box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.2); }
  :host([bare]) .topbar { display: none; }
  .tabs {
    display: flex;
    align-items: center;
    gap: 4px;
    padding: 0 12px;
    overflow-x: auto;
    background: var(--primary-background-color);
    border-bottom: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
    position: sticky;
    top: 0;
    z-index: 2;
  }
  .tablist { display: flex; gap: 4px; flex: 1; min-width: 0; }
  .tabmenu { display: none; color: var(--primary-text-color); }
  :host([bare]) .tabmenu { display: flex; }
  .tab {
    background: none;
    border: none;
    border-bottom: 2px solid transparent;
    color: var(--secondary-text-color);
    padding: 12px 12px 10px;
    font: inherit;
    font-size: 14px;
    font-weight: 500;
    cursor: pointer;
    white-space: nowrap;
  }
  .tab:hover { color: var(--primary-text-color); }
  .tab.active { color: var(--primary-text-color); border-bottom-color: var(--sc-accent); }
  .tab .cnt { display: inline-block; min-width: 18px; padding: 1px 5px; margin-left: 5px; border-radius: 9px; font-size: 11px; text-align: center; box-sizing: border-box;
    color: color-mix(in srgb, #f5a623 60%, var(--primary-text-color)); background: color-mix(in srgb, #f5a623 18%, transparent); }
  .savebar {
    position: sticky;
    bottom: 12px;
    z-index: 2;
    box-sizing: border-box;
    width: calc(100% - 32px);
    max-width: 1008px;
    margin: 0 auto 12px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    padding: 10px 14px;
    border-radius: 12px;
    background: var(--ha-card-background, var(--card-background-color, #fff));
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.18);
    border: 1px solid color-mix(in srgb, var(--primary-color) 40%, transparent);
  }
  .savebar[hidden] { display: none; }
  .dirty { flex: 1; min-width: 0; font-size: 14px; font-weight: 500; }
  /* A tab's header card (the picture is in the top bar): its controls at the right, under its name on a narrow screen */
  .tabhead { display: flex; flex-direction: column; gap: 12px; padding: 14px 16px; }
  .th-row { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; }
  .th-main { flex: 1 1 320px; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
  .th-help { font-size: 13px; line-height: 18px; color: var(--secondary-text-color); }
  .th-modes { display: flex; flex-direction: column; gap: 4px; }
  .tabhead .od-kpis, .tabhead .act-kpis { margin-top: 0; }
  .tabhead .act-kpis { grid-template-columns: repeat(4, minmax(92px, 1fr)); }
  @media (max-width: 700px) {
    .th-row > .shbadge { align-self: flex-start; }
    .th-main { flex-basis: calc(100% - 52px); }
    .th-row > .act-kpis { flex: 1 1 100%; grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
  /* Overview: room filter, switches, tiles of the chart */
  .summary.ov { display: flex; flex-direction: column; gap: 12px; }
  .filters { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
  .filters .grow { flex: 1; }
  .pill { display: inline-flex; align-items: center; gap: 6px; min-height: 30px; padding: 0 12px; border-radius: 18px; font: inherit; font-size: 13px; font-weight: 500; box-sizing: border-box; cursor: pointer;
    color: var(--secondary-text-color); background: transparent; border: 1px solid color-mix(in srgb, var(--primary-text-color, #212121) 18%, transparent); }
  .pill:not(.on):not(.part):hover { background: color-mix(in srgb, var(--sc-accent) 8%, transparent); border-color: color-mix(in srgb, var(--sc-accent) 40%, transparent); }
  .more { position: relative; }
  .more > summary { list-style: none; border-style: dashed; } .more > summary::-webkit-details-marker { display: none; }
  .more .pop { position: absolute; z-index: 3; top: calc(100% + 6px); left: 0; min-width: 200px; max-height: 300px; overflow: auto; padding: 8px; box-sizing: border-box;
    display: flex; flex-direction: column; gap: 4px; background: var(--card-background-color, #fff); border: 1px solid var(--divider-color, rgba(127,127,127,.3));
    border-radius: 12px; box-shadow: 0 8px 24px rgba(0, 0, 0, 0.14); }
  .pill { --mdc-icon-size: 16px; }
  .ctl > summary.pill { border-style: solid; } .ctl > summary.pill.on, .ctl > summary.pill.part { border-color: transparent; }
  .ctl .chev { --mdc-icon-size: 14px; margin-right: -4px; transition: transform .15s; } .ctl[open] .chev { transform: rotate(180deg); }
  .pill.part { color: color-mix(in srgb, #f5a623 60%, var(--primary-text-color)); background: color-mix(in srgb, #f5a623 14%, transparent); }
  .ctl .pop { left: auto; right: 0; min-width: 240px; }
  .crow { display: flex; align-items: center; gap: 10px; width: 100%; padding: 8px 10px; border: 0; border-radius: 8px; background: none; font: inherit; font-size: 13px;
    color: var(--primary-text-color); cursor: pointer; text-align: left; --mdc-icon-size: 18px; }
  .crow:hover { background: var(--secondary-background-color, rgba(127,127,127,.08)); }
  .crow > ha-icon { color: var(--secondary-text-color); } .crow.on > ha-icon { color: var(--success-color, #43a047); }
  .crow:disabled { opacity: .45; cursor: default; } .crow:disabled:hover { background: none; }
  .ctl .pop > .crow:first-child { margin-bottom: 2px; border-radius: 8px 8px 0 0; box-shadow: 0 1px 0 var(--divider-color, rgba(127,127,127,.3)); }
  .crow .cl { flex: 1; }
  .crow .knob { position: relative; width: 30px; height: 18px; border-radius: 9px; background: var(--divider-color, rgba(127,127,127,.35)); flex: none; transition: background .15s; }
  .crow .knob::after { content: ""; position: absolute; top: 2px; left: 2px; width: 14px; height: 14px; border-radius: 50%; background: #fff; transition: left .15s; box-shadow: 0 1px 2px rgba(0,0,0,.25); }
  .crow .knob.on { background: var(--success-color, #43a047); } .crow .knob.on::after { left: 14px; }
  .pill.on { color: color-mix(in srgb, var(--success-color, #43a047) 60%, var(--primary-text-color)); background: color-mix(in srgb, var(--success-color, #43a047) 14%, transparent); border-color: transparent; }
  /* Overview, as System Hub's Status tab: the score and the counts as tiles, the alerts by gain, the rooms by type. */
  .kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; }
  .kpi, .rtile, .prow { --c: var(--secondary-text-color); }
  .kpi.bad, .rtile.bad, .prow.bad, .gscore.bad, .dot.bad { --c: var(--error-color, #db4437); }
  .kpi.warn, .rtile.warn, .prow.warn, .gscore.warn, .dot.warn { --c: #f5a623; }
  .kpi.info, .rtile.info, .prow.info, .dot.info { --c: #2f80ed; }
  .kpi.good, .rtile.good, .gscore.good, .dot.good { --c: var(--success-color, #43a047); }
  .kpi { display: flex; align-items: center; gap: 12px; padding: 12px 14px; border-radius: 10px; min-width: 0;
    background: var(--secondary-background-color, rgba(127,127,127,.08)); }
  .kbadge { flex: none; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; --mdc-icon-size: 22px;
    color: var(--c); background: color-mix(in srgb, var(--c) 16%, transparent); }
  .ktxt { display: flex; flex-direction: column; min-width: 0; font-size: 13px; color: var(--secondary-text-color); }
  .ktxt b { font-size: 22px; font-weight: 500; line-height: 28px; color: var(--primary-text-color); white-space: nowrap; }
  .kpi.bad .ktxt b, .kpi.warn .ktxt b, .kpi:first-child .ktxt b { color: color-mix(in srgb, var(--c) 70%, var(--primary-text-color)); }
  .gapline { font-size: 13px; color: var(--secondary-text-color); }
  .gain { flex: none; font-size: 12px; font-weight: 600; padding: 2px 8px; border-radius: 10px; white-space: nowrap;
    color: color-mix(in srgb, var(--success-color, #43a047) 65%, var(--primary-text-color));
    background: color-mix(in srgb, var(--success-color, #43a047) 14%, transparent); }
  .prio .card-header .hint { margin-left: auto; font-size: 13px; font-weight: 400; text-transform: none; letter-spacing: 0; }
  .prow { display: flex; align-items: center; gap: 12px; padding: 8px 10px; margin-top: 8px; border-radius: 10px;
    background: color-mix(in srgb, var(--c) 9%, transparent); border: 1px solid color-mix(in srgb, var(--c) 22%, transparent); }
  .prow .alert-body { flex: 1; min-width: 0; }
  .act { flex: none; display: inline-flex; align-items: center; gap: 4px; min-height: 32px; padding: 0 12px; border-radius: 16px; cursor: pointer;
    font: inherit; font-size: 13px; font-weight: 500; --mdc-icon-size: 16px; background: transparent;
    border: 1px solid color-mix(in srgb, var(--primary-color) 60%, transparent); color: color-mix(in srgb, var(--primary-color) 40%, var(--primary-text-color)); }
  .act ha-icon { color: var(--primary-color); }
  .act.on, .act:hover { background: color-mix(in srgb, var(--primary-color) 12%, transparent); }
  .groups { display: grid; grid-template-columns: repeat(var(--gcols, 4), minmax(0, 1fr)); gap: 14px; align-items: start; }
  @media (max-width: 900px) { .groups { grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); } }
  .group { display: flex; flex-direction: column; gap: 8px; min-width: 0; }
  .gtitle { margin: 0; display: flex; align-items: center; gap: 8px; font-size: 15px; font-weight: 500; min-width: 0; }
  .gtitle .dot { flex: none; width: 8px; height: 8px; border-radius: 50%; background: var(--c, var(--secondary-text-color)); }
  .gname { flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .gscore { flex: none; font-size: 13px; font-weight: 700; padding: 1px 8px; border-radius: 10px;
    color: color-mix(in srgb, var(--c) 70%, var(--primary-text-color)); background: color-mix(in srgb, var(--c) 16%, transparent); }
  .gscore small { font-weight: 400; opacity: .7; }
  .rtile { all: unset; box-sizing: border-box; display: flex; align-items: flex-start; gap: 10px; padding: 10px 12px; border-radius: 10px; cursor: pointer;
    background: var(--ha-card-background, var(--card-background-color, #fff)); border: 1px solid var(--divider-color); }
  .rtile:hover { border-color: color-mix(in srgb, var(--c) 45%, transparent); }
  .rtile:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .rtile .kbadge { width: 36px; height: 36px; --mdc-icon-size: 20px; }
  .rtxt { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 1px; }
  .rname { font-size: 14px; font-weight: 500; }
  .rstate { font-size: 13px; color: color-mix(in srgb, var(--c) 70%, var(--primary-text-color)); overflow-wrap: anywhere; }
  .rtile.idle .rstate { color: var(--secondary-text-color); }
  .rdet { font-size: 12px; color: var(--secondary-text-color); }
  .rhold { align-self: flex-start; margin-top: 4px; font-size: 11px; padding: 1px 8px; border-radius: 9px;
    background: color-mix(in srgb, var(--primary-text-color) 8%, transparent); color: var(--secondary-text-color); }
  .rhold.boost { background: color-mix(in srgb, var(--primary-color) 14%, transparent); color: color-mix(in srgb, var(--primary-color) 50%, var(--primary-text-color)); }
  .rtile[aria-expanded="true"] { border-color: color-mix(in srgb, var(--c) 45%, transparent); }
  .rdetail { margin: -4px 0 0; padding: 8px 12px 10px; border-radius: 0 0 10px 10px; background: var(--secondary-background-color, rgba(127,127,127,.08)); font-size: 13px; }
  .rdetail .devices { margin-top: 0; border-top: 0; padding-top: 0; }
  .rdetail .device { flex-direction: column; gap: 0; }
  .rdetail .device-state { white-space: normal; }
  .rdetail .link { all: unset; margin-top: 8px; display: inline-block; color: var(--primary-color); cursor: pointer; font-size: 12px; }
  .rdetail .link:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .today-row { display: flex; align-items: center; gap: 12px; padding: 8px 10px; border-top: 1px solid var(--divider-color, rgba(127,127,127,.2)); font-size: 14px; }
  .today-row:first-of-type { margin-top: 8px; }
  .today-text { flex: 1; min-width: 0; }
  .today-row.sg { flex-wrap: wrap; gap: 8px; } .today-row.sg .today-text { flex-basis: 100%; }
  .rscore { flex: none; font-size: 12px; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
  /* Overview B: two columns (one on a narrow screen), the score ring, the group bars, my day, devices in action. */
  .ovb { display: grid; grid-template-columns: minmax(0, 1fr) 340px; gap: 16px; align-items: start; }
  @media (max-width: 960px) { .ovb { grid-template-columns: minmax(0, 1fr); } }
  .ovb-main, .ovb-side { display: flex; flex-direction: column; gap: 16px; min-width: 0; }
  .scorecard { display: flex; gap: 20px; align-items: center; }
  .ring { --c: var(--secondary-text-color); flex: none; width: 116px; height: 116px; border-radius: 50%; display: grid; place-items: center;
    background: conic-gradient(var(--c) calc(var(--p, 0) * 1%), color-mix(in srgb, var(--primary-text-color) 9%, transparent) 0); }
  .ring.bad { --c: var(--error-color, #db4437); } .ring.warn { --c: #f5a623; } .ring.good { --c: var(--success-color, #43a047); } .ring.info { --c: #2f80ed; }
  .ring-value { width: 92px; height: 92px; border-radius: 50%; display: grid; place-content: center; text-align: center; font-size: 30px; font-weight: 500;
    background: var(--ha-card-background, var(--card-background-color, #fff)); font-variant-numeric: tabular-nums; }
  .ring-value small { font-size: 12px; font-weight: 400; color: var(--secondary-text-color); }
  .score-body { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 8px; }
  .score-title { font-size: 20px; font-weight: 500; }
  .counts { display: flex; flex-wrap: wrap; gap: 6px; }
  .counts .kpi { padding: 2px 10px; border-radius: 12px; font-size: 13px; font-weight: 500; gap: 0;
    color: color-mix(in srgb, var(--c) 70%, var(--primary-text-color)); background: color-mix(in srgb, var(--c) 16%, transparent); }
  .gbars { display: grid; grid-template-columns: minmax(80px, 120px) 1fr 32px; gap: 6px 10px; align-items: center; font-size: 13px; }
  .gbar { --c: var(--secondary-text-color); height: 6px; border-radius: 3px; background: color-mix(in srgb, var(--primary-text-color) 9%, transparent); overflow: hidden; }
  .gbar.bad, .gbar-score.bad { --c: var(--error-color, #db4437); } .gbar.warn, .gbar-score.warn { --c: #f5a623; } .gbar.good, .gbar-score.good { --c: var(--success-color, #43a047); }
  .gbar > i { display: block; height: 100%; border-radius: 3px; background: var(--c); }
  .gbar-score { text-align: right; font-variant-numeric: tabular-nums; color: color-mix(in srgb, var(--c, currentColor) 70%, var(--primary-text-color)); }
  .card-header .grow { flex: 1; }
  .card-header .seg { display: inline-flex; gap: 6px; text-transform: none; letter-spacing: 0; }
  .card-header .more, .card-header .seg .pill { font-weight: 500; text-transform: none; letter-spacing: 0; }
  .rooms-card .groups { grid-template-columns: minmax(0, 1fr); gap: 16px; }
  .rooms-card .group { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 10px; }
  .rooms-card .gtitle, .rooms-card .rdetail { grid-column: 1 / -1; }
  .today .day-title { margin-top: 4px; }
  .dayline { position: relative; margin-top: 10px; padding-left: 18px; }
  .dayline::before { content: ""; position: absolute; left: 5px; top: 10px; bottom: 10px; width: 2px; background: var(--divider-color, rgba(127,127,127,.25)); }
  .dayline .today-row { position: relative; border-top: 0; padding: 6px 0; margin-top: 0; }
  .dayline .tdot { position: absolute; left: -17px; top: 12px; width: 10px; height: 10px; border-radius: 50%; background: #f5a623; }
  .dayline .today-row.auto .tdot { background: var(--primary-color); }
  .today > .gain { align-self: flex-start; margin-top: 8px; display: inline-block; }
  .active-list { display: flex; flex-direction: column; gap: 10px; margin-top: 4px; }
  .active-row { display: flex; flex-direction: column; gap: 2px; font-size: 14px; }
  .why { align-self: flex-start; font-size: 12px; padding: 2px 8px; border-radius: 9px; background: color-mix(in srgb, var(--primary-color) 12%, transparent);
    color: color-mix(in srgb, var(--primary-color) 45%, var(--primary-text-color)); }
  .active-card .switches { margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--divider-color, rgba(127,127,127,.2)); }
  .ybadge { all: unset; cursor: pointer; white-space: nowrap; flex: none; display: inline-flex; align-items: center; height: 26px; padding: 0 10px; margin-right: 4px; border-radius: 13px; font-size: 12px; font-weight: 500;
    color: inherit; background: rgba(255, 255, 255, .8); }
  .night .ybadge { background: rgba(40, 44, 58, .82); }
  .actb { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 16px; align-items: start; }
  .actb:has(> .actb-side:empty) { grid-template-columns: minmax(0, 1fr); } .actb-side:empty { display: none; }
  @media (max-width: 960px) { .actb { grid-template-columns: minmax(0, 1fr); } }
  .actb-side { display: flex; flex-direction: column; gap: 16px; min-width: 0; }
  .act-counts { font-weight: 400; color: var(--secondary-text-color); text-transform: none; letter-spacing: 0; }
  .act-kpis { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 8px; }
  .act-kpi { display: flex; flex-direction: column; padding: 8px 10px; border-radius: 10px; background: var(--secondary-background-color, rgba(127,127,127,.08)); }
  .act-kpi b { font-size: 22px; font-weight: 500; }
  .act-kpi.bad, .act-kpi.warn, .act-kpi.info { --c: #f5a623; background: color-mix(in srgb, var(--c) 16%, transparent); }
  .act-kpi.bad { --c: var(--error-color, #db4437); } .act-kpi.info { --c: #2f80ed; }
  .act-kpi.bad b, .act-kpi.warn b, .act-kpi.info b { color: color-mix(in srgb, var(--c) 60%, var(--primary-text-color)); }
  .act-kpi small { font-size: 12px; color: var(--secondary-text-color); }
  .act-top { display: grid; grid-template-columns: 1fr auto; gap: 6px 12px; margin-top: 8px; font-size: 13px; }
  .act-top b { font-weight: 500; color: var(--secondary-text-color); }
  /* Alerts tab: the alerts under way and the household mode, the kinds as a table, three cards below. */
  .alb-top { display: grid; grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr); gap: 16px; align-items: start; }
  .alb-bottom { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; align-items: start; }
  @media (max-width: 900px) { .alb-top, .alb-bottom { grid-template-columns: minmax(0, 1fr); } }
  .al-pill { padding: 4px 10px; border-radius: 14px; font-size: 13px; gap: 0;
    color: color-mix(in srgb, var(--c) 70%, var(--primary-text-color)); background: color-mix(in srgb, var(--c) 14%, transparent); }
  .al-head, .al-cols { display: grid; grid-template-columns: minmax(64px, 1fr) minmax(70px, .9fr) minmax(54px, .7fr) minmax(90px, 1.8fr) 34px; gap: 8px; align-items: center; }
  .al-head { padding: 8px 32px 4px calc(4px + 34px + 30%); font-size: 12px; color: var(--secondary-text-color); border-bottom: 1px solid var(--divider-color); }
  .al-head span:first-child { display: none; }
  .al-cols { flex: 1; min-width: 0; font-size: 13px; color: var(--secondary-text-color); }
  .al-cols.off { opacity: .55; }
  .section-head:has(.al-cols) .section-name { flex: 0 0 30%; overflow: hidden; text-overflow: ellipsis; }
  .al-prio { justify-self: start; padding: 1px 8px; border-radius: 9px; font-size: 12px; font-weight: 500; gap: 0;
    color: color-mix(in srgb, var(--c) 70%, var(--primary-text-color)); background: color-mix(in srgb, var(--c) 16%, transparent); }
  .al-on { justify-self: center; width: 26px; height: 14px; border-radius: 7px; background: var(--divider-color, rgba(127,127,127,.35)); position: relative; }
  .al-on::after { content: ""; position: absolute; top: 2px; left: 2px; width: 10px; height: 10px; border-radius: 50%; background: #fff; }
  .al-on.on { background: var(--success-color, #43a047); } .al-on.on::after { left: 14px; }
  @media (max-width: 600px) { .al-head { display: none; } .al-cols { display: none; } }
  .al-matrix { display: grid; grid-template-columns: 1fr repeat(3, 56px); gap: 6px 8px; margin-top: 8px; font-size: 13px; align-items: center; }
  .al-matrix b { font-size: 12px; font-weight: 500; color: var(--secondary-text-color); text-align: center; }
  .dot-cell { text-align: center; color: var(--secondary-text-color); } .dot-cell.on { color: var(--success-color, #43a047); }
  .card > .link { all: unset; margin-top: 8px; color: var(--primary-color); cursor: pointer; font-size: 13px; }
  .tl-group { grid-column: 1 / -1; margin-top: 6px; font-size: 11px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; color: var(--secondary-text-color); }
  .tl-bar.night_cooling .tl-seg { background: color-mix(in srgb, #2f80ed 55%, transparent); }
  .tl-bar.briefing .tl-seg { background: color-mix(in srgb, #f5a623 70%, transparent); min-width: 6px; }
  .sched-tariff { margin-top: 4px; padding: 0 8px; border-radius: 8px; font-size: 12px; line-height: 18px; background: color-mix(in srgb, var(--secondary-text-color) 12%, transparent); }
  .sched-tariff.expensive { color: #c62828; background: color-mix(in srgb, #e5484d 16%, transparent); font-weight: 500; }
  .sched-week { display: grid; grid-template-columns: repeat(auto-fill, minmax(96px, 1fr)); gap: 8px; margin-top: 8px; }
  .sched-mode { font-weight: 500; color: var(--primary-color) !important; } .sched-mode.auto { font-weight: 400; color: var(--secondary-text-color) !important; }
  .flood-item { margin-top: 8px; font-size: 14px; } .flood-item summary { cursor: pointer; font-weight: 500; }
  .flood-item .alert-meta { margin: 4px 0 0 18px; }
  .od-line { --c: var(--success-color, #43a047); display: flex; align-items: center; gap: 8px; margin-top: 8px; font-size: 14px; --mdc-icon-size: 20px; }
  .od-line ha-icon { color: var(--c); } .od-line.info { --c: #2f80ed; } .od-line.warn { --c: #f5a623; } .od-line.bad { --c: var(--error-color, #db4437); }
  .od-lines { display: flex; flex-wrap: wrap; gap: 6px 20px; } .od-lines .od-line { margin-top: 0; font-size: 13px; color: var(--secondary-text-color); }
  .od-kpis { display: grid; grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); gap: 8px; margin-top: 8px; }
  .od-days { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 8px; margin-top: 8px; }
  .od-day { --c: var(--secondary-text-color); display: flex; flex-direction: column; align-items: center; gap: 2px; padding: 8px 4px; border-radius: 10px;
    background: color-mix(in srgb, var(--c) 10%, transparent); font-size: 13px; text-transform: capitalize; }
  .od-day.warn { --c: #f5a623; } .od-day.info { --c: #2f80ed; } .od-day.good { --c: var(--success-color, #43a047); }
  .od-high { font-size: 20px; font-weight: 500; } .od-day small { color: var(--secondary-text-color); }
  .od-type { font-size: 11px; color: color-mix(in srgb, var(--c) 70%, var(--primary-text-color)); text-transform: none; text-align: center; }
  /* Settings and YAML, as in House Rules: cards with a tinted round icon and a bold title, a setting per row (label
     and help on the left, its control on the right), the file in a bar. */
  .setb-col { display: flex; flex-direction: column; gap: 20px; min-width: 0; }
  .hhead { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
  .hicon { display: inline-flex; align-items: center; justify-content: center; flex: none; width: 40px; height: 40px; border-radius: 50%; --mdc-icon-size: 22px;
    color: var(--sc-accent); background: color-mix(in srgb, var(--sc-accent) 14%, transparent); }
  .httl { font-size: 16px; font-weight: 600; }
  .hcard > p.shelp { margin: 0 0 4px; }
  .sctl { flex: 0 1 320px; min-width: 200px; display: flex; justify-content: flex-end; }
  .sctl > ha-selector { display: block; width: 100%; }
  .srows .srow:last-child, .sgroup-body .srow:last-child { border-bottom: 0; }
  .sgroup { border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12)); border-radius: 12px; margin: 12px 0 0; }
  .sgroup > summary { display: flex; align-items: center; gap: 10px; padding: 12px 16px; cursor: pointer; font-size: 14px; font-weight: 500; list-style: none; --mdc-icon-size: 20px; }
  .sgroup > summary::-webkit-details-marker { display: none; }
  .sgroup > summary::after { content: ""; margin-left: auto; width: 8px; height: 8px; border: solid var(--secondary-text-color); border-width: 0 2px 2px 0; transform: rotate(45deg); transition: transform .15s; }
  .sgroup[open] > summary::after { transform: rotate(-135deg); }
  .sgroup > summary > ha-icon { color: var(--secondary-text-color); }
  .sgroup-body { padding: 0 16px 4px; }
  .sgroup-body .sgroup { margin-bottom: 8px; }
  .srow-acts { display: flex; justify-content: flex-end; padding-top: 12px; }
  .srcbar { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; padding: 12px 14px; border-radius: 12px; background: rgba(var(--rgb-primary-text-color, 0, 0, 0), 0.04); }
  .srcbar .grow { flex: 1 1 200px; min-width: 0; }
  .srcbar code { font: 14px var(--code-font-family, monospace); overflow-wrap: anywhere; }
  .srcbar ha-icon { --mdc-icon-size: 16px; margin-right: 4px; vertical-align: -3px; }
  .spill { display: inline-flex; align-items: center; gap: 6px; padding: 2px 10px; border-radius: 12px; font-size: 12px; font-weight: 600; flex: none;
    color: color-mix(in srgb, var(--sc-accent) 55%, var(--primary-text-color)); background: color-mix(in srgb, var(--sc-accent) 14%, transparent); }
  .spill::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
  .spill.grey { color: var(--secondary-text-color); background: rgba(var(--rgb-primary-text-color, 0, 0, 0), 0.08); }
  .ystack { display: flex; flex-direction: column; gap: 12px; }
  .ybar { background: none; padding: 0; }
  .ynote { padding: 10px 14px; border-radius: 10px; font-size: 13px; background: rgba(var(--rgb-primary-text-color, 0, 0, 0), 0.05); }
  .ynote.bad { color: var(--error-color, #db4437); background: color-mix(in srgb, var(--error-color, #db4437) 10%, transparent); }
  .ynote .filters { margin-top: 8px; }
  .yfile { box-sizing: border-box; width: 100%; padding: 12px; border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12)); border-radius: 10px; resize: vertical;
    font: 13px/1.5 var(--code-font-family, monospace); color: var(--primary-text-color); background: var(--card-background-color, #fff); tab-size: 2; }
  .yfile:focus { outline: 2px solid color-mix(in srgb, var(--sc-accent) 50%, transparent); }
  .ytiles { grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); }
  .kpi.good .ktxt b { color: color-mix(in srgb, var(--c) 70%, var(--primary-text-color)); }
  .yacts, .yconfirm { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
  .yacts .grow, .yconfirm .grow { flex: 1 1 200px; }
  .ygrid { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 16px; align-items: start; }
  .ygrid .yfile { min-height: calc(100vh - 320px); }
  .yside { position: sticky; top: 12px; display: flex; flex-direction: column; gap: 16px; min-width: 0; }
  .yside .hcard { margin: 0; }
  .yside .hhead .ycnt { margin-left: auto; }
  .yside .hhead .ycnt::before { display: none; }
  .ykeys { display: flex; flex-direction: column; gap: 2px; }
  .ykey { display: flex; align-items: baseline; gap: 2px; padding: 6px 8px; border: 0; border-radius: 8px; background: none; color: var(--primary-text-color);
    font: inherit; text-align: left; cursor: pointer; }
  .ykey code { font: 13px var(--code-font-family, monospace); }
  .ykey.sub { padding: 4px 8px 4px 22px; font-size: 13px; color: var(--secondary-text-color); }
  .ykey .ycount { font-size: 12px; color: var(--secondary-text-color); }
  .ykey:hover, .ykey.on { background: color-mix(in srgb, var(--sc-accent) 12%, transparent); }
  .ykey:focus-visible { outline: 2px solid var(--sc-accent); outline-offset: -2px; }
  .yrow { margin-top: 0; padding: 10px 0; background: none; border: 0; border-radius: 0; border-bottom: 1px solid var(--divider-color, rgba(127, 127, 127, .2)); }
  .yrow:last-child { border-bottom: 0; }
  .yrow .alert-title { display: block; font: 13px var(--code-font-family, monospace); overflow-wrap: anywhere; }
  .yrow .alert-meta { overflow-wrap: anywhere; }
  .yrow .kbadge { width: 32px; height: 32px; --mdc-icon-size: 18px; }
  @media (max-width: 760px) { .ygrid { grid-template-columns: minmax(0, 1fr); } .yside { position: static; } .yplan { display: none; } }
  /* Rooms tab: the rooms on the left, the room's sheet and its sub-tabs on the right. */
  .roomb { display: grid; grid-template-columns: 240px minmax(0, 1fr); gap: 16px; align-items: start; }
  .card.room-list { display: flex; flex-direction: column; gap: 2px; padding: 8px; position: sticky; top: 64px; }
  /* One column: the list scrolls away with the page, else it would stay over the sheet under it. */
  @media (max-width: 900px) { .roomb { grid-template-columns: minmax(0, 1fr); } .card.room-list { position: static; } }
  .room-group { margin: 8px 8px 4px; font-size: 12px; font-weight: 600; letter-spacing: .04em; color: var(--secondary-text-color); }
  .room-pick { all: unset; box-sizing: border-box; cursor: pointer; display: flex; align-items: center; gap: 10px; min-height: 44px; padding: 6px 8px; border-radius: 10px; --mdc-icon-size: 20px; }
  .room-pick:hover { background: rgba(var(--rgb-primary-text-color, 0, 0, 0), 0.04); }
  .room-pick > ha-icon { color: var(--secondary-text-color); }
  .room-pick .rdet { font-weight: 500; color: color-mix(in srgb, #f5a623 55%, var(--primary-text-color)); }
  .rval { flex: none; font-size: 13px; color: var(--secondary-text-color); }
  .room-pick.on { background: color-mix(in srgb, var(--sc-accent) 16%, transparent); }
  .room-pick.on > ha-icon { color: color-mix(in srgb, var(--sc-accent) 70%, var(--primary-text-color)); }
  .room-pick:focus-visible { outline: 2px solid var(--primary-color); outline-offset: -2px; }
  .room-list .add { align-self: flex-start; margin: 8px 4px 4px; }
  .room-sheet { display: flex; flex-direction: column; gap: 12px; min-width: 0; }
  .room-sheet > .room-header { flex-wrap: wrap; gap: 8px; } .room-sheet > .od-kpis { margin-top: 0; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); }
  .room-title { display: inline-flex; align-items: center; gap: 8px; margin-right: 4px; font-size: 18px; font-weight: 500; text-transform: none; letter-spacing: 0; color: var(--primary-text-color); }
  .room-title ha-icon { color: var(--sc-accent); }
  .room-header .al-pill { padding: 2px 10px; font-size: 12px; font-weight: 500; text-transform: none; letter-spacing: 0; }
  .room-header .grow { flex: 1; }
  /* The sub-tabs read as tabs, as the filters of the activity do */
  .room-subtabs { display: flex; overflow-x: auto; scrollbar-width: none; border-bottom: 1px solid var(--divider-color); }
  .room-subtab { all: unset; flex: none; cursor: pointer; padding: 9px 10px; border-bottom: 2px solid transparent; font-size: 13px; font-weight: 500; color: var(--secondary-text-color); }
  .room-subtab:hover { color: var(--primary-text-color); }
  .room-subtab.on { color: var(--primary-text-color); border-bottom-color: var(--sc-accent); }
  .room-subtab:focus-visible { outline: 2px solid var(--primary-color); outline-offset: -2px; }
  /* A device: its line, then its settings once unfolded */
  .dev { border-bottom: 1px solid var(--divider-color); } .dev + .dev { margin-top: -12px; }
  .dev-head { all: unset; box-sizing: border-box; width: 100%; cursor: pointer; display: flex; flex-wrap: wrap; align-items: center; gap: 6px 12px; min-height: 52px; padding: 8px 4px; }
  .dev-head:hover { background: rgba(var(--rgb-primary-text-color, 0, 0, 0), 0.03); }
  .dev-head:focus-visible { outline: 2px solid var(--primary-color); outline-offset: -2px; }
  .dev-head > ha-icon { color: var(--secondary-text-color); } .dev-head .why { align-self: center; }
  .dev-name { flex: 1; min-width: 0; font-size: 14px; font-weight: 500; overflow-wrap: anywhere; }
  .dev .device-item { margin: 4px 0 12px; }
  .room-tab.section-body { padding: 4px 0 0; }
  .act-kpi.airing.open, .act-kpi.airing.keep_open { background: color-mix(in srgb, var(--success-color, #43a047) 14%, transparent); }
  .act-kpi.airing.close { background: color-mix(in srgb, #f5a623 18%, transparent); }
  .ybadge:focus-visible { outline: 2px solid currentColor; outline-offset: 2px; }
  @media (max-width: 600px) { .topbar .shscene { display: none; } .topbar .shhead { right: 96px; width: auto; } }
  .content { max-width: 1040px; margin: 0 auto; padding: 16px; display: flex; flex-direction: column; gap: 16px; }
  .card {
    background: var(--ha-card-background, var(--card-background-color, #fff));
    border-radius: var(--ha-card-border-radius, 12px);
    border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color));
    box-shadow: var(--ha-card-box-shadow, none);
    padding: 16px;
  }
  .card-header { display: flex; align-items: center; gap: 10px; font-size: 18px; margin-bottom: 12px; }
  .card-header > ha-icon { color: var(--primary-color); }
  /* Activity tab: the filters, then the lines by day, a time column on the right */
  .act-tools { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; margin: -4px 0 4px; }
  /* The kind filter reads as tabs: grey text without an outline, the active one underlined (no filled pill). */
  .seg { display: inline-flex; max-width: 100%; overflow-x: auto; scrollbar-width: none; gap: 2px; }
  .seg button { border: 0; border-bottom: 2px solid transparent; background: none; color: var(--secondary-text-color); font: inherit; font-size: 13px; font-weight: 500;
                padding: 6px 10px; cursor: pointer; white-space: nowrap; }
  .seg button:hover { color: var(--primary-text-color); }
  .seg button[aria-checked="true"] { color: var(--primary-text-color); border-bottom-color: var(--sc-accent); }
  .seg button:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 1px; }
  .act-room { font: inherit; font-size: 13px; color: inherit; padding: 6px 10px; border-radius: 8px; max-width: 100%;
              border: 1px solid var(--divider-color, rgba(127,127,127,.3)); background: var(--secondary-background-color, transparent); }
  .act-room option { color: initial; }
  .act-day { margin-top: 12px; }
  .act-date { padding: 6px 0; font-size: 12px; font-weight: 500; color: var(--secondary-text-color);
              border-bottom: 1px solid var(--divider-color, rgba(127,127,127,.2)); margin-bottom: 4px; }
  .act-row { display: flex; align-items: flex-start; gap: 12px; padding: 8px 6px; border-radius: 8px; }
  .act-row[data-entity] { cursor: pointer; }
  .act-row[data-entity]:hover { background: var(--secondary-background-color, rgba(127,127,127,.08)); }
  .act-row:focus-visible { outline: 2px solid var(--primary-color); outline-offset: -2px; }
  .act-icon { flex: none; width: 32px; height: 32px; overflow: hidden; border-radius: 50%; display: grid; place-items: center; --mdc-icon-size: 18px;
              color: var(--primary-color); background: color-mix(in srgb, var(--primary-color) 12%, transparent); }
  .act-row.k-failed .act-icon, .act-row.critical .act-icon { color: var(--error-color, #db4437); background: color-mix(in srgb, var(--error-color, #db4437) 12%, transparent); }
  .act-row.warning .act-icon { color: var(--warning-color, #ffa600); background: color-mix(in srgb, var(--warning-color, #ffa600) 14%, transparent); }
  .act-main { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
  .act-what { font-size: 14px; overflow-wrap: anywhere; }
  .act-detail { font-size: 13px; color: var(--secondary-text-color); white-space: pre-line; overflow-wrap: anywhere; }
  .act-room-name { font-size: 12px; color: var(--secondary-text-color); }
  .act-time { flex: none; font-size: 12px; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; padding-top: 2px; }
  .act-empty { padding: 20px 4px; color: var(--secondary-text-color); }
  .card-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--divider-color); }
  /* No filled button (ha-* charter): an outline on a see-through face; the main action of a block shows by its
     accent outline and text. */
  .btn {
    font: inherit;
    font-size: 13px;
    font-weight: 500;
    padding: 8px 14px;
    min-height: 34px;
    border-radius: 18px;
    box-sizing: border-box;
    border: 1px solid color-mix(in srgb, var(--primary-text-color, #212121) 18%, transparent);
    background: transparent;
    color: var(--primary-text-color);
    cursor: pointer;
  }
  .btn:not(:disabled):hover { background: color-mix(in srgb, var(--sc-accent) 8%, transparent); border-color: color-mix(in srgb, var(--sc-accent) 40%, transparent); }
  .btn:disabled { opacity: 0.6; cursor: default; }
  .btn.add { align-self: flex-start; }
  .btn.small { margin-top: 4px; padding: 6px 12px; min-height: 0; font-size: 13px; }
  .icon-btn {
    background: none;
    border: none;
    color: var(--secondary-text-color);
    cursor: pointer;
    padding: 6px;
    border-radius: 50%;
    display: inline-flex;
  }
  .icon-btn:hover { background: rgba(var(--rgb-primary-text-color, 0, 0, 0), 0.06); color: var(--primary-color); }
  .banner { padding: 12px 16px; border-radius: 10px; font-size: 14px; line-height: 1.4; }
  .banner.info { background: rgba(var(--rgb-info-color, 3, 155, 229), 0.12); }
  .banner.error { background: rgba(var(--rgb-error-color, 219, 68, 55), 0.14); color: var(--error-color); }
  .banner.success { background: rgba(var(--rgb-success-color, 67, 160, 71), 0.14); }
  .banner .note { margin-top: 6px; font-weight: 500; }
  .srcbar .sstatus { font-size: 12px; color: var(--secondary-text-color); }
  .srcbar .sstatus.bad { color: var(--error-color); }
  .srow { display: flex; flex-wrap: wrap; gap: 16px; align-items: center; padding: 14px 0; border-bottom: 1px solid var(--divider-color, rgba(0, 0, 0, 0.08)); }
  .srow:last-child { border-bottom: 0; }
  .stext { flex: 1 1 300px; min-width: 0; }
  .sname { font-size: 14px; font-weight: 600; }
  .shelp { font-size: 12px; color: var(--secondary-text-color); line-height: 1.4; }
  .shelp.note { margin: 4px 0 0; font-weight: 500; color: var(--primary-text-color); }
  .pill.info { background: rgba(var(--rgb-primary-color, 3, 169, 244), 0.14); color: var(--primary-color); }
  .sw { position: relative; display: inline-block; width: 40px; height: 24px; flex: none; }
  .sw input { position: absolute; inset: 0; opacity: 0; margin: 0; cursor: pointer; }
  .sw span { position: absolute; inset: 0; border-radius: 12px; background: var(--disabled-color, #bdbdbd); pointer-events: none; }
  .sw span::after { content: ""; position: absolute; top: 3px; left: 3px; width: 18px; height: 18px; border-radius: 50%; background: #fff; box-shadow: 0 1px 2px rgba(0, 0, 0, 0.2); transition: left 0.15s; }
  .sw input:checked + span { background: var(--primary-color); }
  .sw input:checked + span::after { left: 19px; }
  .sw input:focus-visible + span { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .btn.primary { border-color: color-mix(in srgb, var(--sc-accent) 60%, transparent); color: color-mix(in srgb, var(--sc-accent) 40%, var(--primary-text-color, #212121)); }
  .card.conflict { box-shadow: 0 0 0 2px var(--warning-color, #f59e0b); }
  .cgrid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; margin-top: 10px; }
  .cbox { padding: 10px 12px; border-radius: 10px; min-width: 0; }
  .cbox.file { background: rgba(var(--rgb-warning-color, 245, 158, 11), 0.14); }
  .cbox.panel { background: rgba(var(--rgb-primary-color, 3, 169, 244), 0.12); }
  .cbox .ctitle { font-size: 12px; font-weight: 600; margin-bottom: 4px; }
  .cbox pre { margin: 0; font: 13px/1.5 var(--code-font-family, monospace); white-space: pre-wrap; word-break: break-word; }
  .cactions { display: flex; flex-wrap: wrap; gap: 8px; justify-content: flex-end; margin-top: 12px; }
  .banner .retry { margin-left: 8px; font: inherit; font-size: 13px; font-weight: 500; color: var(--primary-text-color); background: transparent; box-sizing: border-box;
                   border: 1px solid color-mix(in srgb, var(--primary-text-color, #212121) 18%, transparent); border-radius: 18px; padding: 2px 12px; cursor: pointer; }
  .banner .retry:hover { background: color-mix(in srgb, var(--sc-accent) 8%, transparent); border-color: color-mix(in srgb, var(--sc-accent) 40%, transparent); }
  .summary { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; }
  .tile {
    font: inherit;
    text-align: left;
    color: inherit;
    background: var(--ha-card-background, var(--card-background-color, #fff));
    border: 1px solid var(--divider-color);
    border-radius: 10px;
    padding: 14px;
    display: grid;
    grid-template-columns: auto 1fr;
    grid-template-rows: auto auto;
    column-gap: 12px;
    align-items: center;
  }
  button.tile { cursor: pointer; }
  .tile ha-icon { grid-row: span 2; color: var(--primary-color); --mdc-icon-size: 28px; }
  .tile.off ha-icon { color: var(--disabled-text-color, var(--secondary-text-color)); }
  .tile-value { font-size: 22px; font-weight: 500; }
  .tile-value:empty { display: none; }
  .tile-label { font-size: 13px; color: var(--secondary-text-color); }
  .alert { display: flex; align-items: flex-start; gap: 12px; padding: 10px 0; border-top: 1px solid var(--divider-color); }
  .alert:first-of-type { border-top: none; }
  .alert .kind { color: var(--warning-color, #ffa600); margin-top: 2px; }
  .alert .kind.too_cold, .alert .kind.window_open_cold { color: var(--info-color, #039be5); }
  .alert .kind.co2_high, .alert .kind.can_close, .alert .kind.humidity_high, .alert .kind.ventilate,
  .alert .kind.noise_high, .alert .kind.noisy_outside, .alert .kind.bad_air_outside { color: var(--primary-color); }
  .alert .kind.condensation_risk, .alert .kind.air_to_dry, .alert .kind.tank_full { color: var(--info-color, #039be5); }
  .alert .kind.heating_fault, .alert .kind.pellets_low { color: var(--warning-color, #ffa600); }
  .alert .kind.close_windows { color: var(--error-color); }
  .alert-body { flex: 1; min-width: 0; }
  .alert-title { font-weight: 500; }
  .alert-meta { font-size: 13px; color: var(--secondary-text-color); margin-top: 2px; }
  .badges { display: flex; gap: 6px; margin-top: 4px; flex-wrap: wrap; }
  .badge { font-size: 12px; padding: 1px 8px; border-radius: 10px; border: 1px solid var(--divider-color); color: var(--secondary-text-color); }
  .row-actions { display: flex; gap: 2px; }
  .empty { color: var(--secondary-text-color); padding: 8px 0; }
  .devices { margin-top: 10px; border-top: 1px solid var(--divider-color); padding-top: 8px; display: flex; flex-direction: column; gap: 4px; }
  .device { display: flex; justify-content: space-between; gap: 8px; font-size: 13px; }
  .device-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .device-state { color: var(--secondary-text-color); white-space: nowrap; }
  .last-title { font-weight: 500; }
  .last-message { white-space: pre-line; margin-top: 4px; }
  .room-header { justify-content: space-between; margin-bottom: 0; gap: 12px; }
  .room-summary { flex: 1; display: flex; flex-wrap: wrap; align-items: center; gap: 10px; color: var(--secondary-text-color); font-size: 13px; }
  .summary-item { display: inline-flex; align-items: center; gap: 2px; }
  .summary-item ha-icon { --mdc-icon-size: 18px; }
  .badge.new { color: var(--primary-color); border-color: var(--primary-color); }
  .room-toggle { display: flex; align-items: center; gap: 6px; background: none; border: none; color: inherit; font: inherit; font-size: 18px; cursor: pointer; padding: 0; }
  .room-toggle ha-icon { color: var(--secondary-text-color); }
  .room-toggle .room-icon { color: var(--primary-color); margin: 0 2px 0 -2px; }
  .subheader { font-size: 14px; font-weight: 500; color: var(--secondary-text-color); margin: 18px 0 8px; text-transform: uppercase; letter-spacing: 0.04em; }
  .help { font-size: 13px; color: var(--secondary-text-color); margin: -4px 0 8px; }
  /* Seasonal targets: a row per room type, < (too cold) / > (too hot) and the value in °C. */
  .seasonal-table { display: grid; grid-template-columns: minmax(0, 1.3fr) repeat(3, minmax(0, 1fr)); gap: 6px 8px; align-items: center; margin: 12px 0 6px; }
  .seasonal-table.off { opacity: .5; }
  .seasonal-table .h { font-size: 12px; color: var(--secondary-text-color); font-weight: 500; }
  .seasonal-table .t { font-size: 14px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .seasonal-table .cell { display: flex; align-items: center; gap: 3px; min-width: 0; padding: 4px 8px; border: 1px solid var(--divider-color); border-radius: 8px; }
  .seasonal-table .cell:focus-within { border-color: var(--primary-color); }
  .seasonal-table .op, .seasonal-table .u { font-size: 12px; color: var(--secondary-text-color); }
  .seasonal-table input { width: 100%; min-width: 0; border: 0; outline: 0; background: none; color: var(--primary-text-color); font: inherit; font-size: 14px; -moz-appearance: textfield; }
  .seasonal-table input::-webkit-inner-spin-button, .seasonal-table input::-webkit-outer-spin-button { -webkit-appearance: none; margin: 0; }
  .seasonal-note { margin: 4px 0 0; font-size: 12px; }
  .section-title { display: flex; align-items: center; gap: 8px; font-size: 20px; margin: 28px 0 8px; }
  .section-title ha-icon { color: var(--secondary-text-color); }
  .discover { display: flex; align-items: center; gap: 16px; }
  .discover-text { flex: 1; font-size: 14px; color: var(--secondary-text-color); line-height: 1.4; }
  @media (max-width: 600px) { .discover { flex-direction: column; align-items: flex-start; } }
  .device-item { display: flex; align-items: flex-start; gap: 4px; margin-bottom: 8px; }
  .device-item ha-form { flex: 1; }
  .device-item.slot { border: 1px solid var(--divider-color); border-radius: 12px; padding: 12px 4px 12px 12px; }
  .link { background: none; border: none; padding: 0; font: inherit; color: var(--primary-color); cursor: pointer; }
  .discover-more { margin-top: 8px; }
  /* Sections of a room and alert kinds: a line that opens, with a summary of what it holds */
  .sections { display: flex; flex-direction: column; margin-top: 12px; border-top: 1px solid var(--divider-color); }
  .section { border-bottom: 1px solid var(--divider-color); }
  .card > .section:last-child { border-bottom: none; }
  .section-head {
    width: 100%; display: flex; align-items: center; gap: 12px; padding: 12px 4px; background: none; border: none;
    font: inherit; color: inherit; cursor: pointer; text-align: left;
  }
  .section-head:hover { background: rgba(var(--rgb-primary-text-color, 0, 0, 0), 0.03); }
  .section-head > ha-icon { color: var(--secondary-text-color); --mdc-icon-size: 22px; }
  .section.open .section-head > ha-icon:first-child { color: var(--primary-color); }
  .section-name { font-size: 15px; font-weight: 500; white-space: nowrap; }
  .section-summary {
    flex: 1; min-width: 0; text-align: right; font-size: 13px; color: var(--secondary-text-color);
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .section-head .chevron { color: var(--secondary-text-color); }
  .section-body { padding: 4px 4px 16px 38px; display: flex; flex-direction: column; gap: 12px; }
  .section-body .help { margin: 0; }
  .section-body .subheader { margin: 8px 0 0; }
  .device-item { margin-bottom: 0; }
  /* "+ Something" for what isn't set yet */
  .add-chips { display: flex; flex-wrap: wrap; gap: 8px; }
  .add-chip {
    display: inline-flex; align-items: center; gap: 4px; padding: 5px 12px 5px 8px; border-radius: 16px;
    border: 1px dashed var(--divider-color); background: none; font: inherit; font-size: 13px;
    color: var(--primary-color); cursor: pointer;
  }
  .add-chip ha-icon { --mdc-icon-size: 18px; }
  .add-chip:hover { background: rgba(var(--rgb-primary-color, 3, 169, 244), 0.08); border-style: solid; }
  /* Schedule */
  .timeline { display: grid; grid-template-columns: minmax(120px, max-content) 1fr; gap: 10px 14px; align-items: center; margin-top: 8px; }
  .tl-scale { position: relative; height: 16px; font-size: 11px; color: var(--secondary-text-color); }
  .tl-tick { position: absolute; transform: translateX(-50%); }
  .tl-tick:first-child { transform: none; }
  .tl-tick:last-child { transform: translateX(-100%); }
  .tl-label { display: flex; align-items: center; gap: 8px; font-size: 14px; }
  .tl-label ha-icon { --mdc-icon-size: 20px; color: var(--secondary-text-color); }
  .tl-bar { position: relative; height: 22px; border-radius: 11px; background: rgba(var(--rgb-primary-text-color, 0, 0, 0), 0.06); overflow: hidden; }
  .tl-bar.unset::after { content: "–"; position: absolute; left: 10px; top: 1px; font-size: 13px; color: var(--secondary-text-color); }
  .tl-seg { position: absolute; top: 0; bottom: 0; background: var(--primary-color); opacity: 0.85; }
  .tl-bar.quiet .tl-seg { background: var(--info-color, #039be5); }
  .tl-bar.night .tl-seg { background: #5c6bc0; }
  .tl-bar.morning .tl-seg { background: var(--warning-color, #ffa600); }
  .tl-bar.boost .tl-seg { background: var(--success-color, #43a047); }
  .tl-bar.displays .tl-seg { background: #78909c; }
  .tl-bar.tariff .tl-seg { background: #e5484d; }
  .tl-bar.tariff .tl-seg.ahead { background: repeating-linear-gradient(135deg, color-mix(in srgb, #e5484d 45%, transparent) 0 4px, transparent 4px 8px); }
  .tl-now { position: absolute; top: -2px; bottom: -2px; width: 2px; background: var(--error-color, #db4437); }
  .sched-row { padding: 12px 0; border-top: 1px solid var(--divider-color); }
  .card-header + .sched-row { border-top: none; padding-top: 0; }
  .sched-head { display: flex; align-items: center; gap: 10px; font-size: 15px; font-weight: 500; margin-bottom: 4px; }
  .sched-head ha-icon { color: var(--primary-color); }
  .sched-row .help { margin: 0 0 8px; }
  @media (max-width: 600px) {
    .content { padding: 12px; }
    /* A room's or outdoor place's name and its actions on the first line, what it holds on the next one. */
    .room-header { flex-wrap: wrap; row-gap: 6px; }
    .room-summary { order: 3; flex-basis: 100%; }
    .section-body { padding-left: 4px; }
    .section-summary { display: none; }
    .section-name { flex: 1; }
    .timeline { grid-template-columns: 1fr; gap: 4px; }
    .tl-scale { display: none; }
    .tl-bar { margin-bottom: 8px; }
  }
    /* Not clipped: the overview's popovers (device control, + N OK) open past the card; the banner rounds its own corners. */
    .shtop { padding:0; overflow:visible; }
    .shtop > .shbanner:first-child { border-top-left-radius:inherit; border-top-right-radius:inherit; }
    .shbanner { position:relative; height:90px; overflow:hidden; color:#1d2733; background:var(--sh-wall); --sh-sub:#4a5a6c; container-type:inline-size; }
    .shbanner.night { color:#fff; --sh-sub:rgba(255,255,255,.78); }
    .shscene { position:absolute; bottom:10px; height:80px; }
    .shground { position:absolute; left:0; right:0; bottom:0; height:10px; background:repeating-linear-gradient(90deg, #c99a6b 0 38px, #b98a5c 38px 40px); box-shadow:inset 0 2px 0 #a97c50; }
    .night .shground { background:repeating-linear-gradient(90deg, #4a3a2c 0 38px, #3e3024 38px 40px); box-shadow:inset 0 2px 0 #5c4836; }
    .shhead { position:absolute; z-index:1; left:0; top:0; bottom:10px; right:calc(min(360px, 46%) + 4px); padding:6px 12px; box-sizing:border-box;
              display:flex; align-items:center; gap:10px; min-width:0; }
    .shbadge { width:40px; height:40px; flex:none; border-radius:50%; display:grid; place-items:center; --mdc-icon-size:24px; color:var(--tone);
               background:rgba(255,255,255,.62); box-shadow:inset 0 0 0 1px color-mix(in srgb, var(--tone) 24%, transparent); }
    .night .shbadge { background:rgba(255,255,255,.12); color:color-mix(in srgb, var(--tone) 78%, #fff); box-shadow:inset 0 0 0 1px rgba(255,255,255,.14); }
    .shtitles { flex:1; min-width:0; display:flex; flex-direction:column; gap:2px; }
    .shtrow { display:flex; align-items:center; gap:8px; min-width:0; }
    .shtitle { flex:0 1 auto; min-width:0; font-size:16px; font-weight:500; line-height:1.25; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .shpill { flex:none; display:inline-flex; align-items:center; gap:5px; padding:1px 8px; border-radius:10px; font-size:12px; font-weight:500; line-height:16px;
              white-space:nowrap; max-width:60%; overflow:hidden; text-overflow:ellipsis;
              background:color-mix(in srgb, var(--tone) 16%, transparent); color:color-mix(in srgb, var(--tone) 60%, var(--primary-text-color, #1f2328)); }
    .shpill::before { content:""; flex:none; width:7px; height:7px; border-radius:50%; background:var(--tone); }
    .night .shpill { background:color-mix(in srgb, var(--tone) 22%, rgba(255,255,255,.12)); color:color-mix(in srgb, var(--tone) 55%, #fff); }
    .shsub { font-size:13px; line-height:18px; color:var(--sh-sub); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .idle { --tone:#8a96a6; }
    @container (max-width:700px) { .shscene { display:none; } .topbar .shhead { width:auto; right:96px; } }
    .shtop .subtabs { gap:4px; padding:0 12px; border-bottom:1px solid var(--divider-color, rgba(127,127,127,.2)); overflow-x:auto; flex-wrap:nowrap; }
    .shtop .subtab { min-height:0; padding:8px 10px; border:0; border-bottom:2px solid transparent; border-radius:6px 6px 0 0; margin-bottom:-1px;
                     background:none; color:var(--secondary-text-color); font-size:13px; font-weight:500; white-space:nowrap; gap:6px; --mdc-icon-size:16px; }
    .shtop .subtab:hover { color:var(--primary-text-color); border-color:transparent; }
    .shtop .subtab.active { color:var(--primary-text-color); background:none; border-bottom-color:var(--primary-color); }
    .shtop .subtab.active ha-icon { color:var(--primary-color); }
    .shtop .subdot { width:6px; height:6px; }
    .shscene .sh-blink { animation:sh-bl 1.2s steps(2) infinite; }
    .shscene .sh-fade { animation:sh-bl 1.6s ease-in-out infinite; }
    .shscene .sh-leaf { transform-box:fill-box; transform-origin:50% 100%; animation:sh-sway 4s ease-in-out infinite; }
    .shscene .sh-float { animation:sh-float 3s ease-in-out infinite; }
    .shscene :is(.sh-rot, .sh-rot-fast, .sh-ring) { transform-box:fill-box; transform-origin:center; }
    .shscene .sh-ring { transform-origin:50% 0; animation:sh-ring 1.2s ease-in-out infinite; }
    .shscene .sh-rot { animation:sh-spin 9s linear infinite; }
    .shscene .sh-rot-fast { animation:sh-spin 1.4s linear infinite; }
    @keyframes sh-bl { 50% { opacity:.2; } }
    @keyframes sh-sway { 0%, 100% { transform:rotate(-4deg); } 50% { transform:rotate(4deg); } }
    @keyframes sh-ring { 0%, 100% { transform:rotate(-9deg); } 50% { transform:rotate(9deg); } }
    @keyframes sh-spin { to { transform:rotate(360deg); } }
    @keyframes sh-float { 50% { transform:translateY(-3px); } }
    @media (prefers-reduced-motion: reduce) { .shscene * { animation:none !important; } }

    /* Charter: the header card's body, filled tiles with a round tinted icon, centred icons */
    ha-icon { display:inline-flex; align-items:center; justify-content:center; flex:none; line-height:0; }
    .shbody { display:flex; flex-direction:column; gap:12px; padding:12px 16px 16px; }
    .shbody > .card { border:0; padding:0; background:none; box-shadow:none; }
    .summary { gap:10px; grid-template-columns:repeat(auto-fill, minmax(160px, 1fr)); }
    .tile { background:color-mix(in srgb, var(--primary-text-color) 5%, transparent); border:0; border-radius: 10px; padding:10px 12px; min-height:56px; box-sizing:border-box; }
    button.tile:hover { background:color-mix(in srgb, var(--primary-color) 10%, transparent); }
    .tile > ha-icon { width:36px; height:36px; border-radius:50%; --mdc-icon-size:20px;
                      background:color-mix(in srgb, var(--primary-color) 14%, transparent); }
    .tile.off > ha-icon { background:color-mix(in srgb, var(--disabled-text-color, #9e9e9e) 16%, transparent); }
    .tile-value { font-size:18px; line-height:1.2; }
    .tile-label { font-size:12px; line-height:1.3; }
    .tile-value:empty + .tile-label { grid-row:span 2; font-size:13px; color:var(--primary-text-color); }
    .card-header { font-size:13px; font-weight:600; letter-spacing:.06em; text-transform:uppercase; color:var(--secondary-text-color); }
    .card-header > ha-icon { --mdc-icon-size:20px; }
`;
