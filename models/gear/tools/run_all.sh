#!/bin/sh
# gear group (Clover Blade + Star Compass): sculpt dense -> paint from the sheets -> bake onto the game meshes with one shared atlas ->
# test page -> proof images. No web server needed (tools/page.py hands the files to headless Chrome straight from disk).
set -e
cd /home/claude/work/models/gear
python3 tools/views.py > out/views.log                       # sheet masks -> out/sil_*.png
python3 tools/sculpt_blade.py > out/sculpt_blade.log; tail -1 out/sculpt_blade.log
python3 tools/sculpt_compass.py > out/sculpt_compass.log; tail -1 out/sculpt_compass.log
python3 tools/paint_blade.py > out/paint_blade.log 2>&1 || { tail -5 out/paint_blade.log; echo "PAINT FAILED"; exit 1; }
grep -E "IoU|painted" out/paint_blade.log
python3 tools/paint_compass.py > out/paint_compass.log 2>&1 || { tail -5 out/paint_compass.log; echo "PAINT FAILED"; exit 1; }
grep -E "fit|painted" out/paint_compass.log
python3 tools/lowbake.py | tail -1
python3 build.py
python3 tools/cmp.py gear_cmp.png | grep -v "^\[agent"
python3 tools/moves.py | grep -v "^\[agent"
