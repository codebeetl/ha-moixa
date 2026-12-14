"""Moixa GridShare integration."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, issue_registry as ir
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN, PLATFORMS
from .coordinator import MoixaConfigEntry, MoixaCoordinator
from .windows import WEEKDAYS, dict_to_window

_SET_MODE_SCHEMA = vol.Schema({
    vol.Required("mode"): vol.In(["smart", "schedule", "simple"]),
})

_ADD_INTENT_SCHEMA = vol.Schema({
    vol.Required("kind"): vol.In(["balance", "charge/discharge", "idle"]),
    vol.Required("duration_minutes"): vol.All(vol.Coerce(int), vol.Range(min=1, max=10080)),
    vol.Optional("position", default=-1): vol.Coerce(int),
    vol.Optional("soc_min", default=0.1): vol.All(vol.Coerce(float), vol.Range(min=0.0, max=1.0)),
    vol.Optional("soc_max", default=1.0): vol.All(vol.Coerce(float), vol.Range(min=0.0, max=1.0)),
    vol.Optional("power_watts"): vol.All(vol.Coerce(float), vol.Range(min=0, max=10000)),
})

_EDIT_INTENT_SCHEMA = vol.Schema({
    vol.Required("index"): vol.All(vol.Coerce(int), vol.Range(min=0)),
    vol.Optional("kind"): vol.In(["balance", "charge/discharge", "idle"]),
    vol.Optional("duration_minutes"): vol.All(vol.Coerce(int), vol.Range(min=1, max=10080)),
    vol.Optional("soc_min"): vol.All(vol.Coerce(float), vol.Range(min=0.0, max=1.0)),
    vol.Optional("soc_max"): vol.All(vol.Coerce(float), vol.Range(min=0.0, max=1.0)),
    vol.Optional("power_watts"): vol.All(vol.Coerce(float), vol.Range(min=0, max=10000)),
})

_SOC = vol.All(vol.Coerce(float), vol.Range(min=0.0, max=1.0))
_WATTS = vol.All(vol.Coerce(float), vol.Range(min=-10000, max=10000))

_WINDOW_SCHEMA = vol.Schema({
    vol.Required("start"): cv.time,
    vol.Required("end"): cv.time,
    vol.Required("kind"): vol.In(["balance", "charge/discharge", "idle"]),
    vol.Optional("days"): vol.All(cv.ensure_list, [vol.In(WEEKDAYS)]),
    vol.Optional("soc_min"): _SOC,
    vol.Optional("soc_max"): _SOC,
    vol.Optional("power_watts"): _WATTS,
    vol.Optional("power_watts_min"): _WATTS,
    vol.Optional("power_watts_max"): _WATTS,
})

_SET_SCHEDULE_SCHEMA = vol.Schema({
    vol.Required("windows"): [_WINDOW_SCHEMA],
})

_REMOVE_SLOT_SCHEMA = vol.Schema({
    vol.Required("index"): vol.All(vol.Coerce(int), vol.Range(min=0)),
})


CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


def _loaded_coordinators(hass: HomeAssistant) -> list[MoixaCoordinator]:
    """Return the coordinators of all loaded entries, or raise if none is loaded."""
    entries: list[MoixaConfigEntry] = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="no_loaded_entries"
        )
    return [entry.runtime_data for entry in entries]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the Moixa actions."""
    async def handle_set_operation_mode(call: ServiceCall) -> None:
        for coordinator in _loaded_coordinators(hass):
            await coordinator.async_set_operation_mode(call.data["mode"])

    async def handle_add_schedule_intent(call: ServiceCall) -> None:
        for coordinator in _loaded_coordinators(hass):
            await coordinator.async_add_schedule_intent(
                kind=call.data["kind"],
                duration_minutes=call.data["duration_minutes"],
                position=call.data["position"],
                soc_min=call.data["soc_min"],
                soc_max=call.data["soc_max"],
                power_watts=call.data.get("power_watts"),
            )

    async def handle_edit_schedule_intent(call: ServiceCall) -> None:
        changes = {key: value for key, value in call.data.items() if key != "index"}
        for coordinator in _loaded_coordinators(hass):
            await coordinator.async_edit_schedule_intent(call.data["index"], **changes)

    async def handle_set_schedule(call: ServiceCall) -> None:
        windows = [dict_to_window(window) for window in call.data["windows"]]
        for coordinator in _loaded_coordinators(hass):
            await coordinator.async_set_schedule(windows)

    async def handle_remove_schedule_slot(call: ServiceCall) -> None:
        for coordinator in _loaded_coordinators(hass):
            await coordinator.async_remove_schedule_slot(call.data["index"])

    hass.services.async_register(DOMAIN, "set_operation_mode", handle_set_operation_mode, schema=_SET_MODE_SCHEMA)
    hass.services.async_register(DOMAIN, "add_schedule_intent", handle_add_schedule_intent, schema=_ADD_INTENT_SCHEMA)
    hass.services.async_register(DOMAIN, "edit_schedule_intent", handle_edit_schedule_intent, schema=_EDIT_INTENT_SCHEMA)
    hass.services.async_register(DOMAIN, "set_schedule", handle_set_schedule, schema=_SET_SCHEDULE_SCHEMA)
    hass.services.async_register(DOMAIN, "remove_schedule_slot", handle_remove_schedule_slot, schema=_REMOVE_SLOT_SCHEMA)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: MoixaConfigEntry) -> bool:
    """Set up Moixa from a config entry."""
    coordinator = MoixaCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: MoixaConfigEntry) -> bool:
    """Migrate an entry to minor version 2, reporting the intent state rename."""
    if entry.version > 1:
        return False
    if entry.minor_version < 2:
        ir.async_create_issue(
            hass,
            DOMAIN,
            "intent_state_renamed",
            is_fixable=False,
            is_persistent=True,
            severity=ir.IssueSeverity.WARNING,
            translation_key="intent_state_renamed",
        )
        hass.config_entries.async_update_entry(entry, minor_version=2)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: MoixaConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
