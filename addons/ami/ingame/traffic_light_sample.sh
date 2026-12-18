#!/bin/bash
# AMI の道路の信号機の見本（#824）を、ゲームで状態ごとに撮る。
# 前提: blender/refine/traffic_light_sample.py でシートを描き、blender/refine/traffic_light_pak.py <様式> で work/traffic_light/<様式>/ に pak を作り、
#       python -X utf8 pack/build.py で dist/ami.pak を作ってある（一般道路 ami_road_general を使う）。
# 使い方（アドオンのディレクトリで。出力をパイプにつながない）:
#   STYLE=jp_side GAME_DIR=<検証用のフォルダ> PORT=47400 OUT=<出力のフォルダ> bash -o igncr ingame/traffic_light_sample.sh > <ログ> 2>&1
# 手順: ゲームを起動して traffic_light_sample.nut を敷き、信号の状態を world.get_time().ticks と一緒に読みながら、
#       状態 1（東西が青）・0（南北が青）の間に温暖側・降雪側の直線・十字・T字を、状態 2・3（黄）の間に十字を撮る（撮る前後の状態も記録する）。
#       ゲームは最後に閉じる。出力: <OUT>/<名前>.png と <OUT>/states.log。
PORT=${PORT:?PORT を指定する}
OUT=${OUT:?OUT を指定する}
GAME_DIR=${GAME_DIR:?GAME_DIR を指定する}
STYLE=${STYLE:-v1}  # v1（縦配置の前の見本）・jp_side・jp_arm（blender/refine/traffic_light_pak.py と同じ。work/traffic_light/<STYLE>/ の pak を入れる）
HERE=$(cd "$(dirname "$0")/.." && pwd)
cd "$HERE" || exit 1
mkdir -p "$OUT"
PROBE="$OUT/probe.nut"
# 温暖側 (20,24) の十字 C の位置 (26,37) の信号の状態を読む
cat > "$PROBE" <<'EOF'
local t = world.get_time();
local a = square_x(26, 37).get_ground_tile().find_object(mo_roadsign);
return "ticks=" + t.ticks + " state=" + (a == null ? -1 : a.get_state());
EOF
EXTRA_PAKS="$HERE/work/traffic_light/$STYLE/ami_traffic_light_sample.pak" PORT=$PORT GAME_DIR=$GAME_DIR NUT=ingame/traffic_light_sample.nut \
  timeout 300 bash -o igncr ingame/game.sh > "$OUT/lay.log" 2>&1
tail -c 800 "$OUT/lay.log"
[ -z "${ONLY:-}" ] && : > "$OUT/states.log"  # ONLY（main・t_g3・t_g2・s_g3・s_g2）を渡すと、その分だけを撮り直す（ログは足す）
case "${ONLY:-}" in ""|main|t_g3|t_g2|s_g3|s_g2) ;; *) echo "ONLY は main・t_g3・t_g2・s_g3・s_g2 のどれか（main = g0・g1 の 6 か所）" >&2; exit 2 ;; esac
want() { [ -z "${ONLY:-}" ] || [ "$ONLY" = "$1" ]; }

state_now() {
  PORT=$PORT NUT=$PROBE timeout 30 bash -o igncr ingame/game.sh RUN > "$OUT/p.out" 2>&1
  grep -o 'state=[-0-9]*' "$OUT/p.out" | head -1 | cut -d= -f2
}

# 状態 target になるまで読み、その間に spots を撮る。撮った後の状態が target でなければ（撮っている間に切り替わった）、撮り直す（最大 20 回）
shoot_state() {
  local target=$1 tag=$2 spots=$3 i st n after
  for n in $(seq 1 20); do
    for i in $(seq 1 120); do
      st=$(state_now)
      [ "$st" = "$target" ] && break
      sleep 0.2
    done
    if [ "$st" != "$target" ]; then
      echo "target=$target tag=$tag 状態が来なかった" >> "$OUT/states.log"
      return 1
    fi
    PORT=$PORT OUT=$OUT ZOOM=3 WAIT=${WAIT:-0.3} SPOTS="$spots" timeout 60 bash -o igncr ingame/game.sh CAPTURE >> "$OUT/states.log" 2>&1
    after=$(state_now)
    echo "target=$target tag=$tag try=$n before=$st after=$after spots=[$spots]" >> "$OUT/states.log"
    [ "$after" = "$target" ] && return 0
  done
  echo "target=$target tag=$tag 撮り終えるまで状態が変わらない回が無かった" >> "$OUT/states.log"
  return 1
}

# 区画（温暖側は原点 (20,24)、降雪側は (532,24) からの相対 + 原点）: 直線 A (22,27)、十字 C (26,37)、角 北東 (46,26)（敷くのは B・D・南西も。パネルに使う 3 つだけ撮る）。降雪側は x に 512 を足す
spots_for() {
  local tag=$1 p dx s=""
  for c in "t:0" "s:512"; do
    p=${c%%:*}; dx=${c##*:}
    s+="${p}_${tag}_A:$((22+dx)):27 ${p}_${tag}_C:$((26+dx)):37 ${p}_${tag}_NE:$((46+dx)):26 "
  done
  echo "$s"
}
# 状態 1（東西が青。絵の組 g0）と 0（南北が青。組 g1）
want main && ! shoot_state 1 g0 "$(spots_for g0)" && FAIL=1
want main && ! shoot_state 0 g1 "$(spots_for g1)" && FAIL=1
# 黄（状態 2 = 南北が黄で絵の組 g3、状態 3 = 東西が黄で組 g2）は 2 秒しか無いので、十字だけを 1 区画ずつ
want t_g3 && ! shoot_state 2 g3 "t_g3_C:26:37" && FAIL=1
want t_g2 && ! shoot_state 3 g2 "t_g2_C:26:37" && FAIL=1
want s_g3 && ! shoot_state 2 g3 "s_g3_C:538:37" && FAIL=1
want s_g2 && ! shoot_state 3 g2 "s_g2_C:538:37" && FAIL=1
PORT=$PORT timeout 60 bash -o igncr ingame/game.sh STOP > "$OUT/stop.log" 2>&1
echo done >> "$OUT/states.log"
[ "${FAIL:-0}" = 1 ] && { echo "撮り直しても状態がずれた回がある（$OUT/states.log）" >&2; exit 1; }
exit 0
