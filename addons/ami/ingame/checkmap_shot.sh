#!/bin/bash
# 検証マップ（ingame/checkmap.sh の保存データ）の指定した物・区画を撮る。閉じた踏切も同じ入り口（#1346）。撮る場所の決まりは ingame/checkmap_shot.py。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ を作っておく。検証マップは checkmap.sh で作る）:
#   GAME_DIR=<検証用のフォルダ> PORT=47200 VERSION=v1.12 bash ingame/checkmap_shot.sh station viaduct 'ami_crossing_*sidewalk*'
#   GAME_DIR=… PORT=… VERSION=v1.12 TIMES="day night" ZOOMS="1 2" SEASONS="summer snow" bash ingame/checkmap_shot.sh 空港
#   GAME_DIR=… PORT=… bash ingame/checkmap_shot.sh --closed "local sidewalk" ["ballast concrete"]   … 閉じた踏切（道路の種類、線路の種類）
# 季節の絵は MONTH=<1〜12>（1 = 1 月）: 撮る前にその月まで早送りする（ingame/month_wait.py。MONTH_TIMEOUT 秒。既定 900）。
# ファイル名の末尾に _m04 の形の札が付く。指定しなければ月は進めない（検証マップは 1 月）。SEASONS の summer は「雪の無い側」で、月ではない。
# 検証マップが 2 枚以上に分かれる版は、撮る物がある地図ごとにゲームを起動し直す（#1573）。
# MAPDIR（検証マップの出力先。既定 work/checkmap/$VERSION）・OUT（画像の出力先。既定 work/checkmap_shot/$VERSION）。
# 指定の一覧は python -X utf8 ingame/checkmap_shot.py --index <MAPDIR>/index.tsv --list。GAME_DIR には書き込まない（ゲームは work/ の写しで起動して閉じる）。
# 閉じた踏切は、検証マップでなく ingame/crossing_sample.sh の見本に列車を走らせて撮る（検証マップに列車は無い）。
# 道路の種類は local general trunk expressway sidewalk、線路の種類は ballast concrete ladder slab wood。出力は OUT/closed/（流すたびに前の *_closed.png は消す）。
# --closed は MONTH を付けると止まる。TIMES・ZOOMS・SEASONS を見ない（等倍・温暖と降雪の両方を撮る。夜は DAYNIGHT_LEVEL=4 を付ける）。
# 撮る枚数が MAX_SHOTS（既定 150）を超える指定は、撮る前に止まる。
PORT=${PORT:?PORT を指定する}
INGAME=$(cd "$(dirname "$0")" && pwd)
cd "$INGAME/.." || exit 1
[ $# -gt 0 ] || { echo "[checkmap_shot] 撮る指定が要る（冒頭の使い方）"; exit 1; }

source "$INGAME/nut_lib.sh"
month_env_check || exit 1
MONTH_ARGS=${MONTH:+--month $MONTH --month-timeout ${MONTH_TIMEOUT:-900}}

if [ "$1" = --closed ]; then
  [ -z "${MONTH:-}" ] || { echo "[checkmap_shot] --closed は MONTH を使えない"; exit 1; }
  roads=${2:?道路の種類を指定する（local general trunk expressway sidewalk）}
  tracks=${3:-ballast}
  for w in $roads; do case $w in local | general | trunk | expressway | sidewalk) ;; *) echo "[checkmap_shot] 知らない道路の種類: $w"; exit 1 ;; esac; done
  for w in $tracks; do case $w in ballast | concrete | ladder | slab | wood) ;; *) echo "[checkmap_shot] 知らない線路の種類: $w"; exit 1 ;; esac; done
  IGN=(); bash -o igncr -c : 2> /dev/null && IGN=(-o igncr)  # igncr は Windows の bash だけにある
  quote() { local w out=; for w in $1; do case $w in sidewalk) w=ami_sidewalk_road ;; *) w=$2$w ;; esac; out="$out${out:+, }\"$w\""; done; echo "$out"; }
  OUT=${OUT:-work/checkmap_shot/${VERSION:-closed}}/closed
  export PORT OUT
  export ROADS_NUT="$(quote "$roads" ami_road_)" TRACKS_NUT="$(quote "$tracks" ami_rail_)"
  mkdir -p "$OUT"
  trap 'STOP=1 bash "${IGN[@]}" ingame/crossing_sample.sh > /dev/null' EXIT
  trap 'exit 130' INT TERM
  if ! bash "${IGN[@]}" ingame/crossing_sample.sh > "$OUT/launch.log" 2>&1; then
    # ポートで別のゲームが開いていたときは、それを閉じない
    grep -q '既にゲームが動いている' "$OUT/launch.log" && trap - EXIT
    cat "$OUT/launch.log"; exit 1
  fi
  rm -f "$OUT"/*_closed.png  # 残っていると crossing_sample.sh が「撮った物」として飛ばし、前の組の絵が残る
  grep -q '"result":"ok' "$OUT/launch.log" || { echo "[checkmap_shot] 踏切が期待どおりに敷けていない"; cut -c1-600 "$OUT/launch.log"; exit 1; }
  TRAIN=1 bash "${IGN[@]}" ingame/crossing_sample.sh || exit 1
  CAPTURE=closed bash "${IGN[@]}" ingame/crossing_sample.sh
  exit $?
fi

VERSION=${VERSION:?VERSION を指定する（例 v1.12）}
MAPDIR=${MAPDIR:-work/checkmap/$VERSION}
OUT=${OUT:-work/checkmap_shot/$VERSION}
NAME="ami_checkmap_${VERSION//./_}"
[ -f "$MAPDIR/$NAME.sve" ] && [ -f "$MAPDIR/index.tsv" ] || { echo "[checkmap_shot] $MAPDIR に $NAME.sve と index.tsv が無い（ingame/checkmap.sh で作る）"; exit 1; }
PAKS=${PAKS:-$(ls dist/ami_*.pak)}
[ -n "$PAKS" ] || { echo "[checkmap_shot] dist/ に pak が無い"; exit 1; }
# 場所の指定が当たるかを、ゲームを起動する前に確かめる
planned=$(python -X utf8 ingame/checkmap_shot.py --index "$MAPDIR/index.tsv" --plan --out "$OUT" --seasons "${SEASONS:-summer snow}" --zooms "${ZOOMS:-1}" $MONTH_ARGS "$@") || exit 1
n=$(echo "$planned" | sed -n 's/.*\[checkmap_shot\] \([0-9]*\) 枚.*/\1/p')
[ "${n:-0}" -le "${MAX_SHOTS:-150}" ] || { echo "[checkmap_shot] $n 枚は多すぎる（指定を絞るか MAX_SHOTS を上げる）"; exit 1; }
maps=$(echo "$planned" | tr -d '\r' | sed -n 's/.*\[checkmap_shot\] 地図 \([0-9 ]*\)$/\1/p')
[ -n "$maps" ] || { echo "[checkmap_shot] 撮る地図が分からない"; exit 1; }
save_of() { if [ "$1" = 1 ]; then echo "$NAME"; else echo "${NAME}_map$1"; fi; }
for k in $maps; do [ -f "$MAPDIR/$(save_of "$k").sve" ] || { echo "[checkmap_shot] $MAPDIR に $(save_of "$k").sve が無い"; exit 1; }; done
source "$INGAME/game_lib.sh"
GAME_TAG=checkmap_shot
COPY_DIRS="${COPY_DIRS:-config font themes text script music pak128}"
GAME_ARGS="${GAME_ARGS:--screensize 1280x800}"
WORK="work/checkmap_shot_game/$PORT"
trap game_cleanup EXIT
trap 'exit 130' INT TERM
mkdir -p "$OUT"
code=0
for t in ${TIMES:-day}; do
  night=
  case $t in day) unset DAYNIGHT_LEVEL ;; night) DAYNIGHT_LEVEL=4; night=--night ;; *) echo "[checkmap_shot] TIMES は day night"; exit 1 ;; esac
  for k in $maps; do
    SAVE=$(save_of "$k")
    SAVE_FILE="$MAPDIR/$SAVE.sve"
    game_start $PAKS || exit 1
    sleep 3
    python -X utf8 ingame/checkmap_shot.py --index "$MAPDIR/index.tsv" --port "$PORT" --out "$OUT" $night --map "$k" \
      --seasons "${SEASONS:-summer snow}" --zooms "${ZOOMS:-1}" $MONTH_ARGS "$@" || code=1
    game_stop || code=1
  done
done
echo "[checkmap_shot] 出力: $OUT"
exit $code
