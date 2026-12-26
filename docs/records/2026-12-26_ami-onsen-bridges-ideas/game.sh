#!/usr/bin/env bash
# 案の試しの pak を AMI の pak に足して、ゲームで撮る（#1525）。先に setup-cloud-game.sh と pack/build.py を流す。
#   bash game.sh <sheets のフォルダ> <出力のフォルダ> <onsen|susp|susp2> <day|night|snow|snownight> ...
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; ami="$here/../../../addons/ami"
sheets="$(realpath "$1")"; out="$(realpath -m "$2")"; view="$3"; shift 3
mkdir -p "$out"; w="$(mktemp -d)"; trap 'rm -rf "$w"' EXIT
cp "$sheets"/*.png "$w/"; python3 -X utf8 "$here/make_dat.py" "$w"
(cd "$w" && makeobj pak256 try.pak try.dat > makeobj.log 2>&1) || { cat "$w/makeobj.log"; exit 1; }
grep -E 'ERROR' "$w/makeobj.log" && exit 1
(cd "$w" && makeobj merge all.pak "$(realpath "$ami/dist/ami.pak")" try.pak > merge.log 2>&1) || { cat "$w/merge.log"; exit 1; }
port=47500
for mode in "$@"; do
  snow=false; [[ $mode == snow* ]] && snow=true
  level=0; [[ $mode == *night ]] && level=4
  sed "s/local SNOW = false, VIEW = \"onsen\"/local SNOW = $snow, VIEW = \"$view\"/" "$here/shot.nut" > "$w/$mode.nut"
  port=$((port + 1))
  PORT=$port PAK="$w/all.pak" SCREEN="${SCREEN:-1400x900}" DAYNIGHT_LEVEL=$level bash "$ami/ingame/cloud_shot.sh" "$w/$mode.nut" "$out/${view}_$mode.png" &
done
wait
