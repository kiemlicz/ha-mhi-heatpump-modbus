// Minimal Home Assistant frontend types used by the card.

export interface HassEntity {
  entity_id: string;
  state: string;
  attributes: Record<string, unknown>;
}

export interface HassEntityRegistryEntry {
  entity_id: string;
  device_id?: string | null;
  platform?: string;
  translation_key?: string | null;
  hidden?: boolean;
}

export interface HassDevice {
  id: string;
  name?: string | null;
  name_by_user?: string | null;
}

export interface Hass {
  states: Record<string, HassEntity>;
  entities: Record<string, HassEntityRegistryEntry>;
  devices: Record<string, HassDevice>;
  language: string;
  themes?: { darkMode?: boolean };
  formatEntityState?(stateObj: HassEntity, state?: string): string;
}

export interface CardConfig {
  type: string;
  device_id?: string;
  title?: string;
  compact?: boolean;
  entities?: Partial<Record<Role, string>>;
}

// role -> [domain, translation key]; the role name is the translation key unless noted
export const ROLES = {
  outdoor_temperature: ["sensor", "outdoor_temperature"],
  outdoor_average: ["sensor", "outdoor_temperature_average"],
  outdoor_average_1h: ["sensor", "outdoor_temperature_average_1h"],
  outdoor_unit_temperature: ["sensor", "outdoor_unit_temperature"],
  fan_speed_step: ["sensor", "fan_speed_step"],
  compressor_frequency: ["sensor", "compressor_frequency"],
  compressor_frequency_desired: ["sensor", "compressor_frequency_desired"],
  high_pressure: ["sensor", "high_pressure"],
  low_pressure: ["sensor", "low_pressure"],
  evaporator: ["sensor", "evaporator"],
  inverter_temperature: ["sensor", "inverter_temperature"],
  outdoor_unit_current: ["sensor", "outdoor_unit_current"],
  hot_gas: ["sensor", "hot_gas"],
  liquid_line: ["sensor", "liquid_line"],
  suction: ["sensor", "suction"],
  temperature_lift: ["sensor", "temperature_lift"],
  operating_state: ["sensor", "operating_state"],
  priority: ["sensor", "priority"],
  degree_minutes: ["sensor", "degree_minutes"],
  condenser_out: ["sensor", "condenser_out"],
  condenser_return: ["sensor", "condenser_return"],
  charge_pump_speed: ["sensor", "charge_pump_speed"],
  calculated_supply: ["sensor", "calculated_supply"],
  addition_power: ["sensor", "addition_power"],
  addition_steps: ["sensor", "addition_steps"],
  addition_supply: ["sensor", "addition_supply"],
  external_supply: ["sensor", "external_supply"],
  external_return: ["sensor", "external_return"],
  hot_water_top: ["sensor", "hot_water_top"],
  hot_water_charging: ["sensor", "hot_water_charging"],
  hot_water_mode: ["sensor", "hot_water_mode"],
  temporary_lux: ["sensor", "temporary_lux"],
  hw_start_economy: ["sensor", "hw_start_economy"],
  hw_start_normal: ["sensor", "hw_start_normal"],
  hw_start_luxury: ["sensor", "hw_start_luxury"],
  hw_stop_economy: ["sensor", "hw_stop_economy"],
  hw_stop_normal: ["sensor", "hw_stop_normal"],
  hw_stop_luxury: ["sensor", "hw_stop_luxury"],
  heat_output: ["sensor", "heat_output"],
  electric_power: ["sensor", "electric_power"],
  // the user's own meter, named by electric_power's meter_entity attribute (no translation key)
  power_meter: ["sensor", ""],
  cop: ["sensor", "cop"],
  cop_today: ["sensor", "cop_today"],
  compressor_starts: ["sensor", "compressor_starts"],
  compressor_operating_time: ["sensor", "compressor_operating_time"],
  compressor_running: ["binary_sensor", "compressor_running"],
  supply_pump: ["binary_sensor", "supply_pump"],
  defrosting: ["binary_sensor", "defrosting"],
  alarm: ["binary_sensor", "alarm_active"],
  protection: ["binary_sensor", "outdoor_unit_protection"],
  freeze_protection: ["binary_sensor", "freeze_protection"],
  stale: ["binary_sensor", "data_stale"],
  short_cycling: ["binary_sensor", "short_cycling"],
} as const satisfies Record<string, readonly [string, string]>;

export type Role = keyof typeof ROLES;
export type Entities = Partial<Record<Role, string>>;
