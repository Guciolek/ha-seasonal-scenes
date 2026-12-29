<p align="center"><img src="custom_components/seasonal_scenes/brand/icon@2x.png" width="140" alt="Seasonal Scenes icon"></p>

# Seasonal Scenes

**English** · [Polski](README.pl.md)

[![buycoffee.to](https://img.shields.io/badge/buycoffee.to-guciolek-ffbf00?logo=buymeacoffee&logoColor=black)](https://buycoffee.to/guciolek)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-guciolek-ffdd00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/guciolek)
[![GitHub Sponsors](https://img.shields.io/badge/GitHub%20Sponsors-Guciolek-ea4aaa?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/Guciolek)
![License: MIT](https://img.shields.io/badge/license-MIT-blue)

**A Home Assistant background that follows the time of day, the season and the holidays.**

Snow in winter, blossom in spring, a lit tree at Christmas, painted eggs at Easter. Each of the 30 scenes comes with
matching colours for cards, menus and dialogs, and changes by itself with your local sunrise and sunset.
No YAML, no automations and no extra cards needed.

![Dashboard with the Seasonal Scenes card](docs/img/dashboard.jpg)

## Features

- **30 scenes**: winter, spring, summer, autumn, Christmas and Easter, each at dawn, in the morning, by day, in the
  evening and at night.
- **Automatic**: follows the sun at your home location, or fixed times that you choose.
- **One-tap card** with a thumbnail of every scene and a switch for automatic mode.
- **Phones get their own picture**, composed for an upright screen instead of a cropped wide one. The background stays
  still while you scroll.
- **Dark, light or same as the device.**
- Works offline. The pictures are part of the integration (about 9 MB).
- English and Polish.

![All 30 scenes](docs/img/scenes.jpg)

## Installation

Requires Home Assistant 2025.4 or newer.

**Home Assistant 2026.11 or newer** (built-in Marketplace): **Settings → Marketplace**, search for **Seasonal Scenes**,
select **Install**.

**Older Home Assistant** with [HACS](https://hacs.xyz): search for **Seasonal Scenes**, select **Download**, then restart
Home Assistant.

If it does not show up in the search, add it by hand: Marketplace → **Add from link**, or HACS → ⋮ →
**Custom repositories**, with `https://github.com/Guciolek/ha-seasonal-scenes` (type **Integration** in HACS).

**Without HACS**: copy `custom_components/seasonal_scenes` to the `custom_components` folder of your configuration and
restart Home Assistant.

## Setup

1. **Settings → Devices & services → Add integration → Seasonal Scenes.**
2. Choose the seasons, the holidays, how the time of day changes and the look. The defaults are fine to start with.
3. Done. The background changes on every device that uses the default theme.

### Add the card

1. Open a dashboard and select the pencil → **Add card**.
2. Search for **Seasonal Scenes** and add it. There is nothing to fill in.

Tap a picture to show that scene. It stays until you turn **Automatic** on again. **Turn scenes off** brings back the theme
you had before.

<p>
  <img src="docs/img/phone-card.jpg" width="260" alt="The card on a phone">
  <img src="docs/img/phone-background.jpg" width="260" alt="Background made for phones">
</p>

## Settings

**Settings → Devices & services → Seasonal Scenes → ⚙**, or **Settings** at the bottom of the card.

![Settings menu](docs/img/settings.jpg)

| Menu | What you can change |
|---|---|
| Scene on screen | automatic mode, or one scene picked by hand |
| Seasons and holidays | which ones to use, when Christmas starts and ends, how early Easter starts, Western or Orthodox Easter |
| Time of day | sunrise and sunset, or your own five times |
| Dark or light | dark (easiest to read), light, or the same as the phone or computer |

### When does it change?

| Scene | With the sun |
|---|---|
| dawn | 40 minutes before sunrise |
| morning | 20 minutes after sunrise |
| day | after 30 % of the time between sunrise and sunset |
| evening | 45 minutes before sunset, earlier on long days |
| night | 45 minutes after sunset |

- Seasons start on 1 March, 1 June, 1 September and 1 December. South of the equator they are swapped automatically.
- Christmas is shown from 1 December to 6 January, Easter from Palm Sunday to Easter Monday. Both can be changed or
  switched off.
- A season that is switched off is replaced by the one before it.

## Use in automations

The integration adds two entities, so you can also change scenes from automations, scripts or by voice:

| Entity | What it does |
|---|---|
| `select` Scene | current scene; choosing one turns automatic mode off. Attributes: `automatic_scene`, `next_change` |
| `switch` Automatic | automatic mode |

```yaml
# Christmas night when the tree lights go on
triggers:
  - trigger: state
    entity_id: switch.christmas_tree
    to: "on"
actions:
  - action: select.select_option
    target:
      entity_id: select.seasonal_scenes_scene
    data:
      option: christmas_night
```

## Troubleshooting

**One device does not show the scenes.** It has its own theme. Open your profile (your name in the bottom left corner) and
set the theme to **Use default theme** or **Seasonal Scenes**. The card also tells you when this is the case.

**One dashboard does not show the scenes.** That view has its own background or theme. Edit the view and remove it.

**The card is missing from the list.** Reload the page. In the mobile app, reset the frontend cache in the
Companion app settings (Troubleshooting).

**I want my old theme back.** Select **Turn scenes off** in the card, or remove the integration. Your previous default theme
comes back by itself.

## Known limitations

Home Assistant has no public API for adding a theme from an integration. Seasonal Scenes therefore registers its theme
directly in the frontend integration's internal theme registry (`hass.data["frontend_themes"]`) and fires the
`themes_updated` event. This is a Home Assistant internal, not a supported interface, so a future Home Assistant update
could break the scenes (the background would stop changing or the theme would disappear from the list). If that happens,
please open an issue; the rest of Home Assistant keeps working and removing the integration restores your previous theme.

## About the pictures

Every scene is a 3D render made by the scripts in [tools/render](tools/render). No stock photos or third-party models.

## Support

Seasonal Scenes is free. If it brightens up your home, you can buy me a coffee:

- [buycoffee.to/guciolek](https://buycoffee.to/guciolek)
- [buymeacoffee.com/guciolek](https://buymeacoffee.com/guciolek)
- [GitHub Sponsors](https://github.com/sponsors/Guciolek)

Bug reports and ideas: [GitHub issues](https://github.com/Guciolek/ha-seasonal-scenes/issues).

## License

[MIT](LICENSE)
