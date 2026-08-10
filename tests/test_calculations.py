"""Basic calculation tests."""

from custom_components.nl_energy_2027.calculations import (
    HourSample,
    calculate_scenarios,
    cost_with_saldering_2026,
    feed_in_cost,
)


def test_saldering_import_exceeds_export() -> None:
    assert cost_with_saldering_2026(3000, 2000, 0.30, 0.10) == 300.0


def test_feed_in_per_kwh() -> None:
    assert feed_in_cost(1000, "per_kwh", 0.05, "") == 50.0


def test_battery_reduces_grid_flows() -> None:
    samples = [
        HourSample(grid_import=0, grid_export=4, solar_production=5),
        HourSample(grid_import=3, grid_export=0, solar_production=0),
    ]
    result = calculate_scenarios(
        samples,
        buy_price=0.30,
        sell_price=0.10,
        feed_cost_mode="none",
        feed_cost_value=0,
        feed_cost_tiers="",
        battery_capacities=[0, 5],
        battery_charge_power=5,
        battery_discharge_power=5,
        battery_charge_efficiency=0.95,
        battery_discharge_efficiency=0.95,
        battery_min_soc_percent=0,
        battery_max_soc_percent=100,
        battery_cost_per_kwh=0,
        battery_lifetime_years=10,
    )
    five = next(row for row in result.battery_results if row.capacity_kwh == 5)
    assert five.grid_import_kwh < 3
    assert five.grid_export_kwh < 4
    assert five.operational_cost_eur < result.cost_2027_eur
