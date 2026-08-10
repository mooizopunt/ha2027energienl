"""NL Energy 2027 integration."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall

from .const import DOMAIN, PLATFORMS, SERVICE_RECALCULATE
from .coordinator import NLEnergy2027Coordinator


type NLEnergy2027ConfigEntry = ConfigEntry[NLEnergy2027Coordinator]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up integration-level actions."""
    hass.data.setdefault(DOMAIN, {})

    async def async_recalculate(call: ServiceCall) -> None:
        entry_id = call.data.get("entry_id")
        coordinators: list[NLEnergy2027Coordinator] = []
        if entry_id:
            coordinator = hass.data[DOMAIN].get(entry_id)
            if coordinator:
                coordinators.append(coordinator)
        else:
            coordinators.extend(hass.data[DOMAIN].values())
        for coordinator in coordinators:
            await coordinator.async_request_refresh()

    if not hass.services.has_service(DOMAIN, SERVICE_RECALCULATE):
        hass.services.async_register(
            DOMAIN,
            SERVICE_RECALCULATE,
            async_recalculate,
            schema=vol.Schema({vol.Optional("entry_id"): str}),
        )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: NLEnergy2027ConfigEntry) -> bool:
    """Set up NL Energy 2027 from a config entry."""
    coordinator = NLEnergy2027Coordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: NLEnergy2027ConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unloaded
