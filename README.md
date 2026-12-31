# mirrordash-weather-effects

Weather over the whole [MirrorDash](https://github.com/Menturan/MirrorDash) mirror: a few snowflakes or raindrops
along the sides, a faint haze for fog, a warm glow for sun. Other weather draws nothing. The cards stay visible.

Put it in the **Foreground** position. No script permission is needed.

![Snow at the sides](screenshot.png)

## Settings

| Setting | Default | What it does |
| :--- | :--- | :--- |
| Effect | Follow the weather | Or always Snow, Rain, Fog, Sun, or Off. |
| Amount | Subtle | How much snow or rain falls. |
| Home Assistant weather | `weather.smhi_home` | Add it in the Home Assistant module and tick *Share with other modules*. Until it is heard, Open-Meteo answers for the mirror's place. |

## What it costs

Fog and sun stand still. Snow and rain move two narrow strips in steps (24 and 30 redraws a second) and keep the
Raspberry Pi drawing. Not measured on a mirror yet; turn it Off if a video stutters or the Pi runs warm.
While a module plays a video the effect is hidden.
