"""Data coordinator for NL Energy 2027."""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .calculations import HourSample, ScenarioResult, calculate_scenarios, parse_capacities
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
    DEFAULT_ANALYSIS_YEAR,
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
)

_LOGGER = logging.getLogger(__name__)


class NLEnergy2027Coordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinate recorder statistics and scenario calculations."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        options = {**entry.data, **entry.options}
        interval = int(options.get(CONF_UPDATE_INTERVAL_MINUTES, DEFAULT_UPDATE_INTERVAL_MINUTES))
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(minutes=max(15, interval)),
        )

    @property
    def settings(self) -> dict[str, Any]:
        """Merged setup and options values."""
        return {**self.entry.data, **self.entry.options}

    def _period(self) -> tuple[datetime, datetime, float, bool]:
        settings = self.settings
        now_local = dt_util.now()
        year = int(settings.get(CONF_ANALYSIS_YEAR, DEFAULT_ANALYSIS_YEAR))
        start_local = datetime(year, 1, 1, tzinfo=now_local.tzinfo)
        nominal_end_local = datetime(year + 1, 1, 1, tzinfo=now_local.tzinfo)
        end_local = min(nominal_end_local, now_local) if year == now_local.year else nominal_end_local
        if year > now_local.year:
            end_local = start_local
        elapsed = max(0.0, (end_local - start_local).total_seconds())
        full = max(1.0, (nominal_end_local - start_local).total_seconds())
        fraction = min(1.0, elapsed / full)
        complete = end_local >= nominal_end_local
        return (
            dt_util.as_utc(start_local),
            dt_util.as_utc(end_local),
            fraction,
            complete,
        )

    async def _async_update_data(self) -> dict[str, Any]:
        settings = self.settings
        start, end, period_fraction, complete = self._period()
        if end <= start:
            raise UpdateFailed("Het ingestelde analysejaar ligt in de toekomst")

        entity_ids = {
            settings[CONF_GRID_IMPORT],
            settings[CONF_GRID_EXPORT],
        }
        solar_entity = settings.get(CONF_SOLAR_PRODUCTION)
        if solar_entity:
            entity_ids.add(solar_entity)

        try:
            stats = await self.hass.async_add_executor_job(
                self._load_statistics,
                start,
                end,
                entity_ids,
            )
        except Exception as err:  # noqa: BLE001
            raise UpdateFailed(f"Kon Home Assistant statistieken niet lezen: {err}") from err

        import_entity = settings[CONF_GRID_IMPORT]
        export_entity = settings[CONF_GRID_EXPORT]
        if not stats.get(import_entity) or not stats.get(export_entity):
            raise UpdateFailed(
                "Geen uurlijkse long-term statistics gevonden voor netafname en/of teruglevering"
            )

        samples = self._merge_hourly_samples(
            stats,
            import_entity,
            export_entity,
            solar_entity,
        )
        if not samples:
            raise UpdateFailed("Geen overlappende energie-statistieken gevonden")

        result = calculate_scenarios(
            samples,
            buy_price=float(settings.get(CONF_BUY_PRICE, DEFAULT_BUY_PRICE)),
            sell_price=float(settings.get(CONF_SELL_PRICE, DEFAULT_SELL_PRICE)),
            feed_cost_mode=settings.get(CONF_FEED_IN_COST_MODE, DEFAULT_FEED_IN_COST_MODE),
            feed_cost_value=float(settings.get(CONF_FEED_IN_COST_VALUE, DEFAULT_FEED_IN_COST_VALUE)),
            feed_cost_tiers=settings.get(CONF_FEED_IN_COST_TIERS, DEFAULT_FEED_IN_COST_TIERS),
            battery_capacities=parse_capacities(
                settings.get(CONF_BATTERY_CAPACITIES, DEFAULT_BATTERY_CAPACITIES)
            ),
            battery_charge_power=float(
                settings.get(CONF_BATTERY_CHARGE_POWER, DEFAULT_BATTERY_CHARGE_POWER)
            ),
            battery_discharge_power=float(
                settings.get(CONF_BATTERY_DISCHARGE_POWER, DEFAULT_BATTERY_DISCHARGE_POWER)
            ),
            battery_charge_efficiency=float(
                settings.get(CONF_BATTERY_CHARGE_EFFICIENCY, DEFAULT_BATTERY_CHARGE_EFFICIENCY)
            ),
            battery_discharge_efficiency=float(
                settings.get(
                    CONF_BATTERY_DISCHARGE_EFFICIENCY,
                    DEFAULT_BATTERY_DISCHARGE_EFFICIENCY,
                )
            ),
            battery_min_soc_percent=float(
                settings.get(CONF_BATTERY_MIN_SOC, DEFAULT_BATTERY_MIN_SOC)
            ),
            battery_max_soc_percent=float(
                settings.get(CONF_BATTERY_MAX_SOC, DEFAULT_BATTERY_MAX_SOC)
            ),
            battery_cost_per_kwh=float(
                settings.get(CONF_BATTERY_COST_PER_KWH, DEFAULT_BATTERY_COST_PER_KWH)
            ),
            battery_lifetime_years=float(
                settings.get(CONF_BATTERY_LIFETIME_YEARS, DEFAULT_BATTERY_LIFETIME_YEARS)
            ),
            period_fraction=period_fraction,
        )

        return {
            "result": result,
            "analysis_year": int(settings.get(CONF_ANALYSIS_YEAR, DEFAULT_ANALYSIS_YEAR)),
            "period_start": start.isoformat(),
            "period_end": end.isoformat(),
            "period_fraction": period_fraction,
            "complete_year": complete,
            "hours": len(samples),
            "updated_at": dt_util.utcnow().isoformat(),
        }

    def _load_statistics(
        self,
        start: datetime,
        end: datetime,
        entity_ids: set[str],
    ) -> dict[str, list[dict[str, Any]]]:
        """Read hourly recorder long-term statistics in an executor thread."""
        from homeassistant.components.recorder.statistics import statistics_during_period

        return statistics_during_period(
            self.hass,
            start,
            end,
            entity_ids,
            "hour",
            None,
            {"change"},
        )

    @staticmethod
    def _merge_hourly_samples(
        stats: dict[str, list[dict[str, Any]]],
        import_entity: str,
        export_entity: str,
        solar_entity: str | None,
    ) -> list[HourSample]:
        """Align hourly changes by statistics bucket start timestamp."""

        def by_start(entity_id: str | None) -> dict[float, float]:
            if not entity_id:
                return {}
            result: dict[float, float] = {}
            for row in stats.get(entity_id, []):
                start = row.get("start")
                change = row.get("change")
                if start is None or change is None:
                    continue
                try:
                    result[float(start)] = max(0.0, float(change))
                except (TypeError, ValueError):
                    continue
            return result

        imports = by_start(import_entity)
        exports = by_start(export_entity)
        solar = by_start(solar_entity)

        timestamps = sorted(set(imports) & set(exports))
        samples: list[HourSample] = []
        for stamp in timestamps:
            samples.append(
                HourSample(
                    grid_import=imports.get(stamp, 0.0),
                    grid_export=exports.get(stamp, 0.0),
                    solar_production=(solar.get(stamp) if solar_entity else None),
                )
            )
        return samples

    @property
    def result(self) -> ScenarioResult | None:
        data = self.data or {}
        result = data.get("result")
        return result if isinstance(result, ScenarioResult) else None
