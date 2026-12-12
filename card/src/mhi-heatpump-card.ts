import { LitElement, css, html, nothing, svg, type PropertyValues, type TemplateResult } from "lit";

import {
  activePath,
  discover,
  findDevices,
  flowDuration,
  hwThresholds,
  numberState,
  powerKw,
  tankLevel,
  waterColor,
} from "./discovery";
import "./editor";
import { t, type Key } from "./i18n";
import type { CardConfig, Entities, Hass, Role } from "./types";

const VERSION = "0.1.0";
const PROBLEMS: [Role, Key, string][] = [
  ["alarm", "problem_alarm", "mdi:alarm-light-outline"],
  ["protection", "problem_protection", "mdi:shield-alert-outline"],
  ["freeze_protection", "problem_freeze", "mdi:snowflake-alert"],
  ["short_cycling", "problem_short_cycling", "mdi:sync-alert"],
  ["stale", "problem_stale", "mdi:lan-disconnect"],
];
const MAX_HZ = 120;
const FAN_BLADES = "M0 -14 Q7 -4 0 0 Q-7 -4 0 -14 M14 0 Q4 7 0 0 Q4 -7 14 0 M0 14 Q-7 4 0 0 Q7 4 0 14 M-14 0 Q-4 -7 0 0 Q-4 7 -14 0";
const PUMP_BLADES = "M0 -7 L2 0 L0 7 L-2 0 Z M-7 0 L0 -2 L7 0 L0 2 Z";
// tank scale for hot water ticks and fill
const HW_MIN = 20;
const HW_MAX = 60;

export class MhiHeatpumpCard extends LitElement {
  static properties = {
    hass: { attribute: false },
    _config: { state: true },
  };

  declare hass: Hass;
  declare _config: CardConfig;
  private _entities: Entities = {};

  static getConfigElement(): HTMLElement {
    return document.createElement("mhi-heatpump-card-editor");
  }

  static getStubConfig(hass: Hass): Partial<CardConfig> {
    return { device_id: findDevices(hass)[0] };
  }

  setConfig(config: CardConfig): void {
    if (!config) throw new Error("Invalid configuration");
    this._config = { compact: false, ...config };
  }

  getCardSize(): number {
    return this._config?.compact ? 6 : 8;
  }

  getGridOptions(): Record<string, number> {
    return { columns: 12, min_columns: 6 };
  }

  protected willUpdate(changed: PropertyValues): void {
    if ((changed.has("hass") || changed.has("_config")) && this.hass && this._config) {
      const deviceId = this._config.device_id ?? findDevices(this.hass)[0];
      this._entities = discover(this.hass, deviceId, this._config.entities ?? {});
    }
  }

  private _t(key: Key): string {
    return t(this.hass?.language, key);
  }

  private _has(role: Role): boolean {
    const id = this._entities[role];
    return !!id && !!this.hass.states[id];
  }

  private _state(role: Role): string | undefined {
    const id = this._entities[role];
    const state = id ? this.hass.states[id]?.state : undefined;
    return state === "unavailable" || state === "unknown" ? undefined : state;
  }

  private _on(role: Role): boolean {
    return this._state(role) === "on";
  }

  private _num(role: Role): number | undefined {
    return numberState(this.hass, this._entities[role]);
  }

  /** Translated state via the frontend, which knows the integration's translations. */
  private _label(role: Role): string {
    const id = this._entities[role];
    const stateObj = id ? this.hass.states[id] : undefined;
    if (!stateObj) return "—";
    return this.hass.formatEntityState ? this.hass.formatEntityState(stateObj) : stateObj.state;
  }

  private _fmt(role: Role, digits = 1, unit = ""): string {
    const value = this._num(role);
    return value === undefined ? "—" : `${value.toFixed(digits)}${unit}`;
  }

  private _deg(role: Role): string {
    return this._fmt(role, 1, "°");
  }

