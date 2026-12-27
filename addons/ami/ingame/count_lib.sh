#!/bin/bash
# 物を数えて保存する共通部分（#1107）。game_lib.sh と nut_lib.sh を source した後に source する。
#   count_objects <ポート> <出力> [<東西> <南北>] … ingame/count_objects.nut を行を分けて流し、返り値を 1 行ずつ書く。失敗なら 1。
#       範囲の既定は 200×512（beta_check.sh の地図）。0 は地図の端まで（1024 四方は約 5 分）。行は 32 ずつ数えるので、南北は 32 の倍数か 0 を渡す
#   save_map <ポート> <写し> <出力> … 開いている地図を保存して <出力> へ写す。失敗なら 1
#   ami_totals <出力>                … AMI の物を名前ごとに出す
# 直に流すと、開いているゲームの地図全体を数えて AMI の物の数を出す（時間は地図の大きさによる）（アドオンのディレクトリで）:
#   PORT=47200 bash ingame/count_lib.sh [<全部の数の出力先。既定 work/count/<PORT>.txt>]
# 1024 四方の地図は約 5 分かかる。踏切と送電線の電線は名前を script から読めず ami_ で出ないので、この数に入らない（車庫の中の編成も含め、車両は入る）（踏切は検証マップの 518 物のうち 57 物）。
_CL_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# _cl_run <ポート>: 標準入力の squirrel を流して返り値を出す
_cl_run() {
  MCP_CLIENT="$MCP_CLIENT" python -X utf8 "$_CL_DIR/mcp_run.py" --port "$1" --timeout 300 \
    | python -X utf8 -c "import json,sys; print(json.load(sys.stdin).get('result'))"
}

count_objects() {
  local port=$1 out=$2 xmax=${3:-200} ymax=${4:-512} y=0 size= result
  : > "$out" || return 1
  while [ -z "$size" ] || [ "$y" -lt "$size" ]; do  # 数える南北の大きさ。0 なら返り値の 2 番目の欄（地図の大きさ）
    result=$(nut_script "$_CL_DIR/count_objects.nut" "s/^local Y0 = .*/local Y0 = $y;/" "s/^local XMAX = .*/local XMAX = $xmax;/" | _cl_run "$port") || return 1
    [ "${result#ok;}" != "$result" ] || { echo "[count] 数えられなかった（y=$y）: ${result:0:300}" >&2; return 1; }
    result=${result#ok;}
    size=${result%%;*}
    case $size in "" | *[!0-9]*) echo "[count] 地図の大きさが読めない（y=$y）: ${result:0:300}" >&2; return 1 ;; esac
    echo "${result#*;}" >> "$out"
    [ "$ymax" -eq 0 ] || [ "$size" -le "$ymax" ] || size=$ymax
    y=$((y + 32))
  done
}

# ami_totals <count_objects の出力>: AMI の物を名前ごとに（同じ名前は種類をまたいで足す）出し、最後に合計を出す。1 つも無ければ合計 0
ami_totals() {
  python -X utf8 -c "
import collections, sys
n = collections.Counter()
for item in open(sys.argv[1], encoding='utf8').read().replace(chr(13), '').replace(chr(10), '').split(';'):
    if '=' in item:
        key, value = item.rsplit('=', 1)
        name = key.partition(':')[2]
        if name.startswith('ami_'):
            n[name] += int(value)
for name, v in sorted(n.items()):
    print(f'{name} {v}')
print(f'AMI の物 合計 {sum(n.values())}（{len(n)} 種類の名前）')
" "$1"
}

save_map() {
  local port=$1 work=$2 out=$3 result
  result=$(echo 'local e = world.save_game("save_compare"); return e == null ? "saved" : e;' | _cl_run "$port") || return 1
  [ "$result" = saved ] || { echo "[count] 保存できなかった: $result" >&2; return 1; }
  cp "$work/save/save_compare.sve" "$out"
}

if [ "${BASH_SOURCE[0]}" = "$0" ]; then
  PORT=${PORT:?PORT を指定する（地図を開いているゲームの MCP のポート）}
  source "$_CL_DIR/game_lib.sh"  # MCP_CLIENT
  source "$_CL_DIR/nut_lib.sh"
  OUT=${1:-work/count/$PORT.txt}
  mkdir -p "$(dirname "$OUT")" || exit 1
  count_objects "$PORT" "$OUT" 0 0 || exit 1
  ami_totals "$OUT"
fi
