"""Select platform for the Moixa integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import MoixaConfigEntry, MoixaCoordinator
from .entity import MoixaEntity
from .moixa_api.schedule_windows import plan_to_windows, utc_offset_minutes
from .windows import window_to_dict

OPERATION_MODES = ["smart", "schedule", "simple"]

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MoixaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Moixa select entities from a config entry."""
    async_add_entities([MoixaOperationModeSelect(entry.runtime_data)])


class MoixaOperationModeSelect(MoixaEntity, SelectEntity):
    """Select entity for the battery operation mode."""

    _attr_translation_key = "operation_mode"
    _attr_options = OPERATION_MODES

    def __init__(self, coordinator: MoixaCoordinator) -> None:
        """Create the operation mode select."""
        super().__init__(coordinator, "operation_mode")

    @property
    def current_option(self) -> str | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.operation_mode

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if self.coordinator.data is None or self.coordinator.data.schedule is None:
            return {}
        schedule = self.coordinator.data.schedule
        offset = utc_offset_minutes(self.hass.config.time_zone)
        return {
            "schedule": schedule,
            "windows": [window_to_dict(w) for w in plan_to_windows(schedule, offset)],
        }

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_set_operation_mode(option)
