#!/bin/bash
# 原点が 1 つの見本（狭軌・リニア・跨座式モノレール・斜張橋）を敷いて撮る共通のスクリプト（#373）。narrow.sh・maglev.sh・monorail.sh・stayed.sh が呼ぶ。
# 引数は narrow・maglev・monorail・stayed のどれか（ingame/<引数>.nut を流す。写しは work/<引数>_game/<PORT>/、撮る先の既定は work/<引数>/shots）。
# 撮る所（見本の区画の原点からのずれ）は sample_spots.sh の NARROW_SPOTS・MAGLEV_SPOTS・MONORAIL_SPOTS・STAYED_SPOTS（sample_parallel.sh と共通）。
# 環境変数（PORT・GAME_DIR・EXTRA_PAKS・SNOW・CAPTURE・OUT・ONLY・ZOOM・STOP・PAK）の使い方は、呼ぶ側のスクリプトの先頭の注記。
KIND=${1:-}
case $KIND in
  narrow | maglev | monorail | stayed) ;;
  *) echo "waytype_sample.sh の引数は narrow・maglev・monorail・stayed: $KIND" >&2; exit 1 ;;
esac
PORT=${PORT:?PORT を指定する}
source "$(dirname "$0")/nut_lib.sh"
source "$(dirname "$0")/game_lib.sh"   # 起動・停止・MCP のコマンド M（#243）
WORK="work/${KIND}_game/$PORT"
OX=20; OY=20
[ "$SNOW" = 1 ] && OX=$((OX + 512))
NUT_SED="s/^local OX = 20;/local OX = $OX;/"
grep -q '^local OX = 20;' "$(dirname "$0")/$KIND.nut" || { echo "$KIND.nut に行頭の「local OX = 20;」が無く、原点を置き換えられない" >&2; exit 1; }
PRE=""; [ "$SNOW" = 1 ] && PRE="snow_"
source "$(dirname "$0")/sample_spots.sh"
case $KIND in
  narrow) LIST=$NARROW_SPOTS ;;
  maglev) LIST=$MAGLEV_SPOTS ;;
  monorail) LIST=$MONORAIL_SPOTS ;;
  stayed) LIST=$STAYED_SPOTS ;;
esac

if [ "$STOP" = 1 ]; then game_stop; echo "[$KIND] stopped"; exit 0; fi

run_nut() { $M --run-squirrel "$(sed -e "$NUT_SED" -e 's/^[[:space:]]*//' -e '/^\/\//d' -e '/^$/d' "ingame/$KIND.nut" | guard_nut)" --timeout 300; }

if [ "$SNOW" = 1 ] && [ "$CAPTURE" != 1 ]; then run_nut; exit 0; fi

# jump <ずれ x> <ずれ y> <ズーム>
jump() { $M --run-squirrel "$(jump_nut $((OX + $1)) $((OY + $2)) "$3")" > /dev/null 2>&1; }

if [ "$CAPTURE" = 1 ]; then
  OUT=${OUT:-work/$KIND/shots}
  mkdir -p "$OUT"
  for spot in $LIST; do
    IFS=: read -r name dx dy <<< "$spot"
    if [ -z "$ONLY" ] || [[ " $ONLY " == *" $name "* ]]; then
      jump "$dx" "$dy" "${ZOOM:-3}"
      sleep 1
      $M --capture "$OUT/${PRE}$name.png" > /dev/null 2>&1 && echo "[capture] $OUT/${PRE}$name.png"
    fi
  done
  exit 0
fi

PAK=${PAK:-dist/ami.pak}

GAME_TAG=$KIND
game_start "$PAK=ami.pak" $EXTRA_PAKS || exit 1
run_nut
IFS=: read -r name dx dy <<< "${LIST%% *}"  # 起動した後は、撮る所の 1 つ目を見せる
jump "$dx" "$dy" 3
