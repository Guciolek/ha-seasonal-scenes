"""Switch for automatic mode."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .controller import SceneController
from .entity import SeasonalScenesEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[SceneController],
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the switch."""
    async_add_entities([AutomaticSwitch(entry, "automatic")])


class AutomaticSwitch(SeasonalScenesEntity, SwitchEntity):
    """Automatic change of scenes."""

    @property
    def is_on(self) -> bool:
        """Return whether scenes change by themselves."""
        return self.controller.automatic

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Go back to automatic mode."""
        await self.controller.async_set_automatic(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Keep the current scene."""
        await self.controller.async_set_automatic(False)