  private _moreInfo(role: Role): void {
    const entityId = this._entities[role];
    if (!entityId) return;
    this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true }));
  }

  protected render(): TemplateResult | typeof nothing {
    if (!this.hass || !this._config) return nothing;
    if (!this._entities.outdoor_temperature && !this._entities.operating_state) {
      return html`<ha-card><div class="empty">${this._t("no_device")}</div></ha-card>`;
    }
    return html`
      <ha-card>
        ${this._config.title ? html`<div class="title">${this._config.title}</div>` : nothing} ${this._header()}
        ${this._diagram(!!this._config.compact)} ${this._footer()}
      </ha-card>
    `;
  }

  private _chip(role: Role, content: TemplateResult | string, cls = "", icon?: string): TemplateResult {
    return html`<button class="chip ${cls}" @click=${() => this._moreInfo(role)}>
      ${icon ? html`<ha-icon icon=${icon}></ha-icon>` : nothing}${content}
    </button>`;
  }

  private _header(): TemplateResult {
    const state = this._state("operating_state");
    const avg = this._has("outdoor_average_1h") ? `· Ø1h ${this._deg("outdoor_average_1h")}` : "";
    return html`
      <div class="header">
        ${this._has("operating_state")
          ? this._chip("operating_state", this._label("operating_state"), `state ${state ?? ""}`, "mdi:heat-pump")
          : nothing}
        ${this._has("outdoor_temperature")
          ? this._chip("outdoor_temperature", `${this._fmt("outdoor_temperature", 1, " °C")} ${avg}`, "", "mdi:thermometer")
          : nothing}
        <span class="spacer"></span>
        ${this._has("heat_output")
          ? this._chip("heat_output", `${this._t("heat")} ${this._fmt("heat_output", 0, " kW")}`, "", "mdi:fire")
          : nothing}
        ${this._power()}
        ${this._has("cop") ? this._chip("cop", `COP ${this._fmt("cop", 1)}`) : nothing}
        ${this._has("cop_today") ? this._chip("cop_today", `COP ⌀ ${this._fmt("cop_today", 1)}`) : nothing}
      </div>
    `;
  }

  /** The meter's reading with the unit's estimate beside it, or the estimate alone. */
  private _power(): TemplateResult | typeof nothing {
    const meter = powerKw(this.hass, this._entities.power_meter);
    const estimate = powerKw(this.hass, this._entities.electric_power);
    if (meter === undefined && estimate === undefined) return nothing;
    if (meter === undefined) {
      return this._chip("electric_power", `≈ ${estimate!.toFixed(2)} kW`, "", "mdi:lightning-bolt");
    }
    const est = estimate === undefined ? nothing : html`<span class="aside">${this._t("estimate")} ${estimate.toFixed(2)}</span>`;
    return this._chip("power_meter", html`${meter.toFixed(2)} kW ${est}`, "", "mdi:lightning-bolt");
  }

  private _text(role: Role, text: string, x: number, y: number, cls = "value", anchor = "start"): TemplateResult {
    return svg`<text class=${cls} x=${x} y=${y} text-anchor=${anchor} @click=${() => this._moreInfo(role)}>${text}</text>`;
  }

  /** Lines of "label value" under each other, only for roles the unit has. */
  private _lines(x: number, y: number, lines: [Role, string][], anchor = "start"): TemplateResult[] {
    return lines
      .filter(([role]) => this._has(role))
      .map(([role, text], i) => this._text(role, text, x, y + i * 14, "value", anchor));
  }

  private _pipe(d: string, cls: string, duration: number): TemplateResult {
    return svg`
      <path class="pipe" d=${d}></path>
      <path class="stream ${cls}" d=${d} style="animation-duration:${duration || 1}s"
        data-moving=${duration ? "yes" : "no"}></path>
    `;
  }

  private _diagram(compact: boolean): TemplateResult {
    const running = this._on("compressor_running");
    const hz = this._num("compressor_frequency") ?? 0;
    const refrigerant = running ? flowDuration(hz, MAX_HZ) : 0;
    const pump = this._num("charge_pump_speed");
    const water = flowDuration(pump ?? (running ? 50 : 0), 100);
    const path = activePath(this._state("priority"), this._state("operating_state"));
    const fanStep = this._num("fan_speed_step") ?? 0;
    const defrost = this._on("defrosting");
    const addition = (this._num("addition_power") ?? 0) > 0;
    const floorPump = this._on("supply_pump");
    const hasBuffer = this._has("external_supply") || this._has("external_return");
    const hasHotWater = this._has("hot_water_top") || this._has("hot_water_charging");

    const outdoorLines: [Role, string][] = [
      ["compressor_frequency", `${this._t("compressor")} ${this._fmt("compressor_frequency", 0)}${
        this._has("compressor_frequency_desired") ? ` / ${this._fmt("compressor_frequency_desired", 0)}` : ""
      } Hz`],
      ["high_pressure", `HP ${this._fmt("high_pressure", 1)} · LP ${this._fmt("low_pressure", 1)} bar`],
      ["evaporator", `${this._t("evaporator")} ${this._deg("evaporator")}`],
    ];
    if (!compact) {
      outdoorLines.push(["inverter_temperature", `${this._t("inverter")} ${this._deg("inverter_temperature")}`]);
      outdoorLines.push(["outdoor_unit_current", `${this._fmt("outdoor_unit_current", 1)} A`]);
    }
    const hydroLines: [Role, string][] = [
      ["degree_minutes", `${this._t("dm")} ${this._fmt("degree_minutes", 0)}`],
      ["condenser_out", `${this._t("flow")} ${this._deg("condenser_out")}`],
      ["condenser_return", `${this._t("return")} ${this._deg("condenser_return")}`],
    ];
    if (!compact) {
      hydroLines.push(["addition_supply", `${this._t("supply")} ${this._deg("addition_supply")} (${this._t("calc")} ${this._deg("calculated_supply")})`]);
    }
    const [startRole, stopRole] = hwThresholds(this._state("hot_water_mode"));
    const top = this._num("hot_water_top");
    const charging = this._num("hot_water_charging");
    const hwY = 172;
    const hwH = 120;
    const tick = (role: Role) => {
      const value = this._num(role);
      if (value === undefined) return nothing;
      const y = hwY + hwH - tankLevel(value, HW_MIN, HW_MAX) * hwH;
      return svg`<line class="tick" x1="434" x2="446" y1=${y} y2=${y} @click=${() => this._moreInfo(role)}></line>
        <text class="small" x="430" y=${y + 3} text-anchor="end">${value.toFixed(0)}</text>`;
    };
    const lux = this._state("temporary_lux");

    return html`
      <svg class="diagram" viewBox="0 0 600 ${compact ? 300 : 305}" role="img" aria-label="heat pump">
        <defs>
          <linearGradient id="hw" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color=${waterColor(top)}></stop>
            <stop offset="1" stop-color=${waterColor(charging ?? top)}></stop>
          </linearGradient>
          <linearGradient id="buffer" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color=${waterColor(this._num("external_supply"))}></stop>
            <stop offset="1" stop-color=${waterColor(this._num("external_return"))}></stop>
          </linearGradient>
        </defs>

        <!-- outdoor unit -->
        <rect class="box" x="6" y="30" width="160" height="230" rx="10"></rect>
        <text class="label" x="16" y="48">${this._t("outdoor_unit")}</text>
        ${defrost ? svg`<text class="badge" x="150" y="68" text-anchor="end" @click=${() => this._moreInfo("defrosting")}>❄ ${this._t("defrost")}</text>` : nothing}
        <g class="fan" transform="translate(86 98)" @click=${() => this._moreInfo("fan_speed_step")}>
          <circle r="34"></circle>
          <path class="blades ${fanStep > 0 ? "spin" : ""}" style="animation-duration:${Math.max(0.3, 3 - fanStep * 0.3)}s"
            d=${FAN_BLADES} transform="scale(1.9)"></path>
        </g>
        ${this._has("fan_speed_step") ? this._text("fan_speed_step", `⟳ ${this._fmt("fan_speed_step", 0)}`, 150, 132, "small", "end") : nothing}
        ${this._has("outdoor_unit_temperature") ? this._text("outdoor_unit_temperature", this._fmt("outdoor_unit_temperature", 1, " °C"), 86, 156, "temp", "middle") : nothing}
        ${this._lines(16, 178, outdoorLines)}

        <!-- refrigerant circuit -->
        ${this._pipe("M 166 80 H 226", "refrigerant hot", refrigerant)}
        ${this._pipe("M 226 220 H 166", "refrigerant cold", refrigerant)}
        ${this._has("hot_gas") ? this._text("hot_gas", this._deg("hot_gas"), 196, 72, "small", "middle") : nothing}
        ${this._has("liquid_line") ? this._text("liquid_line", this._deg("liquid_line"), 196, 236, "small", "middle") : nothing}
        ${this._has("suction") ? this._text("suction", `${this._t("suction")} ${this._deg("suction")}`, 196, 250, "small", "middle") : nothing}
        ${this._has("temperature_lift") ? svg`
          <text class="small" x="196" y="146" text-anchor="middle">${this._t("lift")}</text>
          ${this._text("temperature_lift", this._fmt("temperature_lift", 1, " K"), 196, 160, "value", "middle")}` : nothing}

        <!-- hydro module -->
        <rect class="box" x="226" y="30" width="160" height="230" rx="10"></rect>
        <text class="label" x="236" y="48">${this._t("hydro_module")}</text>
        ${this._has("operating_state") ? this._text("operating_state", this._label("operating_state"), 306, 78, "state-text", "middle") : nothing}
        ${this._has("priority") ? this._text("priority", `${this._t("priority")}: ${this._label("priority")}`, 306, 96, "value", "middle") : nothing}
        ${this._lines(306, 114, hydroLines, "middle")}
        <g class="pump" transform="translate(256 204)" @click=${() => this._moreInfo("charge_pump_speed")}>
          <circle r="13"></circle>
          <path class="blades ${water ? "spin" : ""}" style="animation-duration:${water || 1}s" d=${PUMP_BLADES} transform="scale(1.4)"></path>
        </g>
        ${this._has("charge_pump_speed") ? this._text("charge_pump_speed", this._fmt("charge_pump_speed", 0, " %"), 256, 234, "small", "middle") : nothing}
        ${this._has("addition_power") ? svg`
          <g class="heater ${addition ? "on" : ""}" @click=${() => this._moreInfo("addition_power")}>
            <rect x="300" y="192" width="70" height="24" rx="4"></rect>
            <path d="M310 210 q3 -5 0 -10 M322 210 q3 -5 0 -10 M334 210 q3 -5 0 -10"></path>
            <text class="small" x="364" y="208" text-anchor="end">${this._fmt("addition_power", 1)}</text>
          </g>
          <text class="small" x="335" y="232" text-anchor="middle">${this._t("addition")} kW</text>` : nothing}

        <!-- diverting valve and tanks -->
        ${this._pipe("M 386 150 H 410", "water", path === "none" ? 0 : water)}
        <polygon class="valve" points="402,142 418,158 418,142 402,158" @click=${() => this._moreInfo("priority")}></polygon>
        ${hasBuffer ? svg`
          <g class=${path === "buffer" ? "" : "dim"}>${this._pipe("M 410 150 V 70 H 446", "water", path === "buffer" ? water : 0)}</g>
          <rect class="tank" x="446" y="40" width="54" height="104" rx="12" fill="url(#buffer)" @click=${() => this._moreInfo("external_supply")}></rect>
          <text class="label" x="473" y="34" text-anchor="middle">${this._t("buffer")}</text>
          ${this._pipe("M 500 60 H 594", "water", floorPump ? water || 1.5 : 0)}
          ${this._pipe("M 594 124 H 500", "water return", floorPump ? water || 1.5 : 0)}
          ${this._has("supply_pump") ? svg`
            <g class="pump" transform="translate(526 60)" @click=${() => this._moreInfo("supply_pump")}>
              <circle r="10"></circle>
              <path class="blades ${floorPump ? "spin" : ""}" d=${PUMP_BLADES}></path>
            </g>` : nothing}
          ${this._has("external_supply") ? this._text("external_supply", this._deg("external_supply"), 594, 52, "value", "end") : nothing}
          ${this._has("external_return") ? this._text("external_return", this._deg("external_return"), 594, 140, "value", "end") : nothing}
          <text class="small" x="594" y="96" text-anchor="end">${this._t("floor")}</text>` : nothing}
        ${hasHotWater ? svg`
          <g class=${path === "hot_water" ? "" : "dim"}>${this._pipe(`M 410 150 V ${hwY + 50} H 446`, "water", path === "hot_water" ? water : 0)}</g>
          <rect class="tank" x="446" y=${hwY} width="54" height=${hwH} rx="14" fill="url(#hw)" @click=${() => this._moreInfo("hot_water_top")}></rect>
          <text class="label" x="473" y=${hwY - 6} text-anchor="middle">${this._t("hot_water")}</text>
          ${compact ? nothing : svg`${tick(startRole)}${tick(stopRole)}`}
          ${this._has("hot_water_top") ? svg`
            <text class="small" x="508" y=${hwY + 16}>${this._t("top")}</text>
            ${this._text("hot_water_top", this._fmt("hot_water_top", 1, " °C"), 508, hwY + 32, "temp")}` : nothing}
          ${this._has("hot_water_charging") ? svg`
            <text class="small" x="508" y=${hwY + 56}>${this._t("charging")}</text>
            ${this._text("hot_water_charging", this._deg("hot_water_charging"), 508, hwY + 70)}` : nothing}
          ${this._has("hot_water_mode") ? this._text("hot_water_mode", this._label("hot_water_mode"), 508, hwY + 92, "small") : nothing}
          ${lux && lux !== "off" ? svg`<text class="badge" x="594" y=${hwY + 110} text-anchor="end" @click=${() => this._moreInfo("temporary_lux")}>${this._t("lux")}</text>` : nothing}` : nothing}
      </svg>
    `;
  }

  private _footer(): TemplateResult {
    const problems = PROBLEMS.filter(([role]) => this._on(role));
    const starts = this._num("compressor_starts");
    const hours = this._num("compressor_operating_time");
    return html`
      <div class="footer">
        ${problems.map(([role, key, icon]) => this._chip(role, this._t(key), "problem", icon))}
        <span class="spacer"></span>
        ${starts !== undefined
          ? this._chip("compressor_starts", `${starts.toFixed(0)} ${this._t("starts")}`, "quiet", "mdi:counter")
          : nothing}
        ${hours !== undefined
          ? this._chip("compressor_operating_time", `${hours.toFixed(0)} ${this._t("hours")}`, "quiet", "mdi:timer-outline")
          : nothing}
      </div>
    `;
  }

  static styles = css`
    :host {
      --hp-hot: var(--mhi-heatpump-hot-color, #e4572e);
      --hp-cold: var(--mhi-heatpump-cold-color, #f0a202);
      --hp-water: var(--mhi-heatpump-water-color, #3b82c4);
      --hp-pipe: var(--divider-color, rgba(127, 127, 127, 0.25));
    }
    ha-card {
      padding: 12px 12px 8px;
    }
    .title {
      font-size: 1.2em;
      font-weight: 500;
      padding: 0 4px 6px;
    }
    .empty {
      padding: 16px;
      color: var(--secondary-text-color);
    }
    .header,
    .footer {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }
    .spacer {
      flex: 1;
    }
    .chip {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      border: 1px solid var(--divider-color);
      border-radius: 16px;
      padding: 3px 10px;
      background: var(--card-background-color, transparent);
      color: var(--primary-text-color);
      font: inherit;
      font-size: 0.85em;
      cursor: pointer;
    }
    .chip ha-icon {
      --mdc-icon-size: 16px;
    }
    .chip.state.heating,
    .chip.state.hot_water {
      background: color-mix(in srgb, var(--hp-hot) 20%, transparent);
    }
    .chip.state.defrost {
      background: color-mix(in srgb, var(--hp-water) 25%, transparent);
    }
    .chip.problem {
      background: color-mix(in srgb, var(--error-color, #db4437) 25%, transparent);
    }
    .chip.quiet,
    .chip .aside {
      color: var(--secondary-text-color);
    }
    .diagram {
      width: 100%;
      display: block;
      margin: 6px 0;
      overflow: visible;
    }
    .box {
      fill: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
      stroke: var(--divider-color);
      stroke-width: 1.5;
    }
    .pipe {
      fill: none;
      stroke: var(--hp-pipe);
      stroke-width: 8;
      stroke-linejoin: round;
    }
    .stream {
      fill: none;
      stroke-width: 3;
      stroke-linecap: round;
      stroke-dasharray: 5 9;
      animation: flow linear infinite;
    }
    .stream[data-moving="no"] {
      animation-play-state: paused;
      opacity: 0.35;
    }
    .stream.hot {
      stroke: var(--hp-hot);
    }
    .stream.cold {
      stroke: var(--hp-cold);
    }
    .stream.water {
      stroke: var(--hp-water);
    }
    .dim {
      opacity: 0.4;
    }
    @keyframes flow {
      to {
        stroke-dashoffset: -28;
      }
    }
    .tank {
      stroke: var(--primary-text-color);
      stroke-opacity: 0.4;
      stroke-width: 1.5;
      fill-opacity: 0.75;
      cursor: pointer;
    }
    .valve {
      fill: var(--card-background-color, #fff);
      stroke: var(--primary-text-color);
      stroke-opacity: 0.6;
      cursor: pointer;
    }
    .tick {
      stroke: var(--primary-text-color);
      stroke-width: 2;
      cursor: pointer;
    }
    .label,
    .small {
      fill: var(--secondary-text-color);
      font-size: 11px;
    }
    .badge {
      fill: var(--hp-water);
      font-size: 11px;
      font-weight: 600;
      cursor: pointer;
    }
    .state-text {
      fill: var(--primary-text-color);
      font-size: 16px;
      font-weight: 600;
      cursor: pointer;
    }
    .temp {
      fill: var(--primary-text-color);
      font-size: 16px;
      font-weight: 600;
      cursor: pointer;
    }
    .value {
      fill: var(--primary-text-color);
      font-size: 12px;
      cursor: pointer;
    }
    .fan,
    .pump,
    .heater {
      cursor: pointer;
    }
    .fan circle,
    .pump circle {
      fill: var(--card-background-color, #fff);
      stroke: var(--secondary-text-color);
    }
    .blades {
      fill: var(--secondary-text-color);
      transform-box: fill-box;
      transform-origin: center;
    }
    .blades.spin {
      animation: spin linear infinite;
    }
    .pump .blades.spin {
      animation-duration: 1.2s;
    }
    @keyframes spin {
      to {
        transform: rotate(360deg);
      }
    }
    .heater rect {
      fill: var(--card-background-color, #fff);
      stroke: var(--secondary-text-color);
    }
    .heater path {
      fill: none;
      stroke: var(--secondary-text-color);
      stroke-width: 1.5;
    }
    .heater.on rect {
      fill: color-mix(in srgb, var(--error-color, #db4437) 30%, transparent);
      stroke: var(--error-color, #db4437);
      filter: drop-shadow(0 0 4px var(--error-color, #db4437));
    }
    .heater.on path {
      stroke: var(--error-color, #db4437);
    }
    @media (prefers-reduced-motion: reduce) {
      .stream,
      .blades.spin {
        animation: none;
      }
    }
  `;
}

if (!customElements.get("mhi-heatpump-card")) {
  customElements.define("mhi-heatpump-card", MhiHeatpumpCard);
  const w = window as unknown as { customCards?: Record<string, unknown>[] };
  w.customCards = w.customCards ?? [];
  w.customCards.push({
    type: "mhi-heatpump-card",
    name: "MHI Heat Pump",
    description: "System schematic for the MHI Heat Pump (RC-HY40 Modbus) integration",
    preview: true,
    documentationURL: "https://github.com/kiemlicz/ha-mhi-heatpump-modbus",
  });
  console.info(`%c MHI-HEATPUMP-CARD %c ${VERSION} `, "background:#e4572e;color:#fff", "");
}
