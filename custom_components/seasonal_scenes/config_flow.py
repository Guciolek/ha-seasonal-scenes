"""Setup and options, all in the user interface."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigEntryState,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TimeSelector,
)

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
    DONATE_LINKS,
    EASTER_ORTHODOX,
    EASTER_WESTERN,
    SCENE_OFF,
    STYLE_DARK,
    STYLE_DEVICE,
    STYLE_LIGHT,
    TIMING_FIXED,
    TIMING_SUN,
)
from .scenes import DEFAULT_TIMES, HOLIDAYS, PERIODS, SCENES, SEASONS

CONF_AUTOMATIC = "automatic"
CONF_SCENE = "scene"


def _choice(
    key: str,
    options: tuple[str, ...],
    *,
    multiple: bool = False,
    dropdown: bool = False,
) -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=list(options),
            multiple=multiple,
            translation_key=key,
            mode=SelectSelectorMode.DROPDOWN if dropdown else SelectSelectorMode.LIST,
        )
    )


def _days(low: int, high: int) -> vol.All:
    return vol.All(
        NumberSelector(
            NumberSelectorConfig(
                min=low, max=high, step=1, mode=NumberSelectorMode.SLIDER
            )
        ),
        vol.Coerce(int),
    )


_WHAT = {
    vol.Required(CONF_SEASONS, default=list(SEASONS)): _choice(
        CONF_SEASONS, SEASONS, multiple=True
    ),
    vol.Optional(CONF_HOLIDAYS, default=list(HOLIDAYS)): _choice(
        CONF_HOLIDAYS, HOLIDAYS, multiple=True
    ),
}
_TIMING = {
    vol.Required(CONF_TIMING, default=TIMING_SUN): _choice(
        CONF_TIMING, (TIMING_SUN, TIMING_FIXED)
    )
}
_STYLE = {
    vol.Required(CONF_STYLE, default=STYLE_DARK): _choice(
        CONF_STYLE, (STYLE_DARK, STYLE_LIGHT, STYLE_DEVICE)
    )
}
USER_SCHEMA = vol.Schema({**_WHAT, **_TIMING, **_STYLE})
TIMING_SCHEMA = vol.Schema(_TIMING)
STYLE_SCHEMA = vol.Schema(_STYLE)
CALENDAR_SCHEMA = vol.Schema(
    {
        **_WHAT,
        vol.Required(CONF_CHRISTMAS_START, default=1): _days(1, 25),
        vol.Required(CONF_CHRISTMAS_END, default=6): _days(1, 31),
        vol.Required(CONF_EASTER_BEFORE, default=7): _days(0, 21),
        vol.Required(CONF_EASTER_CALENDAR, default=EASTER_WESTERN): _choice(
            CONF_EASTER_CALENDAR, (EASTER_WESTERN, EASTER_ORTHODOX)
        ),
    }
)
TIMES_SCHEMA = vol.Schema(
    {vol.Required(p, default=DEFAULT_TIMES[p]): TimeSelector() for p in PERIODS}
)


def _check_seasons(user_input: dict[str, Any]) -> dict[str, str]:
    return {} if user_input[CONF_SEASONS] else {CONF_SEASONS: "no_season"}


def _check_times(user_input: dict[str, Any]) -> dict[str, str]:
    different = len(set(user_input.values())) == len(PERIODS)
    return {} if different else {"base": "same_times"}


class SeasonalScenesConfigFlow(ConfigFlow, domain=DOMAIN):
    """One short form, everything has a sensible default."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._options: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return SeasonalScenesOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask what to show and when."""
        errors: dict[str, str] = {}
        if user_input is not None and not (errors := _check_seasons(user_input)):
            self._options = user_input
            if user_input[CONF_TIMING] == TIMING_FIXED:
                return await self.async_step_times()
            return self._create()
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_times(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for fixed times."""
        errors: dict[str, str] = {}
        if user_input is not None and not (errors := _check_times(user_input)):
            self._options |= user_input
            return self._create()
        return self.async_show_form(
            step_id="times",
            data_schema=self.add_suggested_values_to_schema(TIMES_SCHEMA, user_input),
            errors=errors,
        )

    @callback
    def _create(self) -> ConfigFlowResult:
        return self.async_create_entry(
            title="Seasonal Scenes", data={}, options=self._options
        )


class SeasonalScenesOptionsFlow(OptionsFlow):
    """Menu with small forms."""

    def __init__(self) -> None:
        """Initialize the flow."""
        self._changes: dict[str, Any] = {}
        self._shown = SCENE_OFF

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the menu."""
        return self.async_show_menu(
            step_id="init",
            menu_options=["scene", "calendar", "timing", "look"],
            description_placeholders={"links": DONATE_LINKS},
        )

    async def async_step_scene(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Automatic mode or one scene picked by hand."""
        if self.config_entry.state is not ConfigEntryState.LOADED:
            return self.async_abort(reason="not_loaded")
        controller = self.config_entry.runtime_data
        if user_input is not None:
            # picking another scene wins over a switch that was left on
            if user_input[CONF_AUTOMATIC] and user_input[CONF_SCENE] == self._shown:
                await controller.async_set_automatic(True)
            else:
                await controller.async_pick(user_input[CONF_SCENE])
            return self._save({})
        self._shown = controller.scene
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_AUTOMATIC, default=controller.automatic
                ): BooleanSelector(),
                vol.Required(CONF_SCENE, default=self._shown): _choice(
                    CONF_SCENE, (*SCENES, SCENE_OFF), dropdown=True
                ),
            }
        )
        return self.async_show_form(step_id="scene", data_schema=schema)

    async def async_step_calendar(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Seasons and holidays."""
        errors: dict[str, str] = {}
        if user_input is not None and not (errors := _check_seasons(user_input)):
            return self._save(user_input)
        return self._form("calendar", CALENDAR_SCHEMA, user_input, errors)

    async def async_step_timing(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Sun or fixed times."""
        if user_input is None:
            return self._form("timing", TIMING_SCHEMA)
        self._changes = user_input
        if user_input[CONF_TIMING] == TIMING_FIXED:
            return await self.async_step_times()
        return self._save({})

    async def async_step_times(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Fixed times."""
        errors: dict[str, str] = {}
        if user_input is not None and not (errors := _check_times(user_input)):
            return self._save(user_input)
        return self._form("times", TIMES_SCHEMA, user_input, errors)

    async def async_step_look(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Dark or light."""
        if user_input is not None:
            return self._save(user_input)
        return self._form("look", STYLE_SCHEMA)

    @callback
    def _form(
        self,
        step_id: str,
        schema: vol.Schema,
        user_input: dict[str, Any] | None = None,
        errors: dict[str, str] | None = None,
    ) -> ConfigFlowResult:
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(
                schema, user_input or self.config_entry.options
            ),
            errors=errors,
        )

    @callback
    def _save(self, user_input: dict[str, Any]) -> ConfigFlowResult:
        return self.async_create_entry(
            data={**self.config_entry.options, **self._changes, **user_input}
        )
