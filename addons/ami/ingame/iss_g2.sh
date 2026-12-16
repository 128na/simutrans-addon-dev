#!/bin/bash
# iss と AMI の橋・トンネル・踏切を、同じ区画（ingame/iss_g2.nut）に敷いて撮る（#447 群 2）。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/iss_g2.sh iss <出力フォルダ> > work/g2.log 2>&1
#   GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/iss_g2.sh ami <出力フォルダ> > work/g2.log 2>&1
# <出力>/<iss|ami>_<温暖|雪>_<場所>.png ができる。ZOOM（既定 3）で拡大率を替える。ゲームは work/g2_game/<PORT>/ の写しで、終わると閉じる。
# 出力はパイプにつながない（子のゲームがパイプを握り続ける）。
SIDE=${1:?iss か ami}; OUT=${2:?出力フォルダ}
export PORT=${PORT:?PORT}
SAVE=${SAVE:-flat_512_left_v64}  # 敷く場所が前の地図向けのまま（#696）
source "$(dirname "$0")/nut_lib.sh"
source "$(dirname "$0")/game_lib.sh"
WORK="work/g2_game/$PORT"
REFS=$(cd "$(dirname "$0")" && git rev-parse --path-format=absolute --git-common-dir 2> /dev/null | xargs dirname | xargs dirname)/refs
ISSD=${ISS_DIR:-"$REFS/iss/release/pak128"}
trap game_cleanup EXIT
GAME_TAG=iss_g2
if [ "$SIDE" = iss ]; then
  game_start "dist/ami.pak=ami.pak" "$ISSD/iss_rail_way.pak" "$ISSD/iss_road_way.pak" "$ISSD/iss_rail_bridge.pak" \
    "$ISSD/iss_road_bridge.pak" "$ISSD/iss_rail_tunnel.pak" "$ISSD/iss_road_tunnel.pak" "$ISSD/iss_crossing.pak" || exit 1
else
  game_start "dist/ami.pak=ami.pak" || exit 1
fi
mkdir -p "$OUT"
for ox in 20 276; do
  SED="s/^local SIDE = .*/local SIDE = \"$SIDE\";/;s/^local OX = .*/local OX = $ox;/"
  echo "[run $ox] $($M --run-squirrel "$(nut_script ingame/iss_g2.nut "$SED" | guard_nut)" --timeout 120 | head -c 3000)"
done
$M --run-squirrel "command_x(tool_set_climate).work(player_x(0), coord3d(275, 19, 0), coord3d(300, 70, 0), \"7\"); return 1;" > /dev/null 2>&1
for season in temperate:20 snow:276; do
  IFS=: read s ox <<< "$season"
  for spot in R1:7:5 R2:19:7 D1:7:17 D2:22:7 T:4:31 X:7:41; do
    IFS=: read n x y <<< "$spot"
    $M --run-squirrel "gui.close_all_windows(); gui.set_zoom(${ZOOM:-3}); gui.jump(coord3d($((ox + x)),$((20 + y)),0)); return 1;" > /dev/null 2>&1
    sleep 1
    $M --capture "$OUT/${SIDE}_${s}_${n}.png" > /dev/null 2>&1 && echo "[capture] ${SIDE}_${s}_${n}"
  done
done
