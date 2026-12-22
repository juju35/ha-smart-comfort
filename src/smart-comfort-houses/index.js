// Entry point: the houses of the panel's Climate tab, assembled into a module of its own (scripts/bundle.mjs) the panel
// imports when that tab is first opened. The furniture is the panel's (its top bar draws rooms too): bundled in both.
import "../smart-comfort-panel/house-furniture.js";
import "./house-styles.js";
import "./house.js";
export { hmHouseSvg } from "./house.js";
