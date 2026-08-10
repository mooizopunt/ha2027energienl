"""Config flow for NL Energy 2027."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult, OptionsFlowWithReload
from homeassistant.helpers import selector

from .const import (
    CONF_ANALYSIS_YEAR,
    CONF_BATTERY_CAPACITIES,
    CONF_BATTERY_CHARGE_EFFICIENCY,
    CONF_BATTERY_CHARGE_POWER,
    CONF_BATTERY_COST_PER_KWH,
    CONF_BATTERY_DISCHARGE_EFFICIENCY,
    CONF_BATTERY_DISCHARGE_POWER,
    CONF_BATTERY_LIFETIME_YEARS,
    CONF_BATTERY_MAX_SOC,
    CONF_BATTERY_MIN_SOC,
    CONF_BUY_PRICE,
    CONF_FEED_IN_COST_MODE,
    CONF_FEED_IN_COST_TIERS,
    CONF_FEED_IN_COST_VALUE,
    CONF_GRID_EXPORT,
    CONF_GRID_IMPORT,
    CONF_SELL_PRICE,
    CONF_SOLAR_PRODUCTION,
    CONF_UPDATE_INTERVAL_MINUTES,
    DEFAULT_BATTERY_CAPACITIES,
    DEFAULT_BATTERY_CHARGE_EFFICIENCY,
    DEFAULT_BATTERY_CHARGE_POWER,
    DEFAULT_BATTERY_COST_PER_KWH,
    DEFAULT_BATTERY_DISCHARGE_EFFICIENCY,
    DEFAULT_BATTERY_DISCHARGE_POWER,
    DEFAULT_BATTERY_LIFETIME_YEARS,
    DEFAULT_BATTERY_MAX_SOC,
    DEFAULT_BATTERY_MIN_SOC,
    DEFAULT_BUY_PRICE,
    DEFAULT_FEED_IN_COST_MODE,
    DEFAULT_FEED_IN_COST_TIERS,
    DEFAULT_FEED_IN_COST_VALUE,
    DEFAULT_SELL_PRICE,
    DEFAULT_UPDATE_INTERVAL_MINUTES,
    DOMAIN,
    FEED_IN_COST_MODES,
)


def _entity_selector() -> selector.EntitySelector:
    return selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor"))


def _money_selector(step: float = 0.001) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(min=0, max=10, step=step, mode=selector.NumberSelectorMode.BOX)
    )


def _number(minimum: float, maximum: float, step: float = 1.0) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=minimum,
            max=maximum,
            step=step,
            mode=selector.NumberSelectorMode.BOX,
        )
    )


def _main_schema(defaults: dict[str, Any] | None = None) -> vol.Schema:
    defaults = defaults or {}
    current_year = datetime.now().year
    return vol.Schema(
        {
            vol.Required(
                CONF_GRID_IMPORT,
                default=defaults.get(CONF_GRID_IMPORT, vol.UNDEFINED),
            ): _entity_selector(),
            vol.Required(
                CONF_GRID_EXPORT,
                default=defaults.get(CONF_GRID_EXPORT, vol.UNDEFINED),
            ): _entity_selector(),
            vol.Optional(
                CONF_SOLAR_PRODUCTION,
                default=defaults.get(CONF_SOLAR_PRODUCTION, vol.UNDEFINED),
            ): _entity_selector(),
            vol.Required(
                CONF_ANALYSIS_YEAR,
                default=defaults.get(CONF_ANALYSIS_YEAR, current_year),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=2021,
                    max=current_year,
                    step=1,
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_BUY_PRICE,
                default=defaults.get(CONF_BUY_PRICE, DEFAULT_BUY_PRICE),
            ): _money_selector(),
            vol.Required(
                CONF_SELL_PRICE,
                default=defaults.get(CONF_SELL_PRICE, DEFAULT_SELL_PRICE),
            ): _money_selector(),
            vol.Required(
                CONF_FEED_IN_COST_MODE,
                default=defaults.get(CONF_FEED_IN_COST_MODE, DEFAULT_FEED_IN_COST_MODE),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=FEED_IN_COST_MODES,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                    translation_key="feed_in_cost_mode",
                )
            ),
            vol.Required(
                CONF_FEED_IN_COST_VALUE,
                default=defaults.get(CONF_FEED_IN_COST_VALUE, DEFAULT_FEED_IN_COST_VALUE),
            ): _number(0, 5000, 0.01),
            vol.Optional(
                CONF_FEED_IN_COST_TIERS,
                default=defaults.get(CONF_FEED_IN_COST_TIERS, DEFAULT_FEED_IN_COST_TIERS),
            ): selector.TextSelector(selector.TextSelectorConfig(multiline=False)),
        }
    )


def _battery_schema(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_BATTERY_CAPACITIES,
                default=defaults.get(CONF_BATTERY_CAPACITIES, DEFAULT_BATTERY_CAPACITIES),
            ): selector.TextSelector(),
            vol.Required(
                CONF_BATTERY_CHARGE_POWER,
                default=defaults.get(CONF_BATTERY_CHARGE_POWER, DEFAULT_BATTERY_CHARGE_POWER),
            ): _number(0.1, 50, 0.1),
            vol.Required(
                CONF_BATTERY_DISCHARGE_POWER,
                default=defaults.get(CONF_BATTERY_DISCHARGE_POWER, DEFAULT_BATTERY_DISCHARGE_POWER),
            ): _number(0.1, 50, 0.1),
            vol.Required(
                CONF_BATTERY_CHARGE_EFFICIENCY,
                default=defaults.get(
                    CONF_BATTERY_CHARGE_EFFICIENCY, DEFAULT_BATTERY_CHARGE_EFFICIENCY
                ),
            ): _number(0.5, 1.0, 0.01),
            vol.Required(
                CONF_BATTERY_DISCHARGE_EFFICIENCY,
                default=defaults.get(
                    CONF_BATTERY_DISCHARGE_EFFICIENCY,
                    DEFAULT_BATTERY_DISCHARGE_EFFICIENCY,
                ),
            ): _number(0.5, 1.0, 0.01),
            vol.Required(
                CONF_BATTERY_MIN_SOC,
                default=defaults.get(CONF_BATTERY_MIN_SOC, DEFAULT_BATTERY_MIN_SOC),
            ): _number(0, 100, 1),
            vol.Required(
                CONF_BATTERY_MAX_SOC,
                default=defaults.get(CONF_BATTERY_MAX_SOC, DEFAULT_BATTERY_MAX_SOC),
            ): _number(0, 100, 1),
            vol.Required(
                CONF_BATTERY_COST_PER_KWH,
                default=defaults.get(CONF_BATTERY_COST_PER_KWH, DEFAULT_BATTERY_COST_PER_KWH),
            ): _number(0, 5000, 10),
            vol.Required(
                CONF_BATTERY_LIFETIME_YEARS,
                default=defaults.get(
                    CONF_BATTERY_LIFETIME_YEARS, DEFAULT_BATTERY_LIFETIME_YEARS
                ),
            ): _number(1, 30, 1),
            vol.Required(
                CONF_UPDATE_INTERVAL_MINUTES,
                default=defaults.get(
                    CONF_UPDATE_INTERVAL_MINUTES, DEFAULT_UPDATE_INTERVAL_MINUTES
                ),
            ): _number(15, 1440, 15),
        }
    )


class NLEnergy2027ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for NL Energy 2027."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        if user_input is not None:
            return self.async_create_entry(title="NL Energy 2027", data=user_input)

        return self.async_show_form(step_id="user", data_schema=_main_schema())

    @staticmethod
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> config_entries.OptionsFlow:
        return NLEnergy2027OptionsFlow()


class NLEnergy2027OptionsFlow(OptionsFlowWithReload):
    """Manage NL Energy 2027 options."""

    def __init__(self) -> None:
        self._pending: dict[str, Any] = {}

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        defaults = {**self.config_entry.data, **self.config_entry.options}
        if user_input is not None:
            self._pending = user_input
            return await self.async_step_battery()
        return self.async_show_form(step_id="init", data_schema=_main_schema(defaults))

    async def async_step_battery(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        defaults = {**self.config_entry.data, **self.config_entry.options}
        if user_input is not None:
            return self.async_create_entry(data={**self._pending, **user_input})
        return self.async_show_form(step_id="battery", data_schema=_battery_schema(defaults))
