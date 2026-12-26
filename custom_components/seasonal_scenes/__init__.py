"""Seasonal Scenes: backgrounds that follow the time of day, seasons and holidays."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import DOMAIN
from .controller import SceneController, async_forget
from .http import async_register_frontend

PLATFORMS = [Platform.SELECT, Platform.SWITCH]

type SeasonalScenesConfigEntry = ConfigEntry[SceneController]


async def async_setup_entry(
    hass: HomeAssistant, entry: SeasonalScenesConfigEntry
) -> bool:
    """Set up Seasonal Scenes."""
    version = str((await async_get_integration(hass, DOMAIN)).version)
    await async_register_frontend(hass, version)
    controller = entry.runtime_data = SceneController(hass, entry, version)
    await controller.async_start()
    entry.async_on_unload(controller.stop)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_options_updated(
    hass: HomeAssistant, entry: SeasonalScenesConfigEntry
) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(
    hass: HomeAssistant, entry: SeasonalScenesConfigEntry
) -> bool:
    """Unload the entry."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    if entry.disabled_by:
        entry.runtime_data.stop()
        await entry.runtime_data.async_disable()
    return True


async def async_remove_entry(
    hass: HomeAssistant, entry: SeasonalScenesConfigEntry
) -> None:
    """Give back the previous default theme."""
    await async_forget(hass, entry)
