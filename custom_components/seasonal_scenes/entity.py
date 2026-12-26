"""Base entity for Seasonal Scenes."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .controller import SceneController


class SeasonalScenesEntity(Entity):
    """Entity that follows the controller."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry[SceneController], key: str) -> None:
        """Initialize the entity."""
        self.controller = entry.runtime_data
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Seasonal Scenes",
            entry_type=DeviceEntryType.SERVICE,
            sw_version=self.controller.version,
        )

    async def async_added_to_hass(self) -> None:
        """Follow changes."""
        self.async_on_remove(
            self.controller.async_add_listener(self.async_write_ha_state)
        )
