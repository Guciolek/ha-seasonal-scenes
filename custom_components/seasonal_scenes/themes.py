"""Builds the Home Assistant theme for a scene."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .const import STYLE_DARK, STYLE_LIGHT, URL_BASE

type Rgb = tuple[int, int, int]

# Tint of the cards: 60 % time of day, 40 % season
_PERIOD_TINT: dict[str, Rgb] = {
    "dawn": (30, 18, 66),
    "morning": (18, 24, 74),
    "day": (10, 26, 72),
    "evening": (40, 13, 62),
    "night": (17, 16, 56),
}
_SEASON_TINT: dict[str, Rgb] = {
    "winter": (12, 24, 66),
    "spring": (18, 22, 60),
    "summer": (10, 22, 58),
    "autumn": (44, 14, 54),
    "christmas": (36, 12, 58),
    "easter": (36, 20, 72),
}
# Small accents: light one for the dark style, strong one for the light style
_ACCENT = {
    "winter": ("#a8dcff", "#2668b0"),
    "spring": ("#ff9ed2", "#b0367c"),
    "summer": ("#ffd166", "#127a60"),
    "autumn": ("#ffad66", "#ba3e2c"),
    "christmas": ("#ffd36b", "#ba1c34"),
    "easter": ("#ffb8de", "#864ebe"),
}
_SHAPE_KEYS = (
    "primary-font-family",
    "ha-font-family-body",
    "ha-font-family-heading",
    "ha-card-border-radius",
    "ha-card-border-width",
    "ha-card-header-font-size",
    "ha-dialog-border-radius",
    "ha-sections-grid-row-gap",
    "ha-sections-grid-column-gap",
)


def load_base() -> dict[str, str]:
    """Read the variables shared by all dark scenes (blocking)."""
    return json.loads(Path(__file__).with_name("theme_dark.json").read_text("utf-8"))


def _hex(color: list[float]) -> str:
    return "#" + "".join(f"{max(0, min(255, round(c))):02x}" for c in color)


def _rgb(color: str) -> str:
    return ", ".join(str(int(color[i : i + 2], 16)) for i in (1, 3, 5))


def _background(scene: str, tint: str, shade: tuple[float, float], version: str) -> str:
    # "fixed" makes Home Assistant draw the background on its own layer, and the
    # lvh size keeps it still when a phone hides its address bar.
    box = "0 0 / 100vw 100lvh no-repeat fixed"
    return (
        f"linear-gradient(rgba({tint}, {shade[0]}), rgba({tint}, {shade[1]})) {box}, "
        f'url("{URL_BASE}/background/{scene}.svg?v={version}") {box}'
    )


def _dark(
    scene: str, tint: list[float], accent: str, base: dict[str, str], version: str
) -> dict[str, str]:
    rgb = ", ".join(str(round(c)) for c in tint)
    solid = _hex([c * 1.12 + 10 for c in tint])
    deep = _hex([c * 0.8 for c in tint])
    bright = scene.endswith(("_day", "_morning"))
    return {
        **base,
        "lovelace-background": _background(
            scene, rgb, (0.12, 0.18) if bright else (0, 0.06), version
        ),
        "ha-card-background": f"rgba({rgb}, 0.56)",
        "ha-card-backdrop-filter": "none",
        "primary-background-color": deep,
        "clear-background-color": deep,
        "secondary-background-color": solid,
        "card-background-color": solid,
        "rgb-card-background-color": _rgb(solid),
        "app-header-background-color": f"rgba({rgb}, 0.86)",
        "app-header-backdrop-filter": "none",
        "app-header-selection-bar-color": accent,
        "app-header-edit-background-color": _hex([c * 1.3 + 22 for c in tint]),
        "sidebar-background-color": _hex([c * 1.05 + 4 for c in tint]),
        "ha-dialog-surface-background": solid,
        "mdc-theme-surface": solid,
        "popup-background-color": solid,
        "code-editor-background-color": deep,
    }


def _light(
    scene: str, tint: list[float], accent: str, base: dict[str, str], version: str
) -> dict[str, str]:
    pale = [255 - (255 - c) * 0.045 for c in tint]
    paler = [255 - (255 - c) * 0.09 for c in tint]
    rgb = ", ".join(str(round(c)) for c in pale)
    ink = _hex([c * 0.7 for c in tint])
    return {
        **{key: base[key] for key in _SHAPE_KEYS},
        "lovelace-background": _background(scene, "255, 255, 255", (0.04, 0), version),
        "ha-card-background": f"rgba({rgb}, 0.88)",
        "ha-card-border-color": "rgba(255, 255, 255, 0.55)",
        "ha-card-box-shadow": "none",
        "primary-background-color": _hex(paler),
        "clear-background-color": _hex(paler),
        "secondary-background-color": _hex(paler),
        "card-background-color": _hex(pale),
        "rgb-card-background-color": rgb,
        "primary-text-color": ink,
        "secondary-text-color": f"rgba({_rgb(ink)}, 0.78)",
        "primary-color": accent,
        "accent-color": accent,
        "text-primary-color": "#ffffff",
        "state-icon-color": f"rgba({_rgb(ink)}, 0.80)",
        "app-header-background-color": f"rgba({rgb}, 0.94)",
        "app-header-text-color": ink,
        "app-header-selection-bar-color": accent,
        "app-header-edit-background-color": _hex(paler),
        "sidebar-background-color": _hex(pale),
        "sidebar-text-color": ink,
        "sidebar-icon-color": f"rgba({_rgb(ink)}, 0.75)",
        "sidebar-selected-text-color": accent,
        "sidebar-selected-icon-color": accent,
        "ha-switch-checked-background-color": "#23913f",
        "ha-switch-checked-border-color": "#23913f",
        # headings sit directly on the picture, not on a card
        "ha-heading-card-title-color": "#ffffff",
        "ha-heading-card-subtitle-color": "rgba(255, 255, 255, 0.90)",
    }


def build_theme(
    scene: str, style: str, base: dict[str, str], version: str
) -> dict[str, Any]:
    """Return a theme in the format of the frontend integration."""
    season, period = scene.split("_")
    tint = [
        a * 0.6 + b * 0.4
        for a, b in zip(_PERIOD_TINT[period], _SEASON_TINT[season], strict=True)
    ]
    soft, strong = _ACCENT[season]
    modes = {}
    if style != STYLE_LIGHT:
        modes["dark"] = _dark(scene, tint, soft, base, version)
    if style != STYLE_DARK:
        modes["light"] = _light(scene, tint, strong, base, version)
    main = modes.get("dark") or modes["light"]
    return {
        # Home Assistant reads this one outside of modes (browser bar colour)
        "app-header-background-color": main["card-background-color"],
        "modes": modes,
    }
