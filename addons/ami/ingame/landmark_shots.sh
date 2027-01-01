#!/bin/bash
# 1 升の名所の建物を町並みに置いて、足す前と後を 1 回で撮る（#2273）。場面は ingame/landmark_scene.nut、起動・撮影・停止は game.sh。
# 使い方（アドオンのフォルダで。pak は python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=47300 bash ingame/landmark_shots.sh <名前[:向き]> [<名前[:向き]> …]
#   例: GAME_DIR=<検証用のフォルダ> PORT=47300 bash ingame/landmark_shots.sh ami_civic_fire_post_gable ami_civic_fire_post_side
#   名前は dat の name。向きは 0〜3（既定 0。通りの北側の物は 0 が道を向く）。1 回に置くのは 3 つまで
#   TOWN="名前[:向き] …"・VILLAGE="…" … 町家の通りと田園の里に置く物を別々に指定する（既定は引数の物。3 つまで）
#   DIRS="名前 …" … 向き 4 つの並びの物（既定は TOWN と VILLAGE の物）
#   PAK・EXTRA_PAKS … game.sh と同じ。pak に入れる前の見本は EXTRA_PAKS="work/x/sample.pak=zz_sample.pak" で足す
#   OUT … 出力先（既定 work/landmark/<最初の名前>）。撮った画面は OUT の下の段ごとのフォルダ、並べた画像は OUT の直下
#   PORT と PORT+1 の 2 つを使う（昼・雪と、夜のゲームを同時に流す）。GAME_DIR には書き込まない。終わるとき、起動したゲームは閉じる
# 出る画像: town.png・village.png（昼・雪・夜の前後）・dirs.png（向き 4 つ）・half.png（1/2）・bus.png（手前をバスが通る）
PORT=${PORT:?PORT を指定する（PORT+1 も使う）}
GAME_DIR=${GAME_DIR:?GAME_DIR に検証用のフォルダを指定する}
export GAME_DIR
SHOT_MONTH=${MONTH:-6}  # 撮る月。game.sh の RUN・CAPTURE に渡ると返り値に行が混ざるので、MONTH は外す
unset MONTH OX          # OX が残っていると、敷く所だけがずれる
cd "$(dirname "$0")/.." || exit 1
INGAME=ingame
fail() { echo "[landmark] $*" >&2; exit 1; }
source "$INGAME/mcp_client.sh" || exit 1  # MCP_CLIENT

# 引数の確かめ（名前が pak にあるかは、起動した後に check の段で見る）
for a in "$@" $TOWN $VILLAGE; do
  [[ $a =~ ^[A-Za-z0-9_-]+(:[0-3])?$ ]] || fail "名前[:向き 0〜3] の形でない: $a"
