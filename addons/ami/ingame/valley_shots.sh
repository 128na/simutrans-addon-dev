#!/bin/bash
# 山あいの谷の場面（valley_scene.nut）と組み合わせ（valley_combos.nut）の撮り直し（#1589）。ゲームを起動して敷き、撮る月まで進めて撮り、閉じる。
# MONTH=<1〜12> で撮る月を替えられる（既定 6 = 夏。待つのは ingame/month_wait.py。MONTH_TIMEOUT 秒〔既定 900〕でならなければ失敗）。
# MONTH を指定すると、画像の名前の末尾に _m01 の形の札が付く（名前の summer は雪の無い温暖側、snow は降雪側で、月のことではない）。
# 昼と夜の 2 回起動し、それぞれ温暖側と降雪側（SNOW=1）の両方に敷いて撮る。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py の後）:
#   GAME_DIR=<検証用のフォルダ> PORT=47500 bash -o igncr ingame/valley_shots.sh [scene|combos|all]（既定 all）
# 画像は OUT（既定 work/1589/shots）の <台本>_<昼夜>_<温暖側は summer・降雪側は snow>_<場所>_z<倍率>.png。倍率は 3 が等倍、0 が 2 倍、4 が縮小。
# 環境変数 ZOOMS（既定 "3 0"）・TIMES（既定 "day night"）で絞れる。
PORT=${PORT:?PORT を指定する}
GAME_DIR=${GAME_DIR:?GAME_DIR に検証用のフォルダを指定する}
INGAME=$(cd "$(dirname "$0")" && pwd)
cd "$INGAME/.." || exit 1
WHAT=${1:-all}
source "$INGAME/nut_lib.sh"
month_env_check || exit 1
# MONTH は game.sh に渡さない（渡すと RUN のたびに早送りし、月が過ぎていれば翌年まで進む）
SHOT_MONTH=${MONTH:-6}; tag=""
[ -z "${MONTH:-}" ] || tag=$(printf '_m%02d' "$((10#$MONTH))")
unset MONTH
OUT=${OUT:-work/1589/shots}; mkdir -p "$OUT" work/1589
export PORT GAME_DIR EXTRA_PAKS="dist/ami_ropeway.pak=ami_ropeway.pak" GAME_ARGS="-screensize 3456x1944"
case "$WHAT" in scene|combos|all) ;; *) echo "[shots] 引数は scene・combos・all" >&2; exit 1 ;; esac
g() { bash -o igncr ingame/game.sh "$@"; }
wait_month() { python -X utf8 ingame/month_wait.py --port "$PORT" --month "$SHOT_MONTH" --timeout "${MONTH_TIMEOUT:-900}" "$@"; }
running=0
trap '[ "$running" = 1 ] && g STOP' EXIT

# 原点からの相対の位置。温暖側の原点は NUT の OX・OY、降雪側は x+512
declare -A SCENE=( [all]="16:8" [valley]="11:3" [fall]="11:-3" [village]="5:19" [pass]="30:0" [bridges]="12:13" [ropeway]="18:2" )
declare -A COMBOS=( [P]="8:4" [R]="27:5" [G]="7:29" [W]="27:29" [F]="48:5" )

run() {
  local what=$1 daytag=$2 nut ox=$3 oy=$4
  declare -n spots=$5
  nut=ingame/valley_$what.nut
  if [ "$daytag" = night ]; then export DAYNIGHT_LEVEL=4; else unset DAYNIGHT_LEVEL; fi
  running=1
  NUT=$nut g > "$OUT/$what-$daytag.log" 2>&1 || { echo "[shots] 起動か敷設に失敗: $OUT/$what-$daytag.log" >&2; return 1; }
  SNOW=1 NUT=$nut g RUN >> "$OUT/$what-$daytag.log" 2>&1
  # game.sh は敷けなくても終了コード 0 なので、返り値で確かめる（温暖と降雪の 2 回分）
  local ok='"result":"ok'; [ "$what" = combos ] && ok='置けなかった=0'
  [ "$(grep -c "$ok" "$OUT/$what-$daytag.log")" = 2 ] || { echo "[shots] 敷けなかった物がある: $OUT/$what-$daytag.log" >&2; return 1; }
  wait_month || return 1
  sleep 90
  local s zoom season dx spot x y
  for season in summer snow; do
    dx=0; [ "$season" = snow ] && dx=512
    for zoom in ${ZOOMS:-3 0}; do
      for s in "${!spots[@]}"; do
        IFS=: read x y <<< "${spots[$s]}"
        OUT=$OUT SPOTS="${what}_${daytag}_${season}_${s}_z$zoom$tag:$((ox + x + dx)):$((oy + y))" ZOOM=$zoom g CAPTURE
      done
    done
  done
  wait_month --check || return 1
  g STOP
  running=0
}

for t in ${TIMES:-day night}; do
  case "$WHAT" in scene|all) run scene "$t" 200 200 SCENE || exit 1 ;; esac
  case "$WHAT" in combos|all) run combos "$t" 100 60 COMBOS || exit 1 ;; esac
done
