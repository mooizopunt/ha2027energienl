"""Diagnostics support for NL Energy 2027."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict:
    """Return non-sensitive integration diagnostics."""
    coordinator = entry.runtime_data
    result = coordinator.result
    return {
        "entry": {
            "data": dict(entry.data),
            "options": dict(entry.options),
        },
        "coordinator": {
            key: value
            for key, value in (coordinator.data or {}).items()
            if key != "result"
        },
        "result": {
            "grid_import_kwh": result.grid_import_kwh if result else None,
            "grid_export_kwh": result.grid_export_kwh if result else None,
            "cost_saldering_2026_eur": result.cost_saldering_2026_eur if result else None,
            "cost_2027_eur": result.cost_2027_eur if result else None,
            "optimal_financial_capacity_kwh": result.optimal_financial_capacity_kwh if result else None,
        },
    }
