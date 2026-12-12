import { ROLES, type Entities, type Hass, type Role } from "./types";

export const PLATFORM = "mhi_heatpump";

/** Devices that have entities of this integration. */
export function findDevices(hass: Hass): string[] {
  const ids = new Set<string>();
  for (const entry of Object.values(hass.entities ?? {})) {
    if (entry.platform === PLATFORM && entry.device_id) ids.add(entry.device_id);
  }
  return [...ids];
}

/** Map card roles to entity ids by device and translation key; overrides win. */
export function discover(hass: Hass, deviceId: string | undefined, overrides: Entities = {}): Entities {
  const found: Entities = {};
  for (const entry of Object.values(hass.entities ?? {})) {
    if (entry.platform !== PLATFORM || (deviceId && entry.device_id !== deviceId) || !entry.translation_key) continue;
    const domain = entry.entity_id.split(".")[0];
    for (const [role, [roleDomain, key]] of Object.entries(ROLES) as [Role, readonly [string, string]][]) {
      if (roleDomain === domain && key === entry.translation_key && !found[role]) found[role] = entry.entity_id;
    }
  }
  const meter = found.electric_power ? hass.states[found.electric_power]?.attributes.meter_entity : undefined;
  if (typeof meter === "string" && meter) found.power_meter = meter;
  return { ...found, ...overrides };
}

/** Power in kW from a W or kW sensor. */
export function powerKw(hass: Hass, entityId: string | undefined): number | undefined {
  const value = numberState(hass, entityId);
  if (value === undefined || !entityId) return undefined;
  const unit = hass.states[entityId]?.attributes.unit_of_measurement;
  if (unit === "W") return value / 1000;
  if (unit === "kW") return value;
  return undefined;
}

export function numberState(hass: Hass, entityId: string | undefined): number | undefined {
  const raw = entityId ? hass.states[entityId]?.state : undefined;
  if (raw === undefined || raw === "unavailable" || raw === "unknown" || raw === "") return undefined;
  const value = Number(raw);
  return Number.isFinite(value) ? value : undefined;
}

/** Seconds per dash cycle: faster with more speed (0..max), 0 = stopped. */
export function flowDuration(speed: number | undefined, max: number): number {
  if (!speed || speed <= 0 || max <= 0) return 0;
  return Math.min(4, Math.max(0.5, 4 - (3.5 * Math.min(speed, max)) / max));
}

/** Where the diverting valve sends water: the buffer (heating) or the hot water tank. */
export type Path = "buffer" | "hot_water" | "none";

export function activePath(priority: string | undefined, state: string | undefined): Path {
  if (state === "off" || state === "defrost") return "none";
  if (priority === "hot_water") return "hot_water";
  if (priority === "heating") return "buffer";
  return "none";
}

/** Start and stop thresholds for the hot water mode (smart behaves like normal). */
export function hwThresholds(mode: string | undefined): [Role, Role] {
  switch (mode) {
    case "economy":
      return ["hw_start_economy", "hw_stop_economy"];
    case "luxury":
      return ["hw_start_luxury", "hw_stop_luxury"];
    default:
      return ["hw_start_normal", "hw_stop_normal"];
  }
}

/** 0..1 position of a temperature on a tank scale. */
export function tankLevel(temp: number | undefined, min = 20, max = 60): number {
  if (temp === undefined) return 0;
  return Math.min(1, Math.max(0, (temp - min) / (max - min)));
}

/** Water colour from cold blue to hot red for a temperature. */
export function waterColor(temp: number | undefined): string {
  if (temp === undefined) return "var(--disabled-color, #999)";
  const hue = Math.round(210 - 210 * tankLevel(temp, 15, 50));
  return `hsl(${hue} 70% 50%)`;
}
