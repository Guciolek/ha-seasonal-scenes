# How the pictures are made

Only needed if you want to change the scenes. Comments and file names in the scripts are in Polish.

| File | What it does |
|---|---|
| `scena.py` | builds and lights the 3D scene (Blender as a Python module) |
| `zloz.py` | adds sky, mist, snow and colours, and limits the brightness so that text stays readable |
| `renderuj.sh` | runs both for all seasons, about one minute per picture |
| `import_scenes.py` | copies the result into the integration |

```bash
uv venv --python 3.13 .blender
uv pip install --python .blender/bin/python bpy --extra-index-url https://download.blender.org/pypi/
uv venv .venv && uv pip install --python .venv/bin/python numpy scipy pillow
MOTYWY_WYNIK=./out ./renderuj.sh            # or: ./renderuj.sh zima
.venv/bin/python import_scenes.py ./out     # needs all six seasons
```
