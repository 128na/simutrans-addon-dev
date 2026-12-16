#!/bin/bash
# #447 で比べ漏れた物（#467）を、iss と AMI の同じ区画（ingame/iss_rest.nut）に敷いて撮る。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/iss_rest.sh iss|ami <出力フォルダ> > work/rest.log 2>&1
# <出力>/<iss|ami>_<温暖|雪>_<場所>.png ができる。ZOOM（既定 3）。ゲームは work/rest_game/<PORT>/ の写しで、終わると閉じる。
# 建てた車庫は少しのあいだ工事中の絵になるので、撮る前に WAIT 秒（既定 100）待つ。
SIDE=${1:?iss か ami}; OUT=${2:?出力フォルダ}
export PORT=${PORT:?PORT}
SAVE=${SAVE:-flat_512_left_v64}  # 敷く場所が前の地図向けのまま（#696）
source "$(dirname "$0")/nut_lib.sh"
source "$(dirname "$0")/game_lib.sh"
WORK="work/rest_game/$PORT"
REFS=$(cd "$(dirname "$0")" && git rev-parse --path-format=absolute --git-common-dir 2> /dev/null | xargs dirname | xargs dirname)/refs
ISSD=${ISS_DIR:-"$REFS/iss/release/pak128"}
trap game_cleanup EXIT
GAME_TAG=iss_rest
if [ "$SIDE" = iss ]; then
  paks=()
  for p in rail_way road_way water_way monorail_way maglev_way crossing rail_tunnel monorail_tunnel maglev_tunnel \
    depot_building util_pier util_rail_misc; do paks+=("$ISSD/iss_$p.pak"); done
  game_start "dist/ami.pak=ami.pak" "${paks[@]}" || exit 1
else
  game_start "dist/ami.pak=ami.pak" || exit 1
fi
mkdir -p "$OUT"
for ox in 20 276; do
  SED="s/^local SIDE = .*/local SIDE = \"$SIDE\";/;s/^local OX = .*/local OX = $ox;/"
  echo "[run $ox] $($M --run-squirrel "$(nut_script ingame/iss_rest.nut "$SED" | guard_nut)" --timeout 120 | head -c 3000)"
done
$M --run-squirrel "command_x(tool_set_climate).work(player_x(0), coord3d(275, 19, 0), coord3d(320, 95, 0), \"7\"); return 1;" > /dev/null 2>&1
sleep "${WAIT:-100}"
for season in temperate:20 snow:276; do
  IFS=: read s ox <<< "$season"
  for spot in C:4:4 T0:4:16 T1:4:24 T2:4:32 T3:4:38 D0:5:49 D1:5:61 D2:5:67 P:26:7 Pe:26:22 P6:26:12 Pe3:26:27 V:37:5; do
    IFS=: read n x y <<< "$spot"
    $M --run-squirrel "gui.close_all_windows(); gui.set_zoom(${ZOOM:-3}); gui.jump(coord3d($((ox + x)),$((20 + y)),0)); return 1;" > /dev/null 2>&1
    sleep 1
    $M --capture "$OUT/${SIDE}_${s}_${n}.png" > /dev/null 2>&1 && echo "[capture] ${SIDE}_${s}_${n}"
  done
done
