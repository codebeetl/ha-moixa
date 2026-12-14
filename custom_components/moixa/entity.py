"""Base entity for the Moixa integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MoixaCoordinator


class MoixaEntity(CoordinatorEntity[MoixaCoordinator]):
    """Coordinator entity attached to the Moixa battery device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: MoixaCoordinator, key: str) -> None:
        """Set the unique id from the site id and key, and attach the device."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.site_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.site_id)},
            name="Moixa GridShare",
            manufacturer="Moixa",
            model="Smart Battery",
        )
