"""Keeps the theme in step with the time of day, the season and the user."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.components.frontend import (
    DATA_DEFAULT_DARK_THEME,
    DATA_DEFAULT_THEME,
    DATA_THEMES,
    DEFAULT_THEME,
    VALUE_NO_THEME,
)
from homeassistant.components.frontend import DOMAIN as FRONTEND_DOMAIN
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    EVENT_CORE_CONFIG_UPDATE,
    EVENT_THEMES_UPDATED,
    SUN_EVENT_SUNRISE,
    SUN_EVENT_SUNSET,
)
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.event import (
    async_track_point_in_time,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.helpers.sun import get_astral_event_date
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CHRISTMAS_END,
    CONF_CHRISTMAS_START,
    CONF_EASTER_BEFORE,
    CONF_EASTER_CALENDAR,
    CONF_HOLIDAYS,
    CONF_SEASONS,
    CONF_STYLE,
    CONF_TIMING,
    DOMAIN,
    EASTER_ORTHODOX,
    SCENE_OFF,
    STYLE_DARK,
    THEME_NAME,
    TIMING_FIXED,
)
from .scenes import DEFAULT_TIMES, SCENES, Rules, current_scene
from .themes import build_theme, load_base


def _store(hass: HomeAssistant) -> Store[dict[str, Any]]:
    return Store(hass, 1, DOMAIN)


def rules_from_options(options: dict[str, Any], latitude: float) -> Rules:
    """Translate the options of the config entry."""
    default = Rules()
    return Rules(
        seasons=tuple(options.get(CONF_SEASONS, default.seasons)),
        holidays=tuple(options.get(CONF_HOLIDAYS, default.holidays)),
        christmas_start=int(options.get(CONF_CHRISTMAS_START, default.christmas_start)),
        christmas_end=int(options.get(CONF_CHRISTMAS_END, default.christmas_end)),
        easter_before=int(options.get(CONF_EASTER_BEFORE, default.easter_before)),
        orthodox=options.get(CONF_EASTER_CALENDAR) == EASTER_ORTHODOX,
        southern=latitude < 0,
        fixed_times=options.get(CONF_TIMING) == TIMING_FIXED,
        times={p: options.get(p, t) for p, t in DEFAULT_TIMES.items()},
    )


class SceneController:
    """Decides the scene and hands the theme to the frontend."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, version: str) -> None:
        """Initialize the controller."""
        self.hass = hass
        self.version = version
        self.automatic = True
        self.scene = SCENE_OFF
        self.automatic_scene = SCENES[0]
        self.next_change: datetime | None = None
        self._style = entry.options.get(CONF_STYLE, STYLE_DARK)
        self._options = dict(entry.options)
        self._base: dict[str, str] = {}
        self._previous: dict[str, str | None] | None = None
        self._theme: dict[str, Any] | None = None
        self._store = _store(hass)
        self._listeners: set[CALLBACK_TYPE] = set()
        self._unsubscribe: list[CALLBACK_TYPE] = []
        self._cancel_timer: CALLBACK_TYPE | None = None

    async def async_start(self) -> None:
        """Restore the last choice and show the right scene."""
        self._base = await self.hass.async_add_executor_job(load_base)
        if data := await self._store.async_load():
            self.automatic = data["automatic"]
            self.scene = data["scene"]
            self._previous = data["previous"]
        self._calculate()
        await self._async_show()
        self._unsubscribe = [
            self.hass.bus.async_listen(EVENT_THEMES_UPDATED, self._themes_updated),
            self.hass.bus.async_listen(EVENT_CORE_CONFIG_UPDATE, self._async_tick),
            # Safety net for a clock that is corrected after start (no battery clock)
            async_track_time_interval(
                self.hass, self._async_tick, timedelta(minutes=10)
            ),
        ]

    @callback
    def stop(self) -> None:
        """Stop all timers. The current theme stays."""
        for unsubscribe in self._unsubscribe:
            unsubscribe()
        self._unsubscribe = []
        if self._cancel_timer:
            self._cancel_timer()
            self._cancel_timer = None

    @callback
    def async_add_listener(self, listener: CALLBACK_TYPE) -> Callable[[], None]:
        """Call the listener after every change."""
        self._listeners.add(listener)
        return lambda: self._listeners.discard(listener)

    async def async_set_automatic(self, automatic: bool) -> None:
        """Turn automatic switching on, or freeze the current scene."""
        self.automatic = automatic
        self._calculate()
        await self._async_show()

    async def async_pick(self, scene: str) -> None:
        """Show one scene (or none) until automatic mode is turned on again."""
        self.automatic = False
        self.scene = scene
        await self._async_show()

    def _sun_times(self, day: date) -> tuple[datetime, datetime] | None:
        rise = get_astral_event_date(self.hass, SUN_EVENT_SUNRISE, day)
        sunset = get_astral_event_date(self.hass, SUN_EVENT_SUNSET, day)
        if rise is None or sunset is None:
            return None
        if sunset < rise:  # far from the time zone's meridian the UTC dates differ
            sunset += timedelta(days=1)
        return rise, sunset

    @callback
    def _calculate(self) -> None:
        now = dt_util.utcnow()
        self.automatic_scene, self.next_change = current_scene(
            now,
            rules_from_options(self._options, self.hass.config.latitude),
            dt_util.get_default_time_zone(),
            self._sun_times,
        )
        if self.automatic:
            self.scene = self.automatic_scene
        if self._cancel_timer:
            self._cancel_timer()
        self._cancel_timer = async_track_point_in_time(
            self.hass, self._async_tick, self.next_change
        )

    async def _async_tick(self, _: datetime | Event) -> None:
        before = (self.scene, self.automatic_scene, self.next_change)
        self._calculate()
        if before[0] != self.scene:
            self._publish_theme()
            self.hass.bus.async_fire(EVENT_THEMES_UPDATED)
            await self._async_save()
        if before != (self.scene, self.automatic_scene, self.next_change):
            self._notify()

    @callback
    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()

    @callback
    def _publish_theme(self) -> None:
        """Put the current look into the list of themes under one fixed name."""
        scene = self.automatic_scene if self.scene == SCENE_OFF else self.scene
        self._theme = build_theme(scene, self._style, self._base, self.version)
        self.hass.data[DATA_THEMES][THEME_NAME] = self._theme

    async def _async_show(self) -> None:
        self._publish_theme()
        if self.scene == SCENE_OFF:
            await self._async_restore_default()
        else:
            if self._previous is None:
                self._previous = {
                    "light": self.hass.data.get(DATA_DEFAULT_THEME),
                    "dark": self.hass.data.get(DATA_DEFAULT_DARK_THEME),
                }
            await self._async_set_default(THEME_NAME, THEME_NAME)
        await self._async_save()
        self._notify()

    async def _async_set_default(self, light: str, dark: str) -> None:
        for mode, name in (("light", light), ("dark", dark)):
            await self.hass.services.async_call(
                FRONTEND_DOMAIN,
                "set_theme",
                {"name": name, "mode": mode},
                blocking=True,
            )

    async def _async_restore_default(self) -> None:
        """Give back the default theme from before the scenes."""
        previous = self._previous
        self._previous = None
        if previous is None:
            self.hass.bus.async_fire(EVENT_THEMES_UPDATED)
            return
        themes = self.hass.data[DATA_THEMES]
        light, dark = previous["light"], previous["dark"]
        await self._async_set_default(
            light if light in themes else DEFAULT_THEME,
            dark if dark in themes or dark == DEFAULT_THEME else VALUE_NO_THEME,
        )

    async def _themes_updated(self, _: Event) -> None:
        """Come back after "reload themes", which only knows themes from YAML."""
        if self._theme is not None and THEME_NAME not in self.hass.data[DATA_THEMES]:
            await self._async_show()

    async def _async_save(self) -> None:
        await self._store.async_save(
            {
                "automatic": self.automatic,
                "scene": self.scene,
                "previous": self._previous,
            }
        )

    async def async_disable(self) -> None:
        """Entry disabled: give back the old theme but remember the choice."""
        await self._async_restore_default()
        await self._async_save()
        self._remove_theme()

    @callback
    def _remove_theme(self) -> None:
        self._theme = None
        self.hass.data[DATA_THEMES].pop(THEME_NAME, None)
        self.hass.bus.async_fire(EVENT_THEMES_UPDATED)


async def async_forget(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Entry removed: give back the old theme and delete the saved state."""
    controller = SceneController(hass, entry, "")
    store = _store(hass)
    if data := await store.async_load():
        controller._previous = data["previous"]  # noqa: SLF001
        await controller.async_disable()
    await store.async_remove()
