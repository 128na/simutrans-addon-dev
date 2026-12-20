#!/bin/bash
# くどさの物差しを合わせる見本（ingame/calib.nut）を撮る（#56 の C）。
# 敷く前の地面と敷いた後を、同じ場所・同じ拡大率で撮る（差から way の画素だけを選ぶため。tools/blender/busy_measure.py）。
# 使い方（アドオンのディレクトリで。python -X utf8 blender/refine/calib.py で work/calib/ami_calib.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=47125 bash ingame/calib_capture.sh
# ゲームは work/calib_game/<PORT>/ の写し（GAME_DIR の exe・dll・設定・pak128・addons と保存データ）に PAKS を足して起動し、
# 撮り終えたら閉じて写しも消す。GAME_DIR には書き込まない（同時に別のセッションが撮っても取り合わない。ポートは PORT で分ける）。
# NUT（既定 ingame/calib.nut）で敷く見本を替えられる（WAYS の行を WAYS_NUT で置き換える）。
# PRE=1 を渡すと、地面を撮る前に NUT の STAGE を "pre" にして流す（地形を作る見本: ingame/calib_bt.nut）。
# 画像は OUT（既定 work/calib/shots）に <気候>_<段の名前>_z<拡大率>_<bare|way>.png で置く
PORT=${PORT:?PORT を指定する}
OUT=${OUT:-work/calib/shots}
ZOOMS=${ZOOMS:-"3 4 6"}   # 3 が等倍、4 が 3/4、6 が 1/2（本体 display/simgraph16.cc の zoom_num・zoom_den）
SAVE=${SAVE:-flat_512_left_v64}  # 敷く場所が前の地図向けのまま（#696）
source "$(dirname "$0")/nut_lib.sh"
source "$(dirname "$0")/game_lib.sh"   # 起動・停止・MCP のコマンド M（#243）
# 並べる way（calib.nut の WAYS）と、画像の名前に使う短い名前。手本の way は GAME_DIR に入っているもの（既定は pak128 本体の在来線と SIS の新幹線の線路）。WAYS_NUT を渡すと、その way を並べる（ラウンドの比べ: #56）
WAYS_NUT=${WAYS_NUT:-"ami_rail_ballast_calib0 ami_rail_ballast_calib1 ami_rail_ballast_calib2 ami_rail_ballast_calib3 ami_rail_ballast_calib4 Rail_160_Tracks SIS_ST_TGbl_E01-999S"}
WAYS=""
for w in $WAYS_NUT; do
  case $w in
    Rail_160_Tracks) WAYS="$WAYS pak128" ;; iss_wtg_0240_single) WAYS="$WAYS iss" ;; SIS_ST_TGbl_E01-999S) WAYS="$WAYS sis" ;;
    ami_rail_ballast_*) WAYS="$WAYS ${w#ami_rail_ballast_}" ;; *) WAYS="$WAYS ${w#ami_}" ;;
  esac
done
PAKS=${PAKS:-work/calib/ami_calib.pak}   # GAME_DIR/addons/pak128/ に入れる pak（空白区切り）
DX=16

NUT=${NUT:-ingame/calib.nut}
WORK="work/calib_game/$PORT"

trap game_cleanup EXIT
trap 'exit 130' INT TERM
GAME_TAG=calib
game_start $PAKS || exit 1
mkdir -p "$OUT"

shoot() {  # $1 = bare|way
  for season in temperate:20:20 snow:276:20; do
    IFS=: read s ox oy <<< "$season"
    i=0
    for w in $WAYS; do
      for z in $ZOOMS; do
        $M --run-squirrel "gui.close_all_windows(); gui.set_zoom($z); gui.jump(coord3d($((ox + i * DX + 5)),$((oy + 5)),0)); return 1;" > /dev/null 2>&1
        sleep 1
        $M --capture "$OUT/${s}_${w}_z${z}_$1.png" > /dev/null 2>&1 || echo "[calib] 撮れなかった: ${s}_${w}_z${z}_$1"
      done
      i=$((i + 1))
    done
  done
}

WAYS_SQ="[$(printf '"%s",' $WAYS_NUT | sed 's/,$//')]"
nut() { nut_script "$NUT" "s/^local WAYS = .*/local WAYS = $WAYS_SQ;/" "s/^local STAGE = .*/local STAGE = \"$1\";/" | guard_nut; }
# PRE=1: 地面を撮る前に、NUT の STAGE を "pre" にして流す（地形を作る。ingame/calib_bt.nut のトンネル）
[ -n "$PRE" ] && echo "[calib] pre: $($M --run-squirrel "$(nut pre)" --timeout 300)"
shoot bare
echo "[calib] $($M --run-squirrel "$(nut lay)" --timeout 300)"
shoot way
echo "[calib] $OUT に撮った（ゲームは閉じ、写しは消す）"
