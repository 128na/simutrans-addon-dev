#!/bin/bash
# iss と AMI の線路の壁・高架・橋脚（群 1 の残り）を、同じ区画（ingame/iss_g1r.nut）に敷いて撮る（#447）。
# 使い方は iss_g2.sh と同じ（アドオンのディレクトリで。dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/iss_g1r.sh iss|ami <出力フォルダ> > work/g1r.log 2>&1
# <出力>/<iss|ami>_temperate_<場所>.png ができる。ZOOM（既定 3）。ゲームは work/g1r_game/<PORT>/ の写しで、終わると閉じる。
SIDE=${1:?iss か ami}; OUT=${2:?出力フォルダ}
export PORT=${PORT:?PORT}
SAVE=${SAVE:-flat_512_left_v64}  # 敷く場所が前の地図向けのまま（#696）
source "$(dirname "$0")/nut_lib.sh"
source "$(dirname "$0")/game_lib.sh"
WORK="work/g1r_game/$PORT"
REFS=$(cd "$(dirname "$0")" && git rev-parse --path-format=absolute --git-common-dir 2> /dev/null | xargs dirname | xargs dirname)/refs
ISSD=${ISS_DIR:-"$REFS/iss/release/pak128"}
trap game_cleanup EXIT
GAME_TAG=iss_g1r
if [ "$SIDE" = iss ]; then
  game_start "dist/ami.pak=ami.pak" "$ISSD/iss_rail_way.pak" "$ISSD/iss_util_pier.pak" || exit 1
else
  game_start "dist/ami.pak=ami.pak" || exit 1
fi
mkdir -p "$OUT"
SED="s/^local SIDE = .*/local SIDE = \"$SIDE\";/"
echo "[run] $($M --run-squirrel "$(nut_script ingame/iss_g1r.nut "$SED" | guard_nut)" --timeout 120 | head -c 3000)"
for spot in W:6:6 Wns:18:6 E:6:21 Ens:18:21 P:7:32; do
  IFS=: read n x y <<< "$spot"
  $M --run-squirrel "gui.close_all_windows(); gui.set_zoom(${ZOOM:-3}); gui.jump(coord3d($((20 + x)),$((20 + y)),0)); return 1;" > /dev/null 2>&1
  sleep 1
  $M --capture "$OUT/${SIDE}_temperate_${n}.png" > /dev/null 2>&1 && echo "[capture] ${SIDE}_${n}"
done
