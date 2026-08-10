"""Sensor platform for NL Energy 2027."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CURRENCY_EURO, PERCENTAGE, UnitOfEnergy
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .calculations import BatteryResult, ScenarioResult
from .const import DOMAIN
from .coordinator import NLEnergy2027Coordinator


@dataclass(frozen=True, kw_only=True)
class NLEnergySensorDescription(SensorEntityDescription):
    """Description of an NL Energy 2027 sensor."""

    value_fn: Callable[[ScenarioResult, NLEnergy2027Coordinator], float | int | str | None]
    attrs_fn: Callable[[ScenarioResult, NLEnergy2027Coordinator], dict[str, Any]] | None = None


def _optimal_financial(result: ScenarioResult) -> BatteryResult:
    return min(
        result.battery_results,
        key=lambda row: (row.total_cost_including_battery_eur, row.capacity_kwh),
    )


def _optimal_technical(result: ScenarioResult) -> BatteryResult:
    return min(
        result.battery_results,
        key=lambda row: (row.operational_cost_eur, row.capacity_kwh),
    )


def _scenario_attrs(result: ScenarioResult, coordinator: NLEnergy2027Coordinator) -> dict[str, Any]:
    rows = []
    for row in result.battery_results:
        rows.append(
            {
                "capacity_kwh": round(row.capacity_kwh, 3),
                "grid_import_kwh": round(row.grid_import_kwh, 3),
                "grid_export_kwh": round(row.grid_export_kwh, 3),
                "operational_cost_eur": round(row.operational_cost_eur, 2),
                "annualized_battery_cost_eur": round(row.annualized_battery_cost_eur, 2),
                "total_cost_eur": round(row.total_cost_including_battery_eur, 2),
                "operational_savings_eur": round(row.operational_savings_eur, 2),
                "financial_savings_eur": round(row.financial_savings_eur, 2),
                "battery_delivered_kwh": round(row.battery_delivered_kwh, 3),
                "battery_losses_kwh": round(row.battery_losses_kwh, 3),
                "equivalent_cycles": round(row.equivalent_cycles, 1),
            }
        )
    return {
        "analysis_year": coordinator.data.get("analysis_year"),
        "period_start": coordinator.data.get("period_start"),
        "period_end": coordinator.data.get("period_end"),
        "complete_year": coordinator.data.get("complete_year"),
        "hours_processed": coordinator.data.get("hours"),
        "scenarios": rows,
    }


SENSORS: tuple[NLEnergySensorDescription, ...] = (
    NLEnergySensorDescription(
        key="cost_saldering_2026",
        translation_key="cost_saldering_2026",
        native_unit_of_measurement=CURRENCY_EURO,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda r, c: r.cost_saldering_2026_eur,
    ),
    NLEnergySensorDescription(
        key="cost_2027",
        translation_key="cost_2027",
        native_unit_of_measurement=CURRENCY_EURO,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda r, c: r.cost_2027_eur,
    ),
    NLEnergySensorDescription(
        key="feed_in_costs",
        translation_key="feed_in_costs",
        native_unit_of_measurement=CURRENCY_EURO,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda r, c: r.feed_in_costs_eur,
    ),
    NLEnergySensorDescription(
        key="feed_in_revenue",
        translation_key="feed_in_revenue",
        native_unit_of_measurement=CURRENCY_EURO,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda r, c: r.feed_in_revenue_eur,
    ),
    NLEnergySensorDescription(
        key="net_feed_in_revenue",
        translation_key="net_feed_in_revenue",
        native_unit_of_measurement=CURRENCY_EURO,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda r, c: r.net_feed_in_revenue_eur,
    ),
    NLEnergySensorDescription(
        key="effective_feed_in_rate",
        translation_key="effective_feed_in_rate",
        native_unit_of_measurement="€/kWh",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
        value_fn=lambda r, c: r.effective_feed_in_rate_eur_per_kwh,
    ),
    NLEnergySensorDescription(
        key="direct_self_consumption",
        translation_key="direct_self_consumption",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=1,
        value_fn=lambda r, c: r.direct_self_consumption_kwh,
    ),
    NLEnergySensorDescription(
        key="self_consumption_percent",
        translation_key="self_consumption_percent",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda r, c: r.self_consumption_percent,
    ),
    NLEnergySensorDescription(
        key="self_consumption_savings",
        translation_key="self_consumption_savings",
        native_unit_of_measurement=CURRENCY_EURO,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda r, c: r.self_consumption_savings_eur,
    ),
    NLEnergySensorDescription(
        key="cost_2027_with_battery",
        translation_key="cost_2027_with_battery",
        native_unit_of_measurement=CURRENCY_EURO,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda r, c: _optimal_financial(r).operational_cost_eur,
    ),
    NLEnergySensorDescription(
        key="battery_savings",
        translation_key="battery_savings",
        native_unit_of_measurement=CURRENCY_EURO,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda r, c: _optimal_financial(r).operational_savings_eur,
    ),
    NLEnergySensorDescription(
        key="optimal_battery_capacity",
        translation_key="optimal_battery_capacity",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda r, c: r.optimal_financial_capacity_kwh,
        attrs_fn=_scenario_attrs,
    ),
    NLEnergySensorDescription(
        key="technical_optimal_battery_capacity",
        translation_key="technical_optimal_battery_capacity",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda r, c: r.optimal_technical_capacity_kwh,
    ),
    NLEnergySensorDescription(
        key="financial_battery_result",
        translation_key="financial_battery_result",
        native_unit_of_measurement=CURRENCY_EURO,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda r, c: _optimal_financial(r).financial_savings_eur,
    ),
    NLEnergySensorDescription(
        key="extra_cost_2027",
        translation_key="extra_cost_2027",
        native_unit_of_measurement=CURRENCY_EURO,
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda r, c: r.extra_cost_2027_eur,
    ),
    NLEnergySensorDescription(
        key="grid_import",
        translation_key="grid_import",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=1,
        value_fn=lambda r, c: r.grid_import_kwh,
    ),
    NLEnergySensorDescription(
        key="grid_export",
        translation_key="grid_export",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=1,
        value_fn=lambda r, c: r.grid_export_kwh,
    ),
    NLEnergySensorDescription(
        key="solar_production",
        translation_key="solar_production",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=1,
        value_fn=lambda r, c: r.solar_production_kwh,
    ),
    NLEnergySensorDescription(
        key="hours_processed",
        translation_key="hours_processed",
        native_unit_of_measurement="h",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda r, c: c.data.get("hours"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up NL Energy 2027 sensors."""
    coordinator: NLEnergy2027Coordinator = entry.runtime_data
    async_add_entities(
        NLEnergy2027Sensor(coordinator, entry, description) for description in SENSORS
    )


class NLEnergy2027Sensor(CoordinatorEntity[NLEnergy2027Coordinator], SensorEntity):
    """Representation of an NL Energy 2027 calculated sensor."""

    entity_description: NLEnergySensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: NLEnergy2027Coordinator,
        entry: ConfigEntry,
        description: NLEnergySensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="NL Energy 2027",
            manufacturer="NL Energy 2027 community integration",
            model="2027 scenario simulator",
            configuration_url="https://github.com/mooizopunt/nl_energy_2027",
        )

    @property
    def native_value(self) -> float | int | str | None:
        result = self.coordinator.result
        if result is None:
            return None
        value = self.entity_description.value_fn(result, self.coordinator)
        if isinstance(value, float):
            return round(value, 6)
        return value

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        result = self.coordinator.result
        if result is None:
            return None
        base = {
            "analysis_year": self.coordinator.data.get("analysis_year"),
            "period_start": self.coordinator.data.get("period_start"),
            "period_end": self.coordinator.data.get("period_end"),
            "complete_year": self.coordinator.data.get("complete_year"),
        }
        if self.entity_description.attrs_fn:
            base.update(self.entity_description.attrs_fn(result, self.coordinator))
        return base
