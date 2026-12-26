#!/bin/sh
# wszystkie grafiki: renderuj.sh [sezon ...]   (jeden proces naraz; przy braku pamięci system ubije najpierw ten proces)
# BLENDER = Python z modułem bpy (uv venv --python 3.13; uv pip install bpy --extra-index-url https://download.blender.org/pypi/)
cd "$(dirname "$0")"; unset PYTHONPATH PYTHONHOME; export PYTHONWARNINGS=ignore
R=${RENDERY:-./rendery}; mkdir -p "$R"; : > render.log
for s in ${@:-boze_narodzenie zima wielkanoc wiosna lato jesien}; do
  choom -n 900 -- nice -n 8 "${BLENDER:-./.blender/bin/python}" scena.py $s "*" ${UKLAD:-poziom,pion} "$R" ${PROBKI:-48} 2>&1 | grep "GOTOWE\|rror:\|Traceback" >> render.log
  .venv/bin/python zloz.py "$R" "${s}_*" >> render.log 2>&1
done; echo KONIEC >> render.log
