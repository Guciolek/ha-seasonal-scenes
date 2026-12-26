"""Serves the scene pictures and the dashboard card."""

from __future__ import annotations

import base64
from http import HTTPStatus
from pathlib import Path

from aiohttp import web

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import HomeAssistantView, StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import DOMAIN, URL_BASE
from .scenes import SCENES

_ROOT = Path(__file__).parent
_CACHE = {"Cache-Control": "public, max-age=31536000, immutable"}

# One picture for wide screens and one composed for upright phones. The browser
# picks the right one by itself, also when the phone is turned.
_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="100%"><style>'
    ".p{{display:none}}@media (max-aspect-ratio:3/4){{.l{{display:none}}"
    ".p{{display:inline}}}}</style>"
    '<image class="l" width="100%" height="100%" preserveAspectRatio="xMaxYMid slice"'
    ' href="data:image/webp;base64,{landscape}"/>'
    '<image class="p" width="100%" height="100%" preserveAspectRatio="xMidYMid slice"'
    ' href="data:image/webp;base64,{portrait}"/></svg>'
)


def _build_svg(scene: str) -> str:
    folder = _ROOT / "scenes" / scene
    return _SVG.format(
        **{
            name: base64.b64encode((folder / f"{name}.webp").read_bytes()).decode()
            for name in ("landscape", "portrait")
        }
    )


class BackgroundView(HomeAssistantView):
    """Background of a scene. Pictures only, so no login is needed."""

    url = URL_BASE + "/background/{scene}.svg"
    name = "seasonal_scenes:background"
    requires_auth = False

    def __init__(self, hass: HomeAssistant) -> None:
        """Store the Home Assistant instance."""
        self._hass = hass

    async def get(self, request: web.Request, scene: str) -> web.Response:
        """Return the background as SVG."""
        if scene not in SCENES:
            return web.Response(status=HTTPStatus.NOT_FOUND)
        svg = await self._hass.async_add_executor_job(_build_svg, scene)
        return web.Response(text=svg, content_type="image/svg+xml", headers=_CACHE)


async def async_register_frontend(hass: HomeAssistant, version: str) -> None:
    """Register the pictures and the card once per Home Assistant start."""
    if hass.data.get(DOMAIN):
        return
    hass.data[DOMAIN] = True
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(f"{URL_BASE}/scenes", str(_ROOT / "scenes"), True),
            StaticPathConfig(f"{URL_BASE}/frontend", str(_ROOT / "frontend"), True),
        ]
    )
    hass.http.register_view(BackgroundView(hass))
    add_extra_js_url(hass, f"{URL_BASE}/frontend/seasonal-scenes-card.js?v={version}")
