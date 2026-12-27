// Entry point: the houses of the panel's Climate tab and the pictures of their rooms, assembled into a module of its own
// (scripts/bundle.mjs) the panel imports when that tab, or the settings, is first opened.
import "../smart-comfort-panel/scenery.js";
import "./house-kit.js";
import "./rooms-site.js";
import "./rooms-indoors.js";
import "./rooms-outdoors.js";
import "./rooms.js";
import "./house-styles.js";
import "./house.js";
export { hmHouseSvg, hmRoomSvg, hmYardSvg } from "./house.js";
