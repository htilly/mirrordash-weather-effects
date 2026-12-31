"""Weather effects over the whole mirror (put it in the Foreground): a few snowflakes or drops along the sides,
a faint haze for fog, a warm glow for sun, and nothing otherwise. Pure CSS, so no script permission.

The weather comes from a Home Assistant weather entity shared by the Home Assistant module ("Share with other
modules"); while none has been heard, from Open-Meteo for the mirror's place.
"""

import asyncio
import base64
import logging
import random
import time

logger = logging.getLogger("mirrordash.modules.mirrordash_weather_effects")

URL = "https://api.open-meteo.com/v1/forecast"
STALE = 1800  # seconds a Home Assistant answer counts before Open-Meteo is asked instead
TILE = 960  # CSS px: half a portrait 1080p screen; the strip moves one tile and starts over seamlessly
STRIP = 200  # CSS px: how wide each side's strip is

# Home Assistant's conditions -> the effect; anything not here draws nothing
CONDITIONS = {
    "snowy": "snow", "snowy-rainy": "snow",
    "rainy": "rain", "pouring": "rain", "hail": "rain", "lightning-rainy": "rain",
    "fog": "fog", "sunny": "sun",
}


def from_wmo(code: int, is_day: int) -> str:
    """Open-Meteo's weather code -> the effect ("" for none)."""
    if code in (45, 48):
        return "fog"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    if 51 <= code <= 67 or 80 <= code <= 82 or code >= 95:
        return "rain"
    return "sun" if code in (0, 1) and is_day else ""


def tile(effect: str, amount: int, seed: str) -> str:
    """One strip's tile as a CSS url(). Seeded: the same settings draw the same picture, so it isn't redrawn."""
    r = random.Random(seed)
    shapes = []
    for i in range(amount):
        x = r.randint(12, STRIP - 12)
        y = int((i + r.uniform(0.2, 0.8)) * TILE / amount)  # spread out, never over the seam
        if effect == "snow":
            shapes.append(f'<circle cx="{x}" cy="{y}" r="{r.uniform(2.5, 5):.1f}" fill="#fff" fill-opacity="{r.uniform(0.35, 0.65):.2f}"/>')
        else:
            length = r.randint(18, 34)
            y = min(y, TILE - length)
            shapes.append(f'<line x1="{x}" y1="{y}" x2="{x - 3}" y2="{y + length}" stroke="#cfe2ff" stroke-width="1.6" stroke-linecap="round" stroke-opacity="{r.uniform(0.3, 0.55):.2f}"/>')
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{STRIP}" height="{TILE}">{"".join(shapes)}</svg>'
    return f"url(data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()})"


class WeatherEffectsModule:
    def __init__(self, config):
        self.config = config
        self.name = "mirrordash_weather_effects"
        self.interval = 600
        self.changed = asyncio.Event()
        self.heard = None  # (effect, when) from Home Assistant
        where = config.get("globals", {})
        self.place = (where.get("latitude"), where.get("longitude"))
        bus = config.get("event_bus")
        entity = (config.get("weather_entity") or "").strip()
        if bus and entity:
            bus.subscribe(f"mirrordash_homeassistant.{entity}", self.on_weather)

    async def on_weather(self, data) -> None:
        state = data.get("state") if isinstance(data, dict) else None
        if not isinstance(state, str) or state in ("unavailable", "unknown"):
            return
        effect = CONDITIONS.get(state, "")
        changed = self.heard is None or self.heard[0] != effect
        self.heard = (effect, time.monotonic())
        if changed:
            self.changed.set()

    async def current(self) -> str:
        if self.config["effect"] != "auto":
            return "" if self.config["effect"] == "off" else self.config["effect"]
        if self.heard and time.monotonic() - self.heard[1] < STALE:
            return self.heard[0]
        lat, lon = self.place
        if lat in (None, "") or lon in (None, ""):
            return ""
        reply = await self.fetch_json(URL, params={"latitude": lat, "longitude": lon, "current": "weather_code,is_day"}, max_age=None)
        now = (reply[0] or {}).get("current") or {}
        code = now.get("weather_code")
        return from_wmo(code, now.get("is_day", 0)) if isinstance(code, int) else ""

    async def render(self) -> str:
        effect = await self.current()
        if not effect:
            return ""
        normal = self.config["amount"] == "normal"
        tiles = []
        if effect in ("snow", "rain"):
            per_tile = {"snow": (2, 4), "rain": (5, 10)}[effect][normal]
            tiles = [tile(effect, per_tile, f"{effect}{side}{per_tile}") for side in ("left", "right")]
        return self.render_template("widget.html", effect=effect, tiles=tiles, tile=TILE, strip=STRIP)
