"""Pure calculation helpers for NL Energy 2027.

This module intentionally has no Home Assistant imports so the financial and
battery logic can be unit-tested outside Home Assistant.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from .const import (
    FEED_IN_COST_ANNUAL_TIERS,
    FEED_IN_COST_FIXED_YEAR,
    FEED_IN_COST_NONE,
    FEED_IN_COST_PER_KWH,
)


@dataclass(slots=True, frozen=True)
class HourSample:
    """Energy flows for one hourly statistics bucket, in kWh."""

    grid_import: float
    grid_export: float
    solar_production: float | None = None


@dataclass(slots=True, frozen=True)
class BatterySettings:
    """Battery model settings."""

    capacity_kwh: float
    charge_power_kw: float
    discharge_power_kw: float
    charge_efficiency: float
    discharge_efficiency: float
    min_soc_percent: float
    max_soc_percent: float
    cost_per_kwh: float
    lifetime_years: float


@dataclass(slots=True)
class BatteryResult:
    """Result for one battery capacity."""

    capacity_kwh: float
    grid_import_kwh: float
    grid_export_kwh: float
    battery_charged_from_pv_kwh: float
    battery_delivered_kwh: float
    battery_losses_kwh: float
    operational_cost_eur: float
    annualized_battery_cost_eur: float
    total_cost_including_battery_eur: float
    operational_savings_eur: float
    financial_savings_eur: float
    equivalent_cycles: float


@dataclass(slots=True)
class ScenarioResult:
    """Full scenario calculation."""

    grid_import_kwh: float
    grid_export_kwh: float
    solar_production_kwh: float | None
    direct_self_consumption_kwh: float | None
    self_consumption_percent: float | None
    cost_saldering_2026_eur: float
    cost_2027_eur: float
    feed_in_costs_eur: float
    feed_in_revenue_eur: float
    net_feed_in_revenue_eur: float
    effective_feed_in_rate_eur_per_kwh: float
    self_consumption_savings_eur: float | None
    extra_cost_2027_eur: float
    battery_results: list[BatteryResult]
    optimal_financial_capacity_kwh: float
    optimal_technical_capacity_kwh: float


def _clean(value: float | int | None) -> float:
    try:
        number = float(value or 0.0)
    except (TypeError, ValueError):
        return 0.0
    if not isfinite(number):
        return 0.0
    return max(0.0, number)


def parse_capacities(value: str) -> list[float]:
    """Parse comma separated battery capacities and always include 0 kWh."""

    values: set[float] = {0.0}
    for item in (value or "").replace(";", ",").split(","):
        item = item.strip().replace(",", ".")
        if not item:
            continue
        try:
            number = float(item)
        except ValueError:
            continue
        if isfinite(number) and number >= 0:
            values.add(round(number, 3))
    return sorted(values)


def parse_tiers(value: str) -> list[tuple[float, float]]:
    """Parse annual feed-in cost tiers.

    Format: ``0:0;500:25;1000:50``. The left side is the minimum annual
    exported kWh for the tier; the right side is the annual cost in euros.
    """

    tiers: list[tuple[float, float]] = []
    for item in (value or "").split(";"):
        if ":" not in item:
            continue
        threshold_raw, cost_raw = item.split(":", 1)
        try:
            threshold = max(0.0, float(threshold_raw.strip().replace(",", ".")))
            cost = max(0.0, float(cost_raw.strip().replace(",", ".")))
        except ValueError:
            continue
        tiers.append((threshold, cost))
    return sorted(tiers, key=lambda row: row[0])


def feed_in_cost(
    export_kwh: float,
    mode: str,
    value: float,
    tiers: str,
    period_fraction: float = 1.0,
) -> float:
    """Calculate feed-in costs for a period."""

    export_kwh = _clean(export_kwh)
    value = _clean(value)
    period_fraction = min(1.0, max(0.0, period_fraction))

    if mode == FEED_IN_COST_NONE:
        return 0.0
    if mode == FEED_IN_COST_PER_KWH:
        return export_kwh * value
    if mode == FEED_IN_COST_FIXED_YEAR:
        return value * period_fraction
    if mode == FEED_IN_COST_ANNUAL_TIERS:
        tier_cost = 0.0
        for threshold, annual_cost in parse_tiers(tiers):
            if export_kwh >= threshold:
                tier_cost = annual_cost
            else:
                break
        return tier_cost * period_fraction
    return 0.0


def cost_with_saldering_2026(
    grid_import_kwh: float,
    grid_export_kwh: float,
    buy_price: float,
    sell_price: float,
) -> float:
    """Simplified annual saldering model.

    Imported and exported kWh are netted first. Excess export is valued at the
    configured feed-in price. Fixed supplier charges are intentionally outside
    this model because they are identical between compared scenarios in most
    contracts.
    """

    imported = _clean(grid_import_kwh)
    exported = _clean(grid_export_kwh)
    buy_price = max(0.0, float(buy_price))
    sell_price = max(0.0, float(sell_price))

    if imported >= exported:
        return (imported - exported) * buy_price
    return -(exported - imported) * sell_price


def cost_without_saldering_2027(
    grid_import_kwh: float,
    grid_export_kwh: float,
    buy_price: float,
    sell_price: float,
    feed_cost_mode: str,
    feed_cost_value: float,
    feed_cost_tiers: str,
    period_fraction: float = 1.0,
) -> tuple[float, float, float]:
    """Return (net cost, feed-in revenue, feed-in costs)."""

    imported = _clean(grid_import_kwh)
    exported = _clean(grid_export_kwh)
    revenue = exported * max(0.0, float(sell_price))
    return_cost = feed_in_cost(
        exported,
        feed_cost_mode,
        feed_cost_value,
        feed_cost_tiers,
        period_fraction,
    )
    net = imported * max(0.0, float(buy_price)) - revenue + return_cost
    return net, revenue, return_cost


def simulate_battery(
    samples: list[HourSample],
    settings: BatterySettings,
    buy_price: float,
    sell_price: float,
    feed_cost_mode: str,
    feed_cost_value: float,
    feed_cost_tiers: str,
    baseline_cost_2027_eur: float,
    period_fraction: float = 1.0,
) -> BatteryResult:
    """Simulate a battery from historic grid import/export hour buckets.

    The model charges only from historical grid export (surplus PV) and
    discharges only against historical grid import. This means it can replay
    existing Home Assistant Energy history without requiring a reconstructed
    sub-hourly household load profile.
    """

    capacity = max(0.0, settings.capacity_kwh)
    if capacity <= 0:
        imported = sum(_clean(x.grid_import) for x in samples)
        exported = sum(_clean(x.grid_export) for x in samples)
        cost, _, _ = cost_without_saldering_2027(
            imported,
            exported,
            buy_price,
            sell_price,
            feed_cost_mode,
            feed_cost_value,
            feed_cost_tiers,
            period_fraction,
        )
        return BatteryResult(
            capacity_kwh=0.0,
            grid_import_kwh=imported,
            grid_export_kwh=exported,
            battery_charged_from_pv_kwh=0.0,
            battery_delivered_kwh=0.0,
            battery_losses_kwh=0.0,
            operational_cost_eur=cost,
            annualized_battery_cost_eur=0.0,
            total_cost_including_battery_eur=cost,
            operational_savings_eur=baseline_cost_2027_eur - cost,
            financial_savings_eur=baseline_cost_2027_eur - cost,
            equivalent_cycles=0.0,
        )

    charge_eff = min(1.0, max(0.01, settings.charge_efficiency))
    discharge_eff = min(1.0, max(0.01, settings.discharge_efficiency))
    min_soc = capacity * min(1.0, max(0.0, settings.min_soc_percent / 100.0))
    max_soc = capacity * min(1.0, max(0.0, settings.max_soc_percent / 100.0))
    if max_soc < min_soc:
        min_soc, max_soc = max_soc, min_soc
    soc = min_soc

    grid_import = 0.0
    grid_export = 0.0
    charged_from_pv = 0.0
    delivered = 0.0
    losses = 0.0
    discharged_from_soc = 0.0

    for sample in samples:
        hourly_export = _clean(sample.grid_export)
        hourly_import = _clean(sample.grid_import)

        room_stored = max(0.0, max_soc - soc)
        charge_input_limit = room_stored / charge_eff
        charge_input = min(
            hourly_export,
            max(0.0, settings.charge_power_kw),
            charge_input_limit,
        )
        stored = charge_input * charge_eff
        soc += stored
        charged_from_pv += charge_input
        losses += charge_input - stored
        hourly_export -= charge_input

        available_stored = max(0.0, soc - min_soc)
        deliverable = available_stored * discharge_eff
        discharge_to_house = min(
            hourly_import,
            max(0.0, settings.discharge_power_kw),
            deliverable,
        )
        stored_used = discharge_to_house / discharge_eff
        soc -= stored_used
        delivered += discharge_to_house
        discharged_from_soc += stored_used
        losses += stored_used - discharge_to_house
        hourly_import -= discharge_to_house

        grid_import += hourly_import
        grid_export += hourly_export

    operational_cost, _, _ = cost_without_saldering_2027(
        grid_import,
        grid_export,
        buy_price,
        sell_price,
        feed_cost_mode,
        feed_cost_value,
        feed_cost_tiers,
        period_fraction,
    )

    lifetime = max(1.0, settings.lifetime_years)
    annualized_cost = capacity * max(0.0, settings.cost_per_kwh) / lifetime
    # For partial periods, compare like-for-like by prorating annualized capex.
    annualized_cost_period = annualized_cost * max(0.0, min(1.0, period_fraction))
    total_cost = operational_cost + annualized_cost_period
    cycles = discharged_from_soc / capacity if capacity > 0 else 0.0

    return BatteryResult(
        capacity_kwh=capacity,
        grid_import_kwh=grid_import,
        grid_export_kwh=grid_export,
        battery_charged_from_pv_kwh=charged_from_pv,
        battery_delivered_kwh=delivered,
        battery_losses_kwh=losses,
        operational_cost_eur=operational_cost,
        annualized_battery_cost_eur=annualized_cost_period,
        total_cost_including_battery_eur=total_cost,
        operational_savings_eur=baseline_cost_2027_eur - operational_cost,
        financial_savings_eur=baseline_cost_2027_eur - total_cost,
        equivalent_cycles=cycles,
    )


def calculate_scenarios(
    samples: list[HourSample],
    *,
    buy_price: float,
    sell_price: float,
    feed_cost_mode: str,
    feed_cost_value: float,
    feed_cost_tiers: str,
    battery_capacities: list[float],
    battery_charge_power: float,
    battery_discharge_power: float,
    battery_charge_efficiency: float,
    battery_discharge_efficiency: float,
    battery_min_soc_percent: float,
    battery_max_soc_percent: float,
    battery_cost_per_kwh: float,
    battery_lifetime_years: float,
    period_fraction: float = 1.0,
) -> ScenarioResult:
    """Calculate 2026, 2027 and battery scenarios."""

    imported = sum(_clean(row.grid_import) for row in samples)
    exported = sum(_clean(row.grid_export) for row in samples)

    solar_values = [row.solar_production for row in samples if row.solar_production is not None]
    solar_total: float | None = None
    direct_self: float | None = None
    self_pct: float | None = None
    self_savings: float | None = None
    if solar_values:
        solar_total = sum(_clean(value) for value in solar_values)
        direct_self = max(0.0, solar_total - exported)
        self_pct = (direct_self / solar_total * 100.0) if solar_total > 0 else 0.0
        # Value of using one PV kWh directly instead of exporting it.
        avoided_feed_cost_per_kwh = (
            max(0.0, feed_cost_value) if feed_cost_mode == FEED_IN_COST_PER_KWH else 0.0
        )
        self_savings = direct_self * max(
            0.0, buy_price - sell_price + avoided_feed_cost_per_kwh
        )

    cost_2026 = cost_with_saldering_2026(imported, exported, buy_price, sell_price)
    cost_2027, feed_revenue, feed_costs = cost_without_saldering_2027(
        imported,
        exported,
        buy_price,
        sell_price,
        feed_cost_mode,
        feed_cost_value,
        feed_cost_tiers,
        period_fraction,
    )

    battery_results: list[BatteryResult] = []
    capacities = sorted(set(max(0.0, x) for x in battery_capacities) | {0.0})
    for capacity in capacities:
        battery_results.append(
            simulate_battery(
                samples,
                BatterySettings(
                    capacity_kwh=capacity,
                    charge_power_kw=battery_charge_power,
                    discharge_power_kw=battery_discharge_power,
                    charge_efficiency=battery_charge_efficiency,
                    discharge_efficiency=battery_discharge_efficiency,
                    min_soc_percent=battery_min_soc_percent,
                    max_soc_percent=battery_max_soc_percent,
                    cost_per_kwh=battery_cost_per_kwh,
                    lifetime_years=battery_lifetime_years,
                ),
                buy_price,
                sell_price,
                feed_cost_mode,
                feed_cost_value,
                feed_cost_tiers,
                cost_2027,
                period_fraction,
            )
        )

    technical = min(
        battery_results,
        key=lambda row: (row.operational_cost_eur, row.capacity_kwh),
    )
    financial = min(
        battery_results,
        key=lambda row: (row.total_cost_including_battery_eur, row.capacity_kwh),
    )

    effective_rate = (
        (feed_revenue - feed_costs) / exported if exported > 0 else 0.0
    )

    return ScenarioResult(
        grid_import_kwh=imported,
        grid_export_kwh=exported,
        solar_production_kwh=solar_total,
        direct_self_consumption_kwh=direct_self,
        self_consumption_percent=self_pct,
        cost_saldering_2026_eur=cost_2026,
        cost_2027_eur=cost_2027,
        feed_in_costs_eur=feed_costs,
        feed_in_revenue_eur=feed_revenue,
        net_feed_in_revenue_eur=feed_revenue - feed_costs,
        effective_feed_in_rate_eur_per_kwh=effective_rate,
        self_consumption_savings_eur=self_savings,
        extra_cost_2027_eur=cost_2027 - cost_2026,
        battery_results=battery_results,
        optimal_financial_capacity_kwh=financial.capacity_kwh,
        optimal_technical_capacity_kwh=technical.capacity_kwh,
    )
