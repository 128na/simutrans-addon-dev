#!/bin/bash
# iss と AMI の景観（歩道・電柱・盛土・標識・水路）を、同じ区画（ingame/iss_g3.nut）に敷いて撮る（#447 群 3）。
# 使い方は iss_g2.sh と同じ（アドオンのディレクトリで。dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/iss_g3.sh iss|ami <出力フォルダ> > work/g3.log 2>&1
# <出力>/<iss|ami>_<温暖|雪>_<場所>.png ができる。ZOOM（既定 3）。ゲームは work/g3_game/<PORT>/ の写しで、終わると閉じる。
SIDE=${1:?iss か ami}; OUT=${2:?出力フォルダ}
export PORT=${PORT:?PORT}
SAVE=${SAVE:-flat_512_left_v64}  # 敷く場所が前の地図向けのまま（#696）
source "$(dirname "$0")/nut_lib.sh"
source "$(dirname "$0")/game_lib.sh"
WORK="work/g3_game/$PORT"
REFS=$(cd "$(dirname "$0")" && git rev-parse --path-format=absolute --git-common-dir 2> /dev/null | xargs dirname | xargs dirname)/refs
ISSD=${ISS_DIR:-"$REFS/iss/release/pak128"}
trap game_cleanup EXIT
GAME_TAG=iss_g3
if [ "$SIDE" = iss ]; then
  game_start "dist/ami.pak=ami.pak" "$ISSD/iss_road_way.pak" "$ISSD/iss_rail_way.pak" "$ISSD/iss_util_sidewalk.pak" \
    "$ISSD/iss_util_embankment.pak" "$ISSD/iss_road_sign.pak" "$ISSD/iss_water_way.pak" "$ISSD/iss_util_road_misc.pak" \
    "$ISSD/iss_road_way-object.pak" || exit 1
else
  game_start "dist/ami.pak=ami.pak" || exit 1
fi
mkdir -p "$OUT"
for ox in 20 276; do
  SED="s/^local SIDE = .*/local SIDE = \"$SIDE\";/;s/^local OX = .*/local OX = $ox;/"
  echo "[run $ox] $($M --run-squirrel "$(nut_script ingame/iss_g3.nut "$SED" | guard_nut)" --timeout 120 | head -c 3000)"
done
$M --run-squirrel "command_x(tool_set_climate).work(player_x(0), coord3d(275, 19, 0), coord3d(300, 70, 0), \"7\"); return 1;" > /dev/null 2>&1
for season in temperate:20 snow:276; do
  IFS=: read s ox <<< "$season"
  for spot in S:8:3 SN:18:5 P:5:8 E:7:14 EB:7:19 G:28:4 W:5:27; do
    IFS=: read n x y <<< "$spot"
    $M --run-squirrel "gui.close_all_windows(); gui.set_zoom(${ZOOM:-3}); gui.jump(coord3d($((ox + x)),$((20 + y)),0)); return 1;" > /dev/null 2>&1
    sleep 1
    $M --capture "$OUT/${SIDE}_${s}_${n}.png" > /dev/null 2>&1 && echo "[capture] ${SIDE}_${s}_${n}"
  done
done
