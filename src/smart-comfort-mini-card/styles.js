// ── Styles ──
import { BANNER_STYLE, HEADER_STYLE, TITLE_STYLE } from "./shared.js";

export const STYLE = `
  :host { display: block; }
  ha-card { container: sc-card / inline-size; overflow: hidden; }
  .top { padding: 16px; display: flex; flex-direction: column; gap: 14px; }
  .header { display: flex; align-items: center; gap: 10px; }
  ${HEADER_STYLE}
  ${TITLE_STYLE}

  ${BANNER_STYLE}
  .zoom { all: unset; flex: none; align-self: flex-start; cursor: pointer; width: 24px; height: 24px; margin: -2px -4px 0 0;
    border-radius: 50%; display: grid; place-items: center; color: var(--secondary-text-color); --mdc-icon-size: 16px; }
  .zoom:hover { background: color-mix(in srgb, var(--secondary-text-color) 16%, transparent); color: var(--primary-text-color); }
  .zoom:focus-visible { outline: 2px solid var(--primary-color, #03a9f4); outline-offset: 1px; }
  .empty { color: var(--secondary-text-color); font-size: 14px; }
  .section { display: flex; flex-direction: column; gap: 8px; }
  /* Section titles like the other cards': a 16 px icon, the name in small capitals. */
  .section-title { display: flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 500; line-height: 16px; text-transform: uppercase;
    letter-spacing: .04em; color: var(--secondary-text-color); --mdc-icon-size: 16px; }
  .section-title ha-icon { flex: none; }
  .alerts { display: flex; flex-direction: column; }
  .alert { display: grid; grid-template-columns: 40px minmax(0, 1fr) auto; align-items: center; column-gap: 12px; padding: 8px 0;
    border-bottom: 1px solid var(--divider-color); }
  .alert:last-child { border-bottom: none; }
  .abadge { --c: var(--warning-color, #ffa600); flex: none; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center;
    background: color-mix(in srgb, var(--c) 16%, transparent); color: var(--c); --mdc-icon-size: 20px; }
  .alert.quiet .abadge { --c: var(--secondary-text-color); }
  .amain { min-width: 0; }
  .awhat { font-size: 14px; line-height: 20px; overflow-wrap: anywhere; }
  .ameta { font-size: 12px; color: var(--secondary-text-color); overflow-wrap: anywhere; }
  .avalue { flex: none; font-size: 13px; color: var(--secondary-text-color); white-space: nowrap; font-variant-numeric: tabular-nums; }
  .more { font-size: 12px; color: var(--secondary-text-color); padding-top: 4px; }
  .rooms { display: grid; grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); gap: 8px; }
  /* Room tiles on the secondary background, like the other cards' tiles; a room with an alert tinted. */
  .room { border-radius: 10px; padding: 8px 10px; min-width: 0; background: var(--secondary-background-color, rgba(127,127,127,.08)); }
  .room.alerting { background: color-mix(in srgb, var(--warning-color, #ffa600) 14%, var(--secondary-background-color, transparent)); }
  .rname { font-size: 13px; color: var(--secondary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .rvalue { font-size: 18px; font-weight: 500; line-height: 24px; font-variant-numeric: tabular-nums; }
  .rstate { display: flex; align-items: center; gap: 4px; font-size: 12px; color: var(--secondary-text-color); --mdc-icon-size: 14px;
    min-width: 0; overflow: hidden; }
  .rstate span { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .room.alerting .rstate { color: color-mix(in srgb, var(--warning-color, #ffa600) 70%, var(--primary-text-color)); }
  .suggestion { font-size: 14px; line-height: 20px; } .sg-acts { display: flex; gap: 8px; margin-top: 8px; }
  .rwhy { align-self: flex-start; margin-top: 2px; font-size: 11px; line-height: 15px; padding: 1px 6px; border-radius: 8px; overflow-wrap: anywhere;
    background: color-mix(in srgb, var(--primary-color, #03a9f4) 12%, transparent); color: color-mix(in srgb, var(--primary-color, #03a9f4) 45%, var(--primary-text-color)); }
  .aprio { margin-left: 6px; padding: 0 6px; border-radius: 8px; font-size: 11px; font-weight: 500; vertical-align: 1px;
    --c: #2f80ed; color: color-mix(in srgb, var(--c) 70%, var(--primary-text-color)); background: color-mix(in srgb, var(--c) 15%, transparent); }
  .aprio.critical { --c: var(--error-color, #db4437); } .aprio.warning { --c: #f5a623; }
  .rstate.ok { color: color-mix(in srgb, var(--success-color, #43a047) 70%, var(--primary-text-color)); }
  .clickable { cursor: pointer; }
  .alert.clickable { border-radius: 8px; }
  .clickable:focus-visible { outline: 2px solid var(--primary-color, #03a9f4); outline-offset: 2px; }
  .switches { display: flex; flex-wrap: wrap; gap: 8px; }
  /* No filled button (ha-* charter): an outline on a see-through face, the icon and the outline in the accent color
     when on (amber when only some rooms are on). */
  .switch { display: inline-flex; align-items: center; gap: 6px; height: 32px; padding: 0 12px; border-radius: 18px; cursor: pointer; box-sizing: border-box;
    border: 1px solid color-mix(in srgb, var(--primary-text-color, #212121) 18%, transparent); background: transparent; color: var(--primary-text-color); font: inherit; font-size: 13px; font-weight: 500;
    --mdc-icon-size: 18px; min-width: 0; }
  .switch ha-icon { color: var(--secondary-text-color); }
  .switch:not(:disabled):hover { background: color-mix(in srgb, var(--primary-color) 8%, transparent); border-color: color-mix(in srgb, var(--primary-color) 40%, transparent); }
  .switch.on { border-color: color-mix(in srgb, var(--primary-color) 60%, transparent);
    color: color-mix(in srgb, var(--primary-color) 40%, var(--primary-text-color, #212121)); }
  .switch.on ha-icon { color: var(--primary-color); }
  .switch.on.part { border-color: color-mix(in srgb, #f5a623 60%, transparent); color: color-mix(in srgb, #f5a623 40%, var(--primary-text-color, #212121)); }
  .switch.on.part ha-icon { color: #f5a623; }
  .switch:disabled { opacity: 0.5; cursor: default; }
  .switch:focus-visible { outline: 2px solid var(--primary-color, #03a9f4); outline-offset: 2px; }
  .slabel { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  /* An alert's button (cool, heat, purify, dry for a while): an outline in the accent color, tinted while it runs. */
  .act { display: inline-flex; align-items: center; gap: 4px; margin-top: 6px; height: 28px; padding: 0 10px; border-radius: 14px; cursor: pointer;
    box-sizing: border-box; border: 1px solid color-mix(in srgb, var(--primary-color) 60%, transparent); background: transparent; font: inherit;
    font-size: 12px; font-weight: 500; color: color-mix(in srgb, var(--primary-color) 40%, var(--primary-text-color, #212121)); --mdc-icon-size: 16px; }
  .act ha-icon { color: var(--primary-color); }
  .act.on { background: color-mix(in srgb, var(--primary-color) 14%, transparent); }
  .act:hover { background: color-mix(in srgb, var(--primary-color) 10%, transparent); }
  .act:focus-visible, .hend:focus-visible, .chip:focus-visible, .mbtn:focus-visible, .mtoggle:focus-visible {
    outline: 2px solid var(--primary-color, #03a9f4); outline-offset: 2px; }
  /* The pauses and boosts under way: one tinted line each (the accent for a boost, grey for a pause), a round button to end it. */
  .holds { display: flex; flex-direction: column; gap: 6px; }
  .hold { display: flex; align-items: center; gap: 8px; padding: 4px 4px 4px 10px; border-radius: 10px; font-size: 13px; --mdc-icon-size: 18px;
    background: var(--secondary-background-color, rgba(127,127,127,.08)); color: var(--primary-text-color); }
  .hold.boost { background: color-mix(in srgb, var(--primary-color) 12%, transparent); }
  .hold.boost > ha-icon { color: var(--primary-color); }
  .hold.pause > ha-icon { color: var(--secondary-text-color); }
  .htext { flex: 1; min-width: 0; overflow-wrap: anywhere; }
  .hend { all: unset; flex: none; width: 32px; height: 32px; border-radius: 50%; display: grid; place-items: center; cursor: pointer;
    color: var(--secondary-text-color); --mdc-icon-size: 18px; }
  .hend:hover { background: color-mix(in srgb, var(--primary-text-color) 10%, transparent); color: var(--primary-text-color); }
  .rhold { display: inline-block; margin-top: 4px; max-width: 100%; padding: 1px 8px; border-radius: 9px; font-size: 11px; line-height: 16px;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; box-sizing: border-box;
    background: color-mix(in srgb, var(--primary-text-color) 8%, transparent); color: var(--secondary-text-color); }
  .rhold.boost { background: color-mix(in srgb, var(--primary-color) 14%, transparent);
    color: color-mix(in srgb, var(--primary-color) 50%, var(--primary-text-color, #212121)); }
  /* The Devices button's menu, under the switches. */
  .menu { display: flex; flex-direction: column; gap: 10px; padding: 12px; border-radius: 12px; border: 1px solid var(--divider-color); }
  .mtoggle { all: unset; display: flex; align-items: center; justify-content: space-between; gap: 12px; min-height: 32px; cursor: pointer;
    font-size: 14px; font-weight: 500; color: var(--primary-text-color); }
  .knob { flex: none; position: relative; width: 36px; height: 20px; border-radius: 10px;
    background: color-mix(in srgb, var(--primary-text-color) 24%, transparent); transition: background .15s; }
  .knob::after { content: ""; position: absolute; top: 3px; left: 3px; width: 14px; height: 14px; border-radius: 50%; background: #fff; transition: left .15s; }
  .mtoggle.on .knob { background: var(--primary-color); }
  .mtoggle.on .knob::after { left: 19px; }
  .mtitle { font-size: 12px; font-weight: 500; color: var(--secondary-text-color); }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; }
  .chip { height: 32px; padding: 0 12px; border-radius: 16px; cursor: pointer; font: inherit; font-size: 13px; background: transparent; color: var(--primary-text-color);
    border: 1px solid color-mix(in srgb, var(--primary-text-color, #212121) 18%, transparent); }
  .chip.sel { border-color: color-mix(in srgb, var(--primary-color) 60%, transparent); background: color-mix(in srgb, var(--primary-color) 12%, transparent);
    color: color-mix(in srgb, var(--primary-color) 40%, var(--primary-text-color, #212121)); font-weight: 500; }
  .mbtns { display: flex; gap: 8px; }
  .mbtn { flex: 1; display: inline-flex; align-items: center; justify-content: center; gap: 6px; height: 40px; border-radius: 10px; cursor: pointer;
    font: inherit; font-size: 13px; font-weight: 500; background: transparent; color: var(--primary-text-color); --mdc-icon-size: 18px;
    border: 1px solid color-mix(in srgb, var(--primary-text-color, #212121) 18%, transparent); }
  .mbtn.boost_all { border-color: color-mix(in srgb, var(--primary-color) 60%, transparent);
    color: color-mix(in srgb, var(--primary-color) 40%, var(--primary-text-color, #212121)); }
  .mbtn.boost_all ha-icon { color: var(--primary-color); }
  .extra:empty { display: none; }
  .extra { display: flex; flex-direction: column; border-top: 1px solid var(--divider-color); }
  .extra > .section-title { padding: 16px 16px 0; }
  /* Narrow card: the reading of an alert goes under its text. */
  @container (max-width: 360px) {
    .alert { grid-template-columns: 40px minmax(0, 1fr); }
    .abadge { grid-row: span 2; align-self: start; margin-top: 0; }
    .avalue { grid-column: 2; white-space: normal; }
  }
  /* Narrow mini card (6 columns on a phone): the switches keep their icon only (their name stays in the tooltip). */
  @container (max-width: 300px) {
    .switch { padding: 0; width: 32px; justify-content: center; }
    .slabel { display: none; }
  }
`;

/**
 * The full card: what the mini card shows once switched to its full view — every alert, a tile per room,
 * the switches, the latest activity — always, with no compact view and no button to fold it.
 *
 * type: custom:smart-comfort-card
 * title: Smart Comfort      # optional
 * rooms: [Living room]      # optional: only these rooms
 * activity: 5               # activity entries (5 by default, 0 for none)
 */
