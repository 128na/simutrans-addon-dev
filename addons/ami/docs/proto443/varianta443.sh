#!/bin/bash
# 試作 A（ガラス + 辺の輪 + 分岐は一体の殻）を描き、pak を作って撮る（128）
S=/c/Users/ichik/AppData/Local/Temp/claude/a49790b69c1e79f0/b088a76d-a5f6-455e-a165-caeca378c426/scratchpad
cd /e/addon_dev/simutrans-addon-dev/.claude/worktrees/issue-442/addons/ami
L=${1:-a2}
export TUBE_RING_MODE=edge
TUBE_PASS=glass python -X utf8 ../../tools/blender/render_parallel.py ami_maglev_tube_cover > $S/va_$L.g.log 2>&1 || { echo glass failed; exit 1; }
cp src/ami_maglev_tube_cover.png $S/va_$L.glass.png
TUBE_PASS=rings python -X utf8 ../../tools/blender/render_parallel.py ami_maglev_tube_cover > $S/va_$L.r.log 2>&1 || { echo rings failed; exit 1; }
cp src/ami_maglev_tube_cover.png $S/va_$L.r1.png
TUBE_SKIPDIAG=1 TUBE_PASS=rings python -X utf8 ../../tools/blender/render_parallel.py ami_maglev_tube_cover > $S/va_$L.r2.log 2>&1 || { echo rings2 failed; exit 1; }
cp src/ami_maglev_tube_cover.png $S/va_$L.r2.png
python -X utf8 $S/compose2_443.py $S/va_$L.glass.png $S/va_$L.r1.png $S/va_$L.r2.png src/ami_maglev_tube_cover.png || { echo compose failed; exit 1; }
cp src/ami_maglev_tube_cover.png $S/va_$L.final.png
python -X utf8 build.py > $S/va_$L.build.log 2>&1 || { echo build failed; exit 1; }
mkdir -p $S/pak_va_$L && cp dist/ami.pak $S/pak_va_$L/
SP="tube:8:29 tube_diag:21:29 tube_depot:2:31 tube_pair:45:40"
GAME_DIR=F:/Simutrans/addon_check NUT=ingame/maglev.nut PAK=$S/pak_va_$L/ami.pak EXTRA_PAKS="$S/veh/vehicle.marine_express.pak" OUT=work/va/$L SPOTS="$SP" JOBS=4 BASE_PORT=47320 timeout 400 bash ingame/sample_parallel.sh > $S/va_$L.shoot.log 2>&1
echo "exit=$?"; tail -n 1 $S/va_$L.shoot.log
git checkout -- src/ami_maglev_tube_cover.png src/ami_maglev_tube_cover.icon_cells.txt 2>/dev/null
