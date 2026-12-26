"""Scene picker."""

from __future__ import annotations

from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import SCENE_OFF
from .controller import SceneController
from .entity import SeasonalScenesEntity
from .scenes import SCENES


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[SceneController],
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the scene picker."""
    async_add_entities([SceneSelect(entry, "scene")])


class SceneSelect(SeasonalScenesEntity, SelectEntity):
    """Shows the current scene. Picking one turns automatic mode off."""

    _attr_options = [*SCENES, SCENE_OFF]

    @property
    def current_option(self) -> str:
        """Return the scene on screen."""
        return self.controller.scene

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return what automatic mode would do."""
        return {
            "automatic": self.controller.automatic,
            "automatic_scene": self.controller.automatic_scene,
            "next_change": self.controller.next_change,
        }

    async def async_select_option(self, option: str) -> None:
        """Show the picked scene."""
        await self.controller.async_pick(option)
