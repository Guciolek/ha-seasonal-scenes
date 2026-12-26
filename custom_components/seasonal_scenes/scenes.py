"""Which scene belongs to which moment. Pure logic, no Home Assistant imports."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, tzinfo

SEASONS = ("winter", "spring", "summer", "autumn")
HOLIDAYS = ("christmas", "easter")
PERIODS = ("dawn", "morning", "day", "evening", "night")
SCENES = tuple(f"{s}_{p}" for s in (*SEASONS, *HOLIDAYS) for p in PERIODS)

DEFAULT_TIMES = {
    "dawn": "06:00:00",
    "morning": "07:30:00",
    "day": "10:00:00",
    "evening": "18:00:00",
    "night": "21:00:00",
}

type SunTimes = Callable[[date], tuple[datetime, datetime] | None]


@dataclass(frozen=True)
class Rules:
    """User settings that decide the scene."""

    seasons: tuple[str, ...] = SEASONS
    holidays: tuple[str, ...] = HOLIDAYS
    christmas_start: int = 1  # day of December
    christmas_end: int = 6  # day of January
    easter_before: int = 7  # days before Easter Sunday
    orthodox: bool = False
    southern: bool = False
    fixed_times: bool = False
    times: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_TIMES))


def western_easter(year: int) -> date:
    """Easter Sunday in the Gregorian calendar."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 19 * m) // 433
    month = (h + m - 7 * n + 90) // 25
    return date(year, month, (h + m - 7 * n + 33 * month + 19) % 32)


def orthodox_easter(year: int) -> date:
    """Orthodox Easter Sunday as a Gregorian date (valid 1900-2099)."""
    d = (19 * (year % 19) + 15) % 30
    e = (2 * (year % 4) + 4 * (year % 7) - d + 34) % 7
    month, day = divmod(d + e + 114, 31)
    return date(year, month, day + 1) + timedelta(days=13)


def season_for(day: date, rules: Rules) -> str:
    """Return the season or holiday shown on a given day."""
    if "christmas" in rules.holidays and (
        (day.month == 12 and day.day >= rules.christmas_start)
        or (day.month == 1 and day.day <= rules.christmas_end)
    ):
        return "christmas"
    if "easter" in rules.holidays:
        sunday = (orthodox_easter if rules.orthodox else western_easter)(day.year)
        if -rules.easter_before <= (day - sunday).days <= 1:
            return "easter"
    index = day.month % 12 // 3 + (2 if rules.southern else 0)
    # a season that is switched off is replaced by the previous one
    for back in range(4):
        if (season := SEASONS[(index - back) % 4]) in rules.seasons:
            return season
    return SEASONS[index % 4]


def _day_starts(
    day: date, rules: Rules, tz: tzinfo, sun: SunTimes
) -> list[tuple[datetime, str]]:
    """Return when each period starts on a given day."""
    if not rules.fixed_times and (times := sun(day)):
        rise, sunset = times
        length = sunset - rise
        return [
            (rise - timedelta(minutes=40), "dawn"),
            (rise + timedelta(minutes=20), "morning"),
            (rise + length * 0.3, "day"),
            (sunset - max(timedelta(minutes=45), length * 0.1), "evening"),
            (sunset + timedelta(minutes=45), "night"),
        ]
    # fixed times, also used on polar days and nights without a sunrise
    clock = rules.times if rules.fixed_times else DEFAULT_TIMES
    return [
        (datetime.combine(day, time.fromisoformat(clock[p]), tz), p) for p in PERIODS
    ]


def current_scene(
    now: datetime, rules: Rules, tz: tzinfo, sun: SunTimes
) -> tuple[str, datetime]:
    """Return the scene for this moment and the time of the next change."""
    today = now.astimezone(tz).date()
    starts = sorted(
        (
            start
            for offset in range(-1, 3)
            for start in _day_starts(today + timedelta(days=offset), rules, tz, sun)
        ),
        key=lambda item: item[0].timestamp(),
    )
    midnights = [
        datetime.combine(today + timedelta(days=offset), time(), tz)
        for offset in (1, 2)
    ]

    def scene_at(moment: datetime) -> str:
        period = [p for start, p in starts if start.timestamp() <= moment.timestamp()][
            -1
        ]
        return f"{season_for(moment.astimezone(tz).date(), rules)}_{period}"

    scene = scene_at(now)
    changes = sorted(
        (
            moment
            for moment in (*(start for start, _ in starts), *midnights)
            if moment.timestamp() > now.timestamp()
        ),
        key=lambda moment: moment.timestamp(),
    )
    for moment in changes:
        if scene_at(moment) != scene:
            return scene, moment
    return scene, midnights[0]
