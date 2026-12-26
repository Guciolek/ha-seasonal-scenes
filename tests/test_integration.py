"""The integration inside Home Assistant."""

from datetime import UTC, datetime

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from homeassistant.components.frontend import (
    DATA_DEFAULT_DARK_THEME,
    DATA_DEFAULT_THEME,
    DATA_THEMES,
)
from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

from custom_components.seasonal_scenes.const import DOMAIN, THEME_NAME

FIXED = {"timing": "fixed"}


@pytest.fixture
async def frontend(hass, freezer):
    """Frontend with one theme of the user."""
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to(datetime(2026, 7, 1, 12, 0, tzinfo=UTC))
    assert await async_setup_component(
        hass, "frontend", {"frontend": {"themes": {"Mine": {"primary-color": "red"}}}}
    )
    await hass.services.async_call(
        "frontend", "set_theme", {"name": "Mine"}, blocking=True
    )


async def add(hass, options=None):
    entry = MockConfigEntry(domain=DOMAIN, options=options or FIXED)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def entity(hass, domain):
    return next(
        e.entity_id
        for e in er.async_get(hass).entities.values()
        if e.platform == DOMAIN and e.domain == domain
    )


def background(hass, mode="dark"):
    return hass.data[DATA_THEMES][THEME_NAME]["modes"][mode]["lovelace-background"]


async def pick(hass, option):
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": entity(hass, "select"), "option": option},
        blocking=True,
    )


async def test_changes_with_time(hass, frontend, freezer):
    await add(hass)
    select = entity(hass, "select")
    assert hass.states.get(select).state == "summer_day"
    assert hass.data[DATA_DEFAULT_THEME] == THEME_NAME
    assert hass.data[DATA_DEFAULT_DARK_THEME] == THEME_NAME
    assert "summer_day.svg" in background(hass)

    events = []
    hass.bus.async_listen("themes_updated", events.append)
    evening = datetime(2026, 7, 1, 18, 0, 1, tzinfo=UTC)
    freezer.move_to(evening)
    async_fire_time_changed(hass, evening)
    await hass.async_block_till_done()
    assert hass.states.get(select).state == "summer_evening"
    assert "summer_evening.svg" in background(hass)
    assert events


async def test_manual_pick_stays_until_automatic(hass, frontend, freezer):
    entry = await add(hass)
    switch = entity(hass, "switch")
    await pick(hass, "christmas_night")
    assert hass.states.get(switch).state == "off"

    night = datetime(2026, 7, 1, 23, 0, tzinfo=UTC)
    freezer.move_to(night)
    async_fire_time_changed(hass, night)
    await hass.async_block_till_done()
    assert "christmas_night.svg" in background(hass)

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(entity(hass, "select")).state == "christmas_night"

    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": switch}, blocking=True
    )
    assert hass.states.get(entity(hass, "select")).state == "summer_night"


async def test_off_gives_back_previous_theme(hass, frontend):
    await add(hass)
    await pick(hass, "off")
    assert hass.data[DATA_DEFAULT_THEME] == "Mine"
    assert hass.data[DATA_DEFAULT_DARK_THEME] is None
    await pick(hass, "winter_day")
    assert hass.data[DATA_DEFAULT_THEME] == THEME_NAME


async def test_survives_reload_of_themes(hass, frontend, monkeypatch):
    await add(hass)

    async def config(_):
        return {"frontend": {"themes": {"Mine": {"primary-color": "blue"}}}}

    monkeypatch.setattr(
        "homeassistant.components.frontend.async_hass_config_yaml", config
    )
    await hass.services.async_call("frontend", "reload_themes", blocking=True)
    await hass.async_block_till_done()
    assert hass.data[DATA_DEFAULT_THEME] == THEME_NAME
    assert "summer_day.svg" in background(hass)
    await pick(hass, "off")
    assert hass.data[DATA_DEFAULT_THEME] == "Mine"


async def test_disable_and_remove(hass, frontend):
    entry = await add(hass)
    await hass.config_entries.async_set_disabled_by(
        entry.entry_id, ConfigEntryDisabler.USER
    )
    await hass.async_block_till_done()
    assert hass.data[DATA_DEFAULT_THEME] == "Mine"
    assert THEME_NAME not in hass.data[DATA_THEMES]

    await hass.config_entries.async_set_disabled_by(entry.entry_id, None)
    await hass.async_block_till_done()
    assert hass.data[DATA_DEFAULT_THEME] == THEME_NAME

    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.data[DATA_DEFAULT_THEME] == "Mine"
    assert THEME_NAME not in hass.data[DATA_THEMES]


async def test_pictures_and_card(hass, frontend, hass_client_no_auth):
    await add(hass)
    client = await hass_client_no_auth()
    response = await client.get("/seasonal_scenes/background/easter_day.svg")
    assert response.status == 200
    assert response.content_type == "image/svg+xml"
    assert (await response.text()).count("data:image/webp;base64,") == 2
    response = await client.get("/seasonal_scenes/background/nope.svg")
    assert response.status == 404
    for path in ("scenes/easter_day/thumb.webp", "frontend/seasonal-scenes-card.js"):
        assert (await client.get(f"/seasonal_scenes/{path}")).status == 200


async def test_setup_flow(hass, frontend):
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert flow["type"] is FlowResultType.FORM
    form = {"seasons": [], "holidays": [], "timing": "fixed", "style": "device"}
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], form)
    assert flow["errors"] == {"seasons": "no_season"}
    flow = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {**form, "seasons": ["autumn"]}
    )
    assert flow["step_id"] == "times"
    flow = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"dawn": "07:30:00"}
    )
    assert flow["errors"] == {"base": "same_times"}
    flow = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"dawn": "05:00:00"}
    )
    assert flow["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert flow["result"].state is ConfigEntryState.LOADED
    assert "autumn_day.svg" in background(hass)
    assert "autumn_day.svg" in background(hass, "light")


async def options(hass, entry, step, data):
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert flow["type"] is FlowResultType.MENU
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"next_step_id": step}
    )
    assert flow["type"] is FlowResultType.FORM
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], data)
    await hass.async_block_till_done()
    return flow


async def test_options(hass, frontend):
    entry = await add(hass)
    await options(hass, entry, "look", {"style": "light"})
    assert list(hass.data[DATA_THEMES][THEME_NAME]["modes"]) == ["light"]

    await options(hass, entry, "calendar", {"seasons": ["spring"], "holidays": []})
    assert hass.states.get(entity(hass, "select")).state == "spring_day"
    assert entry.options["style"] == "light"

    flow = await options(hass, entry, "timing", {"timing": "sun"})
    assert flow["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["timing"] == "sun"

    # a picked scene wins over the switch that was left on
    await options(hass, entry, "scene", {"automatic": True, "scene": "easter_dawn"})
    assert hass.states.get(entity(hass, "switch")).state == "off"
    assert hass.states.get(entity(hass, "select")).state == "easter_dawn"
    await options(hass, entry, "scene", {"automatic": True, "scene": "easter_dawn"})
    assert hass.states.get(entity(hass, "switch")).state == "on"
