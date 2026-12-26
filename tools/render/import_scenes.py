"""Copies finished pictures into the integration: python import_scenes.py <folder from zloz.py>"""

from pathlib import Path
import shutil
import sys

from PIL import Image

SEASONS = {
    "zima": "winter",
    "wiosna": "spring",
    "lato": "summer",
    "jesien": "autumn",
    "boze_narodzenie": "christmas",
    "wielkanoc": "easter",
}
PERIODS = {
    "swit": "dawn",
    "rano": "morning",
    "dzien": "day",
    "wieczor": "evening",
    "noc": "night",
}
source = Path(sys.argv[1])
target = Path(__file__).parents[2] / "custom_components/seasonal_scenes/scenes"
for season, season_en in SEASONS.items():
    for period, period_en in PERIODS.items():
        old, new = source / f"{season}_{period}", target / f"{season_en}_{period_en}"
        new.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(old / "panel.webp", new / "landscape.webp")
        shutil.copyfile(old / "telefon.webp", new / "portrait.webp")
        with Image.open(old / "mini.webp") as image:
            image.convert("RGB").resize((400, 250), Image.Resampling.LANCZOS).save(
                new / "thumb.webp", quality=80, method=6
            )
