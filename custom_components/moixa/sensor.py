"""Sensor platform for the Moixa integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, UnitOfEnergy, UnitOfPower
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import dt as dt_util

from .coordinator import MoixaConfigEntry, MoixaCoordinator, MoixaData
from .entity import MoixaEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class MoixaSensorEntityDescription(SensorEntityDescription):
    """Sensor description with a typed value extractor."""

    value_fn: Callable[[MoixaData], float | datetime | None]


_SENSOR_DESCRIPTIONS: tuple[MoixaSensorEntityDescription, ...] = (
    MoixaSensorEntityDescription(
        key="battery_soc",
        translation_key="battery_soc",
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=1,
        value_fn=lambda d: d.battery_soc,
    ),
    MoixaSensorEntityDescription(
        key="soc_rate",
        translation_key="soc_rate",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=f"{PERCENTAGE}/h",
        suggested_display_precision=1,
        value_fn=lambda d: d.soc_rate_per_hour,
    ),
    MoixaSensorEntityDescription(
        key="soc_limit_time",
        translation_key="soc_limit_time",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda d: d.soc_limit_time,
    ),
    MoixaSensorEntityDescription(
        key="home_consumption",
        translation_key="home_consumption",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        value_fn=lambda d: d.consumption_w,
    ),
    MoixaSensorEntityDescription(
        key="grid_import",
        translation_key="grid_import",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        value_fn=lambda d: d.grid_import_w,
    ),
    MoixaSensorEntityDescription(
        key="grid_export",
        translation_key="grid_export",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        value_fn=lambda d: d.grid_export_w,
    ),
    MoixaSensorEntityDescription(
        key="solar_production",
        translation_key="solar_production",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        value_fn=lambda d: d.solar_w,
    ),
    MoixaSensorEntityDescription(
        key="battery_charging",
        translation_key="battery_charging",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        value_fn=lambda d: d.battery_charging_w,
    ),
    MoixaSensorEntityDescription(
        key="battery_discharging",
        translation_key="battery_discharging",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        value_fn=lambda d: d.battery_discharging_w,
    ),
)


@dataclass(frozen=True, kw_only=True)
class MoixaForecastSensorDescription(SensorEntityDescription):
    """Sensor description for 24-hour forecast sensors."""

    value_key: str  # key in the JTS row dict: "consumption_W" or "production_W"


_ENERGY_DESCRIPTIONS: tuple[MoixaSensorEntityDescription, ...] = (
    MoixaSensorEntityDescription(
        key="solar_energy",
        translation_key="solar_energy",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=3,
        value_fn=lambda d: d.solar_w,
    ),
    MoixaSensorEntityDescription(
        key="grid_import_energy",
        translation_key="grid_import_energy",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=3,
        value_fn=lambda d: d.grid_import_w,
    ),
    MoixaSensorEntityDescription(
        key="grid_export_energy",
        translation_key="grid_export_energy",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=3,
        value_fn=lambda d: d.grid_export_w,
    ),
    MoixaSensorEntityDescription(
        key="battery_charging_energy",
        translation_key="battery_charging_energy",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=3,
        value_fn=lambda d: d.battery_charging_w,
    ),
    MoixaSensorEntityDescription(
        key="battery_discharging_energy",
        translation_key="battery_discharging_energy",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=3,
        value_fn=lambda d: d.battery_discharging_w,
    ),
)


_FORECAST_DESCRIPTIONS: tuple[MoixaForecastSensorDescription, ...] = (
    MoixaForecastSensorDescription(
        key="forecast_consumption",
        translation_key="forecast_consumption",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        value_key="consumption_W",
    ),
    MoixaForecastSensorDescription(
        key="forecast_solar",
        translation_key="forecast_solar",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        value_key="production_W",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MoixaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Moixa sensors from a config entry."""
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [
        MoixaSensor(coordinator, description) for description in _SENSOR_DESCRIPTIONS
    ]
    entities += [
        MoixaForecastSensor(coordinator, description)
        for description in _FORECAST_DESCRIPTIONS
    ]
    entities.append(MoixaIntentSensor(coordinator))
    entities += [
        MoixaEnergySensor(coordinator, description) for description in _ENERGY_DESCRIPTIONS
    ]
    async_add_entities(entities)


