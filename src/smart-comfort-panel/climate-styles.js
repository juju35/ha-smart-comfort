// ── Climate tab: its styles ──
// The tones of a measure (t-…): its bar, its value and the tint of its room.
export const SMART_COMFORT_CLIMATE_CSS = `
  .t-good { --clt: #43a047; } .t-warn { --clt: #f5a623; } .t-bad { --clt: #e5484d; } .t-info { --clt: #2f80ed; }
  .t-heat { --clt: #ef6c35; } .t-sun { --clt: #e9b010; } .t-plain { --clt: #8fa65a; } .t-idle { --clt: #9aa4b0; }
  .clim { display: grid; grid-template-columns: minmax(0, 1fr) 320px; gap: 16px; align-items: start; }
  .clim .card { margin: 0; }
  .clim-picks { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
  .clim-pick.on { color: color-mix(in srgb, var(--sc-accent) 60%, var(--primary-text-color)); background: color-mix(in srgb, var(--sc-accent) 16%, transparent); }
  .clim-cut { position: relative; width: 100%; max-width: 860px; margin: 0 auto; }
  .clim-cut:empty { aspect-ratio: 1.1; border-radius: 10px; background: color-mix(in srgb, var(--primary-text-color) 5%, transparent); }
  .clim-sheet { scroll-margin-top: calc(76px + var(--ph-t, 0px)); }
  .clim-cut > svg { display: block; width: 100%; height: 100%; border-radius: 10px; }
  .clim-room, .clim-water, .clim-more { all: unset; position: absolute; box-sizing: border-box; display: flex; justify-content: center; align-items: flex-start; padding: 4px; }
  .clim-room, .clim-water { cursor: pointer; }
  .clim-room { background: color-mix(in srgb, var(--clt) 24%, transparent); border-radius: 3px; }
  .clim-room.t-idle { background: transparent; }
  .clim-room:hover { box-shadow: inset 0 0 0 2px color-mix(in srgb, var(--clt) 60%, transparent); }
  .clim-room.on { box-shadow: inset 0 0 0 3px var(--clt); }
  .clim :is(.clim-room, .clim-water, .clim-line):focus-visible { outline: 2px solid var(--primary-color); outline-offset: 1px; }
  .clim-tag { max-width: 100%; box-sizing: border-box; display: flex; flex-direction: column; align-items: center; padding: 2px 8px 3px; border-radius: 9px; text-align: center;
    background: var(--card-background-color, #fff); color: var(--primary-text-color); box-shadow: 0 1px 4px rgba(0, 0, 0, .22); font-size: 12px; line-height: 15px; }
  .clim-tag > * { max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .clim-tag > .clim-name { display: flex; flex-wrap: wrap; gap: 0 4px; } .clim-name > span { min-width: 0; overflow: hidden; text-overflow: ellipsis; } .clim-name > b { flex: none; }
  :is(.clim-room, .clim-water) .clim-name { justify-content: center; } .clim-name > span { max-width: 100%; }
  .clim-tag small { font-size: 11px; color: var(--secondary-text-color); }
  .clim-out { position: absolute; top: 10px; left: 10px; }
  .clim-more { align-items: center; font-size: 18px; font-weight: 500; color: #5b4636; }
  .clim-value { color: color-mix(in srgb, var(--clt, currentColor) 62%, var(--primary-text-color)); font-weight: 500; }
  .t-idle .clim-value, .clim-value.t-idle { color: var(--secondary-text-color); font-weight: 400; }
  .clim-list { display: none; }
  .no-art .clim-cut { display: none; } .no-art .clim-list { display: flex; flex-direction: column; gap: 8px; }
  .clim-line { all: unset; box-sizing: border-box; display: flex; align-items: center; gap: 10px; width: 100%; padding: 9px 12px; border-radius: 10px; cursor: pointer;
    background: color-mix(in srgb, var(--clt, #9aa4b0) 12%, transparent); border-left: 4px solid var(--clt, #9aa4b0); }
  .clim-line.on { box-shadow: inset 0 0 0 1px var(--clt); }
  .clim-line-text { flex: 1; min-width: 0; display: flex; flex-direction: column; }
  .clim-line .clim-value { font-size: 13px; }
  .clim-line .clim-tag { flex: 1; align-items: flex-start; text-align: start; padding: 0; background: none; box-shadow: none; font-size: 14px; line-height: 19px; }
  .clim-head { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; }
  .clim-head h2 { margin: 0; font-size: 18px; font-weight: 500; min-width: 0; overflow: hidden; text-overflow: ellipsis; }
  .clim-head b { flex: none; font-size: 24px; font-weight: 500; }
  .clim-sub, .clim-row small, .clim-table small { font-size: 12px; color: var(--secondary-text-color); }
  .clim-row { margin-top: 12px; }
  .clim-row-line { display: flex; justify-content: space-between; gap: 12px; font-size: 13px; }
  .clim-row-line > :last-child { text-align: end; }
  .clim-bar { height: 6px; margin: 4px 0 2px; border-radius: 3px; background: color-mix(in srgb, var(--primary-text-color) 9%, transparent); overflow: hidden; }
  .clim-bar i { display: block; height: 100%; border-radius: 3px; background: var(--clt); }
  .clim-title { margin: 16px 0 4px; font-size: 13px; font-weight: 500; }
  .clim-chart { min-height: 30px; font-size: 12px; color: var(--secondary-text-color); }
  .clim-chart svg { display: block; width: 100%; }
  .clim-grid path { stroke: var(--divider-color); fill: none; }
  .clim-grid text { fill: var(--secondary-text-color); font-size: 11px; }
  .clim-curve { fill: none; stroke: var(--sc-accent); stroke-width: 2; stroke-linejoin: round; }
  .clim-tip { margin-top: 12px; padding: 10px 12px; border-radius: 10px; font-size: 13px; line-height: 18px; background: color-mix(in srgb, var(--sc-accent) 10%, transparent); }
  .clim-scroll { overflow-x: auto; }
  .clim-table table { width: 100%; border-collapse: collapse; font-size: 13px; }
  .clim-table :is(th, td) { padding: 8px 10px; text-align: start; vertical-align: top; border-top: 1px solid var(--divider-color); }
  .clim-table thead th { border-top: 0; font-size: 12px; font-weight: 500; color: var(--secondary-text-color); }
  .clim-table tbody th { font-weight: 500; }
  .clim-table tbody tr { cursor: pointer; }
  .clim-table tbody tr:hover { background: color-mix(in srgb, var(--primary-text-color) 4%, transparent); }
  .clim-table tbody tr.on { background: color-mix(in srgb, var(--sc-accent) 9%, transparent); }
  .clim-table small { display: block; font-weight: 400; }
  .clim-link { all: unset; cursor: pointer; }
  .clim-link:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  @media (max-width: 1000px) { .clim { grid-template-columns: minmax(0, 1fr); } }
  @media (max-width: 600px) { .clim-sheet { scroll-margin-top: calc(122px + var(--ph-t, 0px)); } .clim-cut, .clim-table { display: none; } .clim-list { display: flex; flex-direction: column; gap: 8px; } }
`;
