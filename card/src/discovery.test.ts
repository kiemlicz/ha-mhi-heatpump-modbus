import { describe, expect, it } from "vitest";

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
import type { Hass } from "./types";

function hass(): Hass {
  const entities = {
    "sensor.hp_outdoor": { entity_id: "sensor.hp_outdoor", device_id: "d1", platform: "mhi_heatpump", translation_key: "outdoor_temperature" },
    "sensor.hp_state": { entity_id: "sensor.hp_state", device_id: "d1", platform: "mhi_heatpump", translation_key: "operating_state" },
    "binary_sensor.hp_alarm": { entity_id: "binary_sensor.hp_alarm", device_id: "d1", platform: "mhi_heatpump", translation_key: "alarm_active" },
    "sensor.hp_alarm": { entity_id: "sensor.hp_alarm", device_id: "d1", platform: "mhi_heatpump", translation_key: "alarm" },
    "sensor.other_outdoor": { entity_id: "sensor.other_outdoor", device_id: "d2", platform: "mhi_heatpump", translation_key: "outdoor_temperature" },
    "sensor.hp_power": { entity_id: "sensor.hp_power", device_id: "d1", platform: "mhi_heatpump", translation_key: "electric_power" },
    "sensor.foreign": { entity_id: "sensor.foreign", device_id: "d3", platform: "other", translation_key: "outdoor_temperature" },
  };
  return {
    entities,
    devices: {},
    states: {
      "sensor.hp_outdoor": { entity_id: "sensor.hp_outdoor", state: "4.5", attributes: {} },
      "sensor.hp_state": { entity_id: "sensor.hp_state", state: "unavailable", attributes: {} },
      "sensor.hp_power": { entity_id: "sensor.hp_power", state: "1196", attributes: { unit_of_measurement: "W", meter_entity: "sensor.meter" } },
      "sensor.meter": { entity_id: "sensor.meter", state: "1.42", attributes: { unit_of_measurement: "kW" } },
    },
    language: "en",
  };
}

describe("discovery", () => {
  it("lists devices of the integration", () => {
    expect(findDevices(hass()).sort()).toEqual(["d1", "d2"]);
  });

  it("maps roles by domain and translation key on one device", () => {
    const found = discover(hass(), "d1");
    expect(found.outdoor_temperature).toBe("sensor.hp_outdoor");
    expect(found.operating_state).toBe("sensor.hp_state");
    expect(found.alarm).toBe("binary_sensor.hp_alarm");
    expect(found.cop).toBeUndefined();
  });

  it("lets overrides win", () => {
    expect(discover(hass(), "d1", { cop: "sensor.my_cop" }).cop).toBe("sensor.my_cop");
  });

  it("finds the user's meter through the estimate", () => {
    const found = discover(hass(), "d1");
    expect(found.electric_power).toBe("sensor.hp_power");
    expect(found.power_meter).toBe("sensor.meter");
    expect(discover(hass(), "d1", { power_meter: "sensor.other" }).power_meter).toBe("sensor.other");
    expect(discover(hass(), "d2").power_meter).toBeUndefined();
  });

  it("converts power to kW", () => {
    const h = hass();
    expect(powerKw(h, "sensor.hp_power")).toBeCloseTo(1.196);
    expect(powerKw(h, "sensor.meter")).toBe(1.42);
    expect(powerKw(h, "sensor.hp_outdoor")).toBeUndefined(); // no power unit
    expect(powerKw(h, undefined)).toBeUndefined();
  });

  it("parses numeric states", () => {
    const h = hass();
    expect(numberState(h, "sensor.hp_outdoor")).toBe(4.5);
    expect(numberState(h, "sensor.hp_state")).toBeUndefined();
    expect(numberState(h, undefined)).toBeUndefined();
  });
});

describe("drawing helpers", () => {
  it("scales the animation with speed", () => {
    expect(flowDuration(0, 100)).toBe(0);
    expect(flowDuration(undefined, 100)).toBe(0);
    expect(flowDuration(100, 100)).toBe(0.5);
    expect(flowDuration(200, 100)).toBe(0.5);
    expect(flowDuration(50, 100)).toBeCloseTo(2.25);
    expect(flowDuration(5, 0)).toBe(0);
  });

  it("routes the diverting valve", () => {
    expect(activePath("heating", "heating")).toBe("buffer");
    expect(activePath("hot_water", "standby")).toBe("hot_water");
    expect(activePath("heating", "defrost")).toBe("none");
    expect(activePath("off", "off")).toBe("none");
    expect(activePath(undefined, undefined)).toBe("none");
  });

  it("picks hot water thresholds by mode", () => {
    expect(hwThresholds("economy")).toEqual(["hw_start_economy", "hw_stop_economy"]);
    expect(hwThresholds("luxury")).toEqual(["hw_start_luxury", "hw_stop_luxury"]);
    expect(hwThresholds("smart")).toEqual(["hw_start_normal", "hw_stop_normal"]);
    expect(hwThresholds(undefined)).toEqual(["hw_start_normal", "hw_stop_normal"]);
  });

  it("places temperatures on the tank scale", () => {
    expect(tankLevel(undefined)).toBe(0);
    expect(tankLevel(10)).toBe(0);
    expect(tankLevel(40)).toBe(0.5);
    expect(tankLevel(80)).toBe(1);
  });

  it("colours water by temperature", () => {
    expect(waterColor(15)).toBe("hsl(210 70% 50%)");
    expect(waterColor(50)).toBe("hsl(0 70% 50%)");
    expect(waterColor(undefined)).toContain("disabled");
  });
});
