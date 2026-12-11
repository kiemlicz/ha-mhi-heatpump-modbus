import { LitElement, html, nothing, type TemplateResult } from "lit";

import { PLATFORM } from "./discovery";
import { t, type Key } from "./i18n";
import type { CardConfig, Hass } from "./types";

const SCHEMA = [
  { name: "device_id", selector: { device: { filter: { integration: PLATFORM } } } },
  { name: "title", selector: { text: {} } },
  { name: "compact", selector: { boolean: {} } },
  { name: "entities", selector: { object: {} } },
];

export class MhiHeatpumpCardEditor extends LitElement {
  static properties = {
    hass: { attribute: false },
    _config: { state: true },
  };

  declare hass: Hass;
  declare _config: CardConfig;

  setConfig(config: CardConfig): void {
    this._config = config;
  }

  private _changed(ev: CustomEvent<{ value: CardConfig }>): void {
    ev.stopPropagation();
    this.dispatchEvent(
      new CustomEvent("config-changed", { detail: { config: ev.detail.value }, bubbles: true, composed: true }),
    );
  }

  protected render(): TemplateResult | typeof nothing {
    if (!this.hass || !this._config) return nothing;
    return html`
      <ha-form
        .hass=${this.hass}
        .data=${this._config}
        .schema=${SCHEMA}
        .computeLabel=${(field: { name: string }) =>
          t(this.hass.language, (field.name === "device_id" ? "device" : field.name) as Key)}
        @value-changed=${this._changed}
      ></ha-form>
    `;
  }
}

if (!customElements.get("mhi-heatpump-card-editor")) {
  customElements.define("mhi-heatpump-card-editor", MhiHeatpumpCardEditor);
}
