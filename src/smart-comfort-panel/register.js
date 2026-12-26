// ── Register ──
// The panel's methods, written apart by tab (above), are its own: copied onto its prototype as they are
// (non-enumerable, like the methods of its class), before the element is defined.
import { smartComfortPanelPhoneWatch } from "./phone.js";
import { SmartComfortPanel } from "./panel.js";
import { SmartComfortPanelSections } from "./form-sections.js";
import { SmartComfortPanelActivity } from "./activity-tab.js";
import { SmartComfortPanelYaml } from "./yaml.js";
import { SmartComfortPanelOverview } from "./overview-tab.js";
import { SmartComfortPanelClimate } from "./climate-tab.js";
import { SmartComfortPanelRooms } from "./rooms-tab.js";
import { SmartComfortPanelRoomDevices } from "./room-devices.js";
import { SmartComfortPanelOutdoors } from "./outdoors-tab.js";
import { SmartComfortPanelAlerts } from "./alerts-tab.js";
import { SmartComfortPanelSchedule } from "./schedule-tab.js";
import { SmartComfortPanelSettings } from "./settings-tab.js";
import { SmartComfortPanelIllustrations } from "./room-illustrations.js";

for (const part of [
  SmartComfortPanelSections,
  SmartComfortPanelActivity,
  SmartComfortPanelYaml,
  SmartComfortPanelOverview,
  SmartComfortPanelClimate,
  SmartComfortPanelRooms,
  SmartComfortPanelRoomDevices,
  SmartComfortPanelOutdoors,
  SmartComfortPanelAlerts,
  SmartComfortPanelSchedule,
  SmartComfortPanelSettings,
  SmartComfortPanelIllustrations,
]) {
  for (const key of Object.getOwnPropertyNames(part.prototype)) {
    if (key === "constructor") continue;
    Object.defineProperty(SmartComfortPanel.prototype, key, Object.getOwnPropertyDescriptor(part.prototype, key));
  }
}
// Home Assistant paints the custom panel's wrapper (ha-panel-custom) with the page color, as an inline style:
// make it transparent, so the page background a theme sets (ha-panel-background) shows behind the panel.
{
  const connected = SmartComfortPanel.prototype.connectedCallback;
  SmartComfortPanel.prototype.connectedCallback = function (...args) {
    const wrapper = this.parentElement;
    if (wrapper?.localName === "ha-panel-custom") wrapper.style.backgroundColor = "transparent";
    return connected?.apply(this, args);
  };
}
smartComfortPanelPhoneWatch(SmartComfortPanel, (panel) => panel._config?.options?.phone_header);
if (!customElements.get("smart-comfort-panel")) customElements.define("smart-comfort-panel", SmartComfortPanel);