done
for a in $DIRS; do [[ $a =~ ^[A-Za-z0-9_-]+$ ]] || fail "DIRS は名前だけ: $a"; done
TOWN=${TOWN:-$*}; VILLAGE=${VILLAGE:-$*}
read -ra town <<< "$TOWN"; read -ra village <<< "$VILLAGE"
[ ${#town[@]} -ge 1 ] && [ ${#village[@]} -ge 1 ] || fail "置く物の名前を引数で渡す"
[ ${#town[@]} -le 3 ] && [ ${#village[@]} -le 3 ] || fail "町と田園に置くのは 3 つまで"
if [ -z "$DIRS" ]; then DIRS=$(for a in "${town[@]}" "${village[@]}"; do echo "${a%%:*}"; done | awk '!s[$0]++' | tr '\n' ' '); fi
read -ra dirs <<< "$DIRS"
[ ${#dirs[@]} -le 3 ] || fail "向きの並びは 3 つまで（DIRS で絞る）"

OUT=${OUT:-work/landmark/${town[0]%%:*}}
NUTS="$OUT/nut"
rm -rf "$NUTS"
mkdir -p "$NUTS" "$OUT/log" || exit 1

pairs() { local a s=""; for a in "$@"; do r=0; [[ $a == *:* ]] && r=${a##*:}; s+="[\"${a%%:*}\", $r], "; done; echo "[${s%, }]"; }
T=$(pairs "${town[@]}"); V=$(pairs "${village[@]}"); D=$(printf '"%s", ' "${dirs[@]}"); D="[${D%, }]"
for stage in check before after bus; do
  sed -e 's/\r$//' -e "s/^local STAGE = .*;/local STAGE = \"$stage\";/" -e "s/^local TOWN = .*;/local TOWN = $T;/" \
    -e "s/^local VILLAGE = .*;/local VILLAGE = $V;/" -e "s/^local DIRS = .*;/local DIRS = $D;/" "$INGAME/landmark_scene.nut" > "$NUTS/$stage.nut" || exit 1
  # nut の行の形が変わって置き換わらないと、空き地を撮って成功してしまう
  for line in "local STAGE = \"$stage\";" "local TOWN = $T;" "local VILLAGE = $V;" "local DIRS = $D;"; do
    grep -qxF "$line" "$NUTS/$stage.nut" || fail "landmark_scene.nut を置き換えられない: $line"
  done
done

# sq <ポート> <squirrel>: 流して返り値を出す（失敗は 1）
sq() { python -X utf8 "$MCP_CLIENT" --port "$1" --run-squirrel "$2" 2>&1 | python -X utf8 "$INGAME/mcp_result.py"; }
# run <ポート> <段> [SNOW]: 段の nut を流し、返り値が ok でなければ止まる
run() {
  local port=$1 stage=$2 snow=${3:-} r
  r=$(PORT=$port NUT="$NUTS/$stage.nut" SNOW=$snow bash -o igncr "$INGAME/game.sh" RUN 2>&1 | python -X utf8 "$INGAME/mcp_result.py") ||
    { echo "$r" >&2; return 1; }
  [ "$r" = ok ] || { echo "[landmark] $stage${snow:+（雪）}: $r" >&2; return 1; }
}
# cap <ポート> <フォルダ> <倍率> <場所 …>: 撮る。撮れなかった物があれば止まる
cap() {
  local port=$1 dir=$2 zoom=$3 s; shift 3
  PORT=$port OUT="$OUT/$dir" ZOOM=$zoom SPOTS="$*" bash -o igncr "$INGAME/game.sh" CAPTURE >> "$OUT/log/cap$port.log" 2>&1 ||
    { tail -n 5 "$OUT/log/cap$port.log" >&2; return 1; }
  for s in "$@"; do [ -s "$OUT/$dir/${s%%:*}.png" ] || { echo "[landmark] 撮れない: $dir/${s%%:*}.png（$OUT/log/cap$port.log）" >&2; return 1; }; done
}
# start <ポート>: 起動する（起動できなければ game.sh が閉じる）
start() {
  PORT=$1 GAME_ARGS="${GAME_ARGS:--screensize 1600x1000}" NUT= MONTH= SNOW= bash -o igncr "$INGAME/game.sh" > "$OUT/log/game$1.log" 2>&1 ||
    { cat "$OUT/log/game$1.log" >&2; return 1; }
}
stop() { PORT=$1 bash -o igncr "$INGAME/game.sh" STOP >> "$OUT/log/cap$1.log" 2>&1 || echo "[landmark] ポート $1 のゲームを閉じられない" >&2; }
june() { python -X utf8 "$INGAME/month_wait.py" --port "$1" --month "$SHOT_MONTH"; }
# 敷いた直後の建物は工事中の絵（5000 ticks）なので、消えるまで待つ
built() { sleep "${BUILD_WAIT:-8}"; }

TOWN_SPOT="town:106:303"; VILLAGE_SPOT="village:108:323"; DIRS_SPOT="dirs:106:334"
SNOW_SPOTS=("town:618:303" "village:620:323")

# 手前をバスが通る場面。置いた物の前（x=104 から）にバスが来た瞬間に、ほぼ止めて撮る
bus_shots() {
  local port=$1 i x r end
  run "$port" bus || return 1
  for ((i = 0; i < ${#town[@]}; i++)); do
    x=$((104 + i)); end=$((SECONDS + 180))
    while :; do
      r=$(sq "$port" "foreach (c in world.get_convoy_list()) if (c.get_pos().x == $x && c.get_pos().y == 304) { debug.set_game_speed(0); return \"hit\"; } return \"no\";") ||
        { echo "$r" >&2; return 1; }
      [ "$r" = hit ] && break
      [ "$SECONDS" -lt "$end" ] || { echo "[landmark] バスが x=$x に来ない" >&2; return 1; }
    done
    cap "$port" bus 3 "b$i:105:303" || return 1
    sq "$port" "debug.set_game_speed(1); return 1;" > /dev/null || return 1
  done
}

day() {
  june "$PORT" || return 1
  run "$PORT" before && run "$PORT" before 1 || return 1
  built
  cap "$PORT" day_before 3 "$TOWN_SPOT" "$VILLAGE_SPOT" || return 1
  cap "$PORT" snow_before 3 "${SNOW_SPOTS[@]}" || return 1
  run "$PORT" after && run "$PORT" after 1 || return 1
  built
  cap "$PORT" day_after 3 "$TOWN_SPOT" "$VILLAGE_SPOT" "$DIRS_SPOT" || return 1
  cap "$PORT" snow_after 3 "${SNOW_SPOTS[@]}" "dirs:618:334" || return 1
  cap "$PORT" half 6 "$TOWN_SPOT" "$VILLAGE_SPOT" "$DIRS_SPOT" || return 1
  bus_shots "$PORT"
}
# 起動の途中の中断は覚えておき、起動した後に閉じてから抜ける。night は { } のままにする（( ) にすると kill が本体に届かない）
night() {
  port=$((PORT + 1))
  export DAYNIGHT_LEVEL=4
  cancel=
  trap 'cancel=1' INT TERM
  start "$port" || { [ -n "$cancel" ] && stop "$port"; exit 1; }
  trap 'stop $port' EXIT
  trap 'exit 130' INT TERM
  [ -z "$cancel" ] || exit 130
  june "$port" && run "$port" before || exit 1
  built
  cap "$port" night_before 3 "$TOWN_SPOT" "$VILLAGE_SPOT" || exit 1
  run "$port" after || exit 1
  built
  cap "$port" night_after 3 "$TOWN_SPOT" "$VILLAGE_SPOT" "$DIRS_SPOT"
}

night_pid=
finish() { [ -n "$night_pid" ] && kill "$night_pid" 2> /dev/null && wait "$night_pid"; stop "$PORT"; }
cancel=
trap 'cancel=1' INT TERM
start "$PORT" || { [ -n "$cancel" ] && stop "$PORT"; exit 1; }
trap finish EXIT
trap 'exit 130' INT TERM
[ -z "$cancel" ] || exit 130
run "$PORT" check || exit 1  # 名前の間違いは、夜のゲームを起こす前に止める
# 前に撮った画面を消す（名前を間違えた回では、前の画面を残す）
rm -rf "$OUT"/{day,snow,night}_{before,after} "$OUT/half" "$OUT/bus" "$OUT"/{town,village,dirs,half,bus}.png
rm -f "$OUT"/log/cap*.log
night > "$OUT/log/night.log" 2>&1 &
night_pid=$!
day || exit 1
wait "$night_pid" || { night_pid=; cat "$OUT/log/night.log" >&2; exit 1; }
night_pid=
python -X utf8 "$INGAME/landmark_compose.py" "$OUT" || exit 1
echo "[landmark] done: $OUT"
