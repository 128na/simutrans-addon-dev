#!/bin/bash
# iss の way と AMI の way を、同じ区画（ingame/iss_lineup.nut。sample.nut の A・F・C・B・D・E と同じ座標）で敷いて撮る（#447）。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> bash ingame/iss_compare.sh iss <PORT> <出力フォルダ> <way の名前:短い名>...
#   GAME_DIR=<検証用のフォルダ> bash ingame/iss_compare.sh ami <PORT> <出力フォルダ> <way の名前:短い名>...
# 例: iss_wtg_0360_slab_single:slab を iss 側、ami_rail_slab:slab を ami 側に渡すと、<出力>/iss_slab_temperate_B.png と <出力>/ami_slab_temperate_B.png ができる。
# REFS はメインのチェックアウトの隣の refs/（親フォルダの構成）。見つからなければ ISS_PAK を渡す。
# 1 本ごとに 32 タイルずつ南へずらし、温暖側（x=20）と降雪側（x=276）に敷く。撮るのは区画 AFC・B・DE（sample_spots.sh と同じ座標）。
# ZOOM で拡大率を替えられる（既定 3）。
# iss 側は iss_rail_way.pak（ISS_PAK で替えられる）を足して起動する。ゲームは work/cmp_game/<PORT>/ の写しで、GAME_DIR には書き込まない。終わると閉じる。
SIDE=${1:?iss か ami}; PORT=${2:?PORT}; OUT=${3:?出力フォルダ}; shift 3
export PORT
SAVE=${SAVE:-flat_512_left_v64}  # 敷く場所が前の地図向けのまま（#696）
source "$(dirname "$0")/nut_lib.sh"
source "$(dirname "$0")/game_lib.sh"
WORK="work/cmp_game/$PORT"
REFS=$(cd "$(dirname "$0")" && git rev-parse --path-format=absolute --git-common-dir 2> /dev/null | xargs dirname | xargs dirname)/refs
ISS_PAK=${ISS_PAK:-"$REFS/iss/release/pak128/iss_rail_way.pak"}
trap game_cleanup EXIT
GAME_TAG=iss_compare
if [ "$SIDE" = iss ]; then
  game_start "dist/ami.pak=ami.pak" "$ISS_PAK" || exit 1
else
  game_start "dist/ami.pak=ami.pak" || exit 1
fi
mkdir -p "$OUT"
k=0
for spec in "$@"; do
  IFS=: read TR NAME <<< "$spec"
  OY=$((20 + k * 32))
  for ox in 20 276; do
    SED="s/^local WAY = .*/local WAY = \"$TR\";/;s/^local OX = .*/local OX = $ox;/;s/^local OY = .*/local OY = $OY;/"
    echo "[$NAME $ox] $($M --run-squirrel "$(nut_script ingame/iss_lineup.nut "$SED" | guard_nut)" --timeout 120 | head -c 400)"
  done
  # 降雪側を雪の気候に塗り直す（敷いた後でないと、土地を上げたタイルが温暖に変わる）
  $M --run-squirrel "command_x(tool_set_climate).work(player_x(0), coord3d(275, $((OY - 1)), 0), coord3d(300, $((OY + 14)), 0), \"7\"); return 1;" > /dev/null 2>&1
  for season in temperate:20 snow:276; do
    IFS=: read s ox <<< "$season"
    for spot in AFC:8:2 B:3:7 DE:14:7; do
      IFS=: read n x y <<< "$spot"
      $M --run-squirrel "gui.close_all_windows(); gui.set_zoom(${ZOOM:-3}); gui.jump(coord3d($((ox + x)),$((OY + y)),0)); return 1;" > /dev/null 2>&1
      sleep 1
      $M --capture "$OUT/${SIDE}_${NAME}_${s}_${n}.png" > /dev/null 2>&1 && echo "[capture] ${SIDE}_${NAME}_${s}_${n}"
    done
  done
  k=$((k + 1))
done
