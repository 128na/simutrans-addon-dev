#!/bin/bash
# 斜張橋に見せる way（#382）の見本。ingame/stayed.nut をゲームの写しで流して撮る。
# ゲームは work/stayed_game/<PORT>/ の写し。GAME_DIR には書き込まない。
# 使い方（アドオンのディレクトリで。python -X utf8 build.py で dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=47320 bash ingame/stayed.sh             … 起動して温暖側と降雪側（x+256）に敷く
#   PORT=47320 CAPTURE=1 OUT=work/stayed/shots bash ingame/stayed.sh         … 区画ごとに撮る（SNOW=1 で降雪側。名前の先頭に snow_）
#   PORT=47320 STOP=1 bash ingame/stayed.sh                                  … 閉じて写しを消す
# ZOOM は gui.set_zoom の値（3 が等倍）。EXTRA_PAKS（空白区切り）の pak は写しにだけ入れる
PORT=${PORT:?PORT を指定する}
source "$(dirname "$0")/game_lib.sh"   # 起動・停止・MCP のコマンド M（#243）
WORK="work/stayed_game/$PORT"
# 撮る所: 名前 x y（原点からのずれ）
SPOTS="rail_ew 7 4
road_ew 7 14
rail_ns 30 7
road_ns 40 7"

if [ "$STOP" = 1 ]; then game_stop; echo "[stayed] stopped"; exit 0; fi

run_nut() { $M --run-squirrel "$(sed -e "s/^local OX = 20;/local OX = $1;/" -e "s/^local SNOW = 9;/local SNOW = $2;/" -e 's/^[[:space:]]*//' -e '/^\/\//d' -e '/^$/d' ingame/stayed.nut)" --timeout 300; }

if [ "$CAPTURE" = 1 ]; then
  OUT=${OUT:-work/stayed/shots}
  mkdir -p "$OUT"
  OX=20; PRE=""; [ "$SNOW" = 1 ] && OX=276 && PRE="snow_"
  echo "$SPOTS" | while read -r name dx dy; do
    $M --run-squirrel "gui.close_all_windows(); gui.set_zoom(${ZOOM:-3}); gui.jump(coord3d($((OX + dx)),$((20 + dy)),0)); return 1;" > /dev/null 2>&1
    sleep 1
    $M --capture "$OUT/${PRE}$name.png" > /dev/null 2>&1 && echo "[capture] $OUT/${PRE}$name.png"
  done
  exit 0
fi

PAK=${PAK:-dist/ami.pak}
GAME_TAG=stayed
game_start "$PAK=ami.pak" $EXTRA_PAKS || exit 1
run_nut 20 9
run_nut 276 0
