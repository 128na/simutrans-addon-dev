#!/bin/bash
# 物を数えて保存する共通部分（#1107）。game_lib.sh と nut_lib.sh を source した後に source する。
#   count_objects <ポート> <出力>   … ingame/count_objects.nut を行 0〜511 に分けて流し、返り値を 1 行ずつ書く。失敗なら 1
#   save_map <ポート> <写し> <出力> … 開いている地図を保存して <出力> へ写す。失敗なら 1
_CL_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# _cl_run <ポート>: 標準入力の squirrel を流して返り値を出す
_cl_run() {
  MCP_CLIENT="$MCP_CLIENT" python -X utf8 "$_CL_DIR/mcp_run.py" --port "$1" --timeout 300 \
    | python -X utf8 -c "import json,sys; print(json.load(sys.stdin).get('result'))"
}

count_objects() {
  local port=$1 out=$2 y result
  : > "$out" || return 1
  for y in 0 64 128 192 256 320 384 448; do
    result=$(nut_script "$_CL_DIR/count_objects.nut" "s/^local Y0 = .*/local Y0 = $y;/" | _cl_run "$port") || return 1
    [ "${result#ok;}" != "$result" ] || { echo "[count] 数えられなかった（y=$y）: ${result:0:300}" >&2; return 1; }
    echo "${result#ok;}" >> "$out"
  done
}

save_map() {
  local port=$1 work=$2 out=$3 result
  result=$(echo 'local e = world.save_game("save_compare"); return e == null ? "saved" : e;' | _cl_run "$port") || return 1
  [ "$result" = saved ] || { echo "[count] 保存できなかった: $result" >&2; return 1; }
  cp "$work/save/save_compare.sve" "$out"
}