class MoixaSensor(MoixaEntity, SensorEntity):
    """A single Moixa sensor backed by the coordinator."""

    entity_description: MoixaSensorEntityDescription

    def __init__(
        self,
        coordinator: MoixaCoordinator,
        description: MoixaSensorEntityDescription,
    ) -> None:
        """Create the sensor for one description."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | datetime | None:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)


class MoixaForecastSensor(MoixaEntity, SensorEntity):
    """Forecast sensor: state = next 30-min slot, attribute = full 24h series."""

    entity_description: MoixaForecastSensorDescription

    def __init__(
        self,
        coordinator: MoixaCoordinator,
        description: MoixaForecastSensorDescription,
    ) -> None:
        """Create the forecast sensor for one description."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | None:
        forecasts = self._forecasts
        if not forecasts:
            return None
        return forecasts[0].get(self.entity_description.value_key)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        forecasts = self._forecasts
        if not forecasts:
            return {}
        return {
            "forecast": [
                {"ts": row["ts"], "W": row.get(self.entity_description.value_key)}
                for row in forecasts
            ]
        }

    @property
    def _forecasts(self) -> list[dict] | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.forecasts


class MoixaIntentSensor(MoixaEntity, SensorEntity):
    """Sensor showing the current battery intent (balance/charge/discharge/idle)."""

    _attr_translation_key = "current_intent"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["balance", "charge_discharge", "idle"]

    def __init__(self, coordinator: MoixaCoordinator) -> None:
        """Create the current intent sensor."""
        super().__init__(coordinator, "current_intent")

    @property
    def native_value(self) -> str | None:
        """Return the current slot's intent kind, with '/' replaced by '_'."""
        series = self._intent_series
        if not series:
            return None
        kind = series[0].get("intent", {}).get("kind")
        return kind.replace("/", "_") if kind else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        series = self._intent_series
        if not series:
            return {}
        return {"schedule": series}

    @property
    def _intent_series(self) -> list[dict] | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.intent_series


class MoixaEnergySensor(MoixaEntity, SensorEntity, RestoreEntity):
    """Cumulative energy sensor that integrates watts over time between coordinator polls.

    Uses trapezoidal approximation. State persists across restarts via RestoreEntity.
    Resets the elapsed-time baseline on coordinator failure to avoid over-accumulation
    after an outage.
    """

    entity_description: MoixaSensorEntityDescription

    def __init__(
        self,
        coordinator: MoixaCoordinator,
        description: MoixaSensorEntityDescription,
    ) -> None:
        """Create the energy sensor for one description, starting at zero."""
        super().__init__(coordinator, description.key)
        self.entity_description = description
        self._accumulated_kwh: float = 0.0
        self._attr_native_value = 0.0
        self._last_update: datetime | None = None
        self._last_watts: float | None = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # Prime the elapsed-time baseline from current coordinator data so the
        # first real coordinator update accumulates correctly instead of being skipped.
        if self.coordinator.data is not None:
            current_watts = self.entity_description.value_fn(self.coordinator.data)
            if current_watts is not None:
                self._last_watts = current_watts
                self._last_update = dt_util.utcnow()
        # Restore accumulated total from before the last HA restart.
        if (last_state := await self.async_get_last_state()) is not None:
            try:
                self._accumulated_kwh = float(last_state.state)
                self._attr_native_value = round(self._accumulated_kwh, 4)
                self.async_write_ha_state()
            except (ValueError, TypeError):
                pass

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Keep the accumulated total when the entity_id changes in place."""
        super().async_entity_id_changed(old_entity_id)

    @callback
    def _handle_coordinator_update(self) -> None:
        if self.coordinator.last_update_success and self.coordinator.data is not None:
            current_watts = self.entity_description.value_fn(self.coordinator.data)
            now = dt_util.utcnow()
            if (
                self._last_update is not None
                and self._last_watts is not None
                and current_watts is not None
            ):
                elapsed_hours = (now - self._last_update).total_seconds() / 3600
                avg_watts = (self._last_watts + current_watts) / 2
                self._accumulated_kwh += max(0.0, avg_watts * elapsed_hours / 1000)
            if current_watts is not None:
                self._last_watts = current_watts
                self._last_update = now
            self._attr_native_value = round(self._accumulated_kwh, 4)
        else:
            # Reset baseline so the next successful poll doesn't count the outage gap.
            self._last_update = None
        self.async_write_ha_state()
