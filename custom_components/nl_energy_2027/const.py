"""Constants for NL Energy 2027."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "nl_energy_2027"
PLATFORMS: Final = ["sensor"]

CONF_GRID_IMPORT: Final = "grid_import_entity"
CONF_GRID_EXPORT: Final = "grid_export_entity"
CONF_SOLAR_PRODUCTION: Final = "solar_production_entity"
CONF_ANALYSIS_YEAR: Final = "analysis_year"
CONF_BUY_PRICE: Final = "buy_price"
CONF_SELL_PRICE: Final = "sell_price"
CONF_FEED_IN_COST_MODE: Final = "feed_in_cost_mode"
CONF_FEED_IN_COST_VALUE: Final = "feed_in_cost_value"
CONF_FEED_IN_COST_TIERS: Final = "feed_in_cost_tiers"
CONF_BATTERY_CAPACITIES: Final = "battery_capacities"
CONF_BATTERY_CHARGE_POWER: Final = "battery_charge_power"
CONF_BATTERY_DISCHARGE_POWER: Final = "battery_discharge_power"
CONF_BATTERY_CHARGE_EFFICIENCY: Final = "battery_charge_efficiency"
CONF_BATTERY_DISCHARGE_EFFICIENCY: Final = "battery_discharge_efficiency"
CONF_BATTERY_MIN_SOC: Final = "battery_min_soc_percent"
CONF_BATTERY_MAX_SOC: Final = "battery_max_soc_percent"
CONF_BATTERY_COST_PER_KWH: Final = "battery_cost_per_kwh"
CONF_BATTERY_LIFETIME_YEARS: Final = "battery_lifetime_years"
CONF_UPDATE_INTERVAL_MINUTES: Final = "update_interval_minutes"

FEED_IN_COST_NONE: Final = "none"
FEED_IN_COST_PER_KWH: Final = "per_kwh"
FEED_IN_COST_FIXED_YEAR: Final = "fixed_year"
FEED_IN_COST_ANNUAL_TIERS: Final = "annual_tiers"
FEED_IN_COST_MODES: Final = [
    FEED_IN_COST_NONE,
    FEED_IN_COST_PER_KWH,
    FEED_IN_COST_FIXED_YEAR,
    FEED_IN_COST_ANNUAL_TIERS,
]

DEFAULT_ANALYSIS_YEAR: Final = 2026
DEFAULT_BUY_PRICE: Final = 0.30
DEFAULT_SELL_PRICE: Final = 0.10
DEFAULT_FEED_IN_COST_MODE: Final = FEED_IN_COST_NONE
DEFAULT_FEED_IN_COST_VALUE: Final = 0.0
DEFAULT_FEED_IN_COST_TIERS: Final = "0:0;500:25;1000:50;2000:100;3000:150;5000:250"
DEFAULT_BATTERY_CAPACITIES: Final = "0,5,10,15,20,25,30,40,50,60,80"
DEFAULT_BATTERY_CHARGE_POWER: Final = 5.0
DEFAULT_BATTERY_DISCHARGE_POWER: Final = 5.0
DEFAULT_BATTERY_CHARGE_EFFICIENCY: Final = 0.95
DEFAULT_BATTERY_DISCHARGE_EFFICIENCY: Final = 0.95
DEFAULT_BATTERY_MIN_SOC: Final = 10.0
DEFAULT_BATTERY_MAX_SOC: Final = 95.0
DEFAULT_BATTERY_COST_PER_KWH: Final = 600.0
DEFAULT_BATTERY_LIFETIME_YEARS: Final = 12
DEFAULT_UPDATE_INTERVAL_MINUTES: Final = 60

SERVICE_RECALCULATE: Final = "recalculate"
