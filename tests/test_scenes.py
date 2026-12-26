"""Rules: seasons, holidays and times of day."""

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.seasonal_scenes.scenes import (
    Rules,
    current_scene,
    orthodox_easter,
    season_for,
    western_easter,
)

BERLIN = ZoneInfo("Europe/Berlin")


def sun(day):
    """Sunrise 08:00, sunset 16:00 UTC."""
    start = datetime(day.year, day.month, day.day, tzinfo=UTC)
    return start + timedelta(hours=8), start + timedelta(hours=16)


@pytest.mark.parametrize(
    ("year", "western", "orthodox"),
    [
        (2024, date(2024, 3, 31), date(2024, 5, 5)),
        (2025, date(2025, 4, 20), date(2025, 4, 20)),
        (2026, date(2026, 4, 5), date(2026, 4, 12)),
        (2027, date(2027, 3, 28), date(2027, 5, 2)),
    ],
)
def test_easter(year, western, orthodox):
    assert western_easter(year) == western
    assert orthodox_easter(year) == orthodox


@pytest.mark.parametrize(
    ("day", "rules", "expected"),
    [
        (date(2026, 12, 1), Rules(), "christmas"),
        (date(2027, 1, 6), Rules(), "christmas"),
        (date(2027, 1, 7), Rules(), "winter"),
        (date(2026, 12, 24), Rules(holidays=()), "winter"),
        (date(2026, 12, 5), Rules(christmas_start=6), "winter"),
        (date(2026, 3, 28), Rules(), "spring"),
        (date(2026, 3, 29), Rules(), "easter"),
        (date(2026, 4, 6), Rules(), "easter"),
        (date(2026, 4, 7), Rules(), "spring"),
        (date(2026, 4, 12), Rules(orthodox=True), "easter"),
        (date(2026, 7, 1), Rules(), "summer"),
        (date(2026, 7, 1), Rules(southern=True), "winter"),
        (date(2026, 7, 1), Rules(seasons=("winter", "autumn")), "winter"),
        (date(2026, 10, 1), Rules(), "autumn"),
    ],
)
def test_season(day, rules, expected):
    assert season_for(day, rules) == expected


@pytest.mark.parametrize(
    ("hour", "minute", "period", "next_hour", "next_minute"),
    [
        (7, 19, "night", 7, 20),
        (7, 20, "dawn", 8, 20),
        (8, 20, "morning", 10, 24),
        (10, 24, "day", 15, 12),
        (15, 12, "evening", 16, 45),
    ],
)
def test_sun_periods(hour, minute, period, next_hour, next_minute):
    now = datetime(2026, 7, 1, hour, minute, tzinfo=UTC)
    scene, change = current_scene(now, Rules(), UTC, sun)
    assert scene == f"summer_{period}"
    assert change == now.replace(hour=next_hour, minute=next_minute)


def test_holiday_starts_at_local_midnight():
    now = datetime(2026, 11, 30, 22, 0, tzinfo=UTC)
    scene, change = current_scene(now, Rules(), BERLIN, sun)
    assert scene == "autumn_night"
    assert change == datetime(2026, 12, 1, tzinfo=BERLIN)
    assert current_scene(change, Rules(), BERLIN, sun)[0] == "christmas_night"


def test_polar_day_uses_default_times():
    now = datetime(2026, 7, 1, 12, 0, tzinfo=UTC)
    scene, change = current_scene(now, Rules(), UTC, lambda _: None)
    assert (scene, change.hour) == ("summer_day", 18)


def test_fixed_times_after_midnight():
    times = {
        "dawn": "05:00:00",
        "morning": "07:00:00",
        "day": "10:00:00",
        "evening": "18:00:00",
        "night": "00:30:00",
    }
    rules = Rules(fixed_times=True, times=times)
    assert (
        current_scene(datetime(2026, 7, 1, 0, 10, tzinfo=UTC), rules, UTC, sun)[0]
        == "summer_evening"
    )
    assert (
        current_scene(datetime(2026, 7, 1, 1, 0, tzinfo=UTC), rules, UTC, sun)[0]
        == "summer_night"
    )


def test_every_moment_of_the_year_has_a_scene():
    now = datetime(2027, 1, 1, tzinfo=UTC)
    seen = set()
    while now.year == 2027:
        scene, change = current_scene(now, Rules(), BERLIN, sun)
        assert change > now
        seen.add(scene)
        now = change
    assert len(seen) == 30
