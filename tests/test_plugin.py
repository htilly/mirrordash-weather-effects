from unittest.mock import AsyncMock

import pytest

from mirrordash_weather_effects import plugin


def module(**config):
    m = plugin.WeatherEffectsModule({"effect": "auto", "amount": "subtle", "weather_entity": "weather.smhi_home",
                                     "globals": {"latitude": 59.2, "longitude": 18.0}, **config})
    m.render_template = lambda name, **kw: f"{kw['effect']}:{len(kw['tiles'])}:{kw['tiles']}"
    m.fetch_json = AsyncMock(return_value=({"current": {"weather_code": 73, "is_day": 1}}, None))
    return m


def test_codes():
    assert [plugin.from_wmo(c, 1) for c in (0, 3, 45, 61, 73, 95)] == ["sun", "", "fog", "rain", "snow", "rain"]
    assert plugin.from_wmo(0, 0) == ""


@pytest.mark.asyncio
async def test_open_meteo_until_home_assistant_is_heard():
    m = module()
    assert (await m.render()).startswith("snow:2")
    await m.on_weather({"state": "fog"})
    assert m.changed.is_set()
    assert await m.render() == "fog:0:[]"
    await m.on_weather({"state": "unavailable"})
    assert await m.render() == "fog:0:[]"


@pytest.mark.asyncio
async def test_same_weather_same_html():
    m = module(effect="rain")
    assert await m.render() == await m.render()


@pytest.mark.asyncio
async def test_off_cloudy_and_no_answer_draw_nothing():
    assert await module(effect="off").render() == ""
    m = module()
    await m.on_weather({"state": "cloudy"})
    assert await m.render() == ""
    m = module()
    m.fetch_json = AsyncMock(return_value=(None, "offline"))
    assert await m.render() == ""
