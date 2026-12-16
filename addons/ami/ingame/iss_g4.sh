#!/bin/bash
# iss と AMI の建物と道具（車庫・操車場・転車台）を、同じ区画（ingame/iss_g4.nut）に敷いて撮る（#447 群 4）。
# 使い方は iss_g2.sh と同じ（アドオンのディレクトリで。dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/iss_g4.sh iss|ami <出力フォルダ> > work/g4.log 2>&1
# <出力>/<iss|ami>_<温暖|雪>_<場所>.png ができる。ZOOM（既定 3）。ゲームは work/g4_game/<PORT>/ の写しで、終わると閉じる。
SIDE=${1:?iss か ami}; OUT=${2:?出力フォルダ}
export PORT=${PORT:?PORT}
SAVE=${SAVE:-flat_512_left_v64}  # 敷く場所が前の地図向けのまま（#696）
source "$(dirname "$0")/nut_lib.sh"
source "$(dirname "$0")/game_lib.sh"
WORK="work/g4_game/$PORT"
REFS=$(cd "$(dirname "$0")" && git rev-parse --path-format=absolute --git-common-dir 2> /dev/null | xargs dirname | xargs dirname)/refs
ISSD=${ISS_DIR:-"$REFS/iss/release/pak128"}
trap game_cleanup EXIT
GAME_TAG=iss_g4
if [ "$SIDE" = iss ]; then
  game_start "dist/ami.pak=ami.pak" "$ISSD/iss_road_way.pak" "$ISSD/iss_rail_way.pak" "$ISSD/iss_depot_building.pak" \
    "$ISSD/iss_util_rail_misc.pak" || exit 1
else
  game_start "dist/ami.pak=ami.pak" || exit 1
fi
mkdir -p "$OUT"
for ox in 20 276; do
  SED="s/^local SIDE = .*/local SIDE = \"$SIDE\";/;s/^local OX = .*/local OX = $ox;/"
  echo "[run $ox] $($M --run-squirrel "$(nut_script ingame/iss_g4.nut "$SED" | guard_nut)" --timeout 120 | head -c 3000)"
done
$M --run-squirrel "command_x(tool_set_climate).work(player_x(0), coord3d(275, 19, 0), coord3d(300, 70, 0), \"7\"); return 1;" > /dev/null 2>&1
# 建てた建物は、ゲームの時間で少しのあいだ工事中の絵になる（dat に noconstruction=1 のある物は出ない。iss と AMI の車庫は出ない）。撮る前に待つ
sleep "${WAIT:-100}"
for season in temperate:20 snow:276; do
  IFS=: read s ox <<< "$season"
  for spot in D1:5:5 D2:5:19 Y:3:42 T:11:41; do
    IFS=: read n x y <<< "$spot"
    $M --run-squirrel "gui.close_all_windows(); gui.set_zoom(${ZOOM:-3}); gui.jump(coord3d($((ox + x)),$((20 + y)),0)); return 1;" > /dev/null 2>&1
    sleep 1
    $M --capture "$OUT/${SIDE}_${s}_${n}.png" > /dev/null 2>&1 && echo "[capture] ${SIDE}_${s}_${n}"
  done
done
