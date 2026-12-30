#!/bin/bash
# 旧描画位置の線路の坂で、道床の中にのぞく地面の画素を数える（#1961。見本は ingame/old_slope.nut、数え方は ingame/old_slope_judge.py）。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak と dist/ami_rail_old.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/old_slope_check.sh
# NAMES="way の名前 …" で線路の種類を替える（基盤の版なども）。出力は OUT（既定 work/old_slope）の ground/・way/・judge/ と judge.log
PORT=${PORT:?PORT に MCP のポートを指定する}
OUT=${OUT:-work/old_slope}
NAMES=${NAMES:-ami_rail_ballast_old ami_rail_concrete_old ami_rail_ladder_old ami_rail_slab_old ami_rail_wood_old ami_rail_ballast}
ZOOMS=${ZOOMS:-0 1 2 3 4}
set -o pipefail  # judge の失敗を tee で消さない
NUT=ingame/old_slope.nut
source "$(dirname "$0")/nut_lib.sh"
source "$(dirname "$0")/game_lib.sh"
WORK="work/old_slope_game/$PORT"
trap game_cleanup EXIT
trap 'exit 130' INT TERM
rm -rf "$OUT/ground" "$OUT/way" "$OUT/judge"
mkdir -p "$OUT/ground" "$OUT/way"
GAME_TAG=old_slope
GAME_ARGS=${GAME_ARGS:--screensize 1600x1000}
game_start "${PAK:-dist/ami.pak}=ami.pak" "${OLD_PAK:-dist/ami_rail_old.pak}=ami_rail_old.pak" $EXTRA_PAKS || exit 1
q=$(for n in $NAMES; do printf '"%s", ' "$n"; done)

run() {  # run <ground|way>
  local r
  r=$($M --run-squirrel "$(nut_script "$NUT" "s/^local PHASE = .*/local PHASE = \"$1\";/" "s/^local NAMES = .*/local NAMES = [${q%, }];/" | guard_nut)" --timeout 300 2>&1)
  case $r in *'"result":"ok"'*) ;; *) echo "[old_slope] $1 を敷けない: ${r:0:1500}"; exit 1 ;; esac
}
shoot() {  # shoot <フォルダ>: 温暖側を ZOOMS の倍率ごとに撮る（雪の絵は透けの形が夏と同じ）
  local i=0 n s z
  for n in $NAMES; do
    for z in $ZOOMS; do
      for s in 1 2; do
        $M --run-squirrel "$(jump_nut $((100 + 30 * i)) $((100 + 30 * (s - 1))) "$z")" > /dev/null 2>&1
        sleep 1
        $M --capture "$OUT/$1/${n#ami_}_z${z}_$s.png" > /dev/null 2>&1
      done
    done
    i=$((i + 1))
  done
}

run ground
shoot ground
run way
shoot way
# 撮り漏れがあれば失敗にする（種類 × 倍率 × 段 2）
want=$(($(wc -w <<< "$NAMES") * $(wc -w <<< "$ZOOMS") * 2))
for d in ground way; do
  got=$(find "$OUT/$d" -name '*.png' | wc -l)
  [ "$got" -eq "$want" ] || { echo "[old_slope] $d の画面が $got 枚（$want 枚のはず）"; exit 1; }
done
python -X utf8 ingame/old_slope_judge.py "$OUT/ground" "$OUT/way" "$OUT/judge" | tee "$OUT/judge.log"
