#!/usr/bin/env bash
# 試しの柵と一般道路だけの pak を組み、つづら折りに敷いて昼・夜・雪を撮る（#1530）。先に addons/ami/setup-cloud-game.sh を流す。
# 使い方: bash shots.sh <作業用のフォルダ（compose.py が sheets/ を書いた所）>   … game_day.png・game_night.png・game_snow.png
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
w="$(cd "$1" && pwd)"
ami="$here/../../../addons/ami"
makeobj="${MAKEOBJ:-$(ls ~/.cache/simutrans-addon-dev/ci-tools/makeobj/*/makeobj | head -1)}"
rm -rf "$w/pak"; mkdir "$w/pak"
cp "$w"/sheets/*.{dat,png} "$ami"/src/ami_road_general.{dat,png} "$w/pak/"
(cd "$w/pak" && "$makeobj" pak256 "$w/trial.pak" *.dat > "$w/makeobj.log" 2>&1)   # シートのセルは 256px
sed 's/local SNOW = false/local SNOW = true/' "$here/trial.nut" > "$w/trial_snow.nut"
export PAK="$w/trial.pak" SCREEN="${SCREEN:-1600x960}"
cd "$ami"
PORT=47501 bash ingame/cloud_shot.sh "$here/trial.nut" "$w/game_day.png" & a=$!
PORT=47502 DAYNIGHT_LEVEL=4 bash ingame/cloud_shot.sh "$here/trial.nut" "$w/game_night.png" & b=$!
PORT=47503 bash ingame/cloud_shot.sh "$w/trial_snow.nut" "$w/game_snow.png" & c=$!
wait $a; wait $b; wait $c
