#!/bin/sh
# 等倍で見本の各部分を撮り、タイル一覧を書き出して tools/blender/ingame_diff.py で比べる。
# 使い方（アドオンのディレクトリで、ゲームを -mcp-port <ポート> で起動しておく）: PORT=<ポート> sh ingame/capture_check.sh
: "${PORT:?PORT に MCP のポートを指定する}"
: "${MCP_CLIENT:?MCP_CLIENT に mcp_client.py の場所を渡す（OTRP の fork の .agents/skills/simutrans-mcp-gui-debug/scripts/）}"
M=$MCP_CLIENT
B=${BLENDER:-${SHEET_BLENDER:-blender}}
command -v "$B" > /dev/null 2>&1 || { echo "Blender が見つからない: $B（環境変数 SHEET_BLENDER に blender.exe の場所を渡す）" >&2; exit 1; }
mkdir -p work/check
# 見本の左上 x0（ingame/all_dirs.nut と同じ）、y0=20
for spec in ${SPECS:-track:bpoc_track:20 track_old:bpoc_track_old:46 road:bpoc_road:72 expressway:bpoc_expressway:98}; do
  sheet=${spec%%:*}; rest=${spec#*:}; way=${rest%%:*}; x0=${rest#*:}
  case $sheet in track*) WT=wt_rail;; *) WT=wt_road;; esac
  # 見る場所（見本の中の位置）: 行き止まりと直線 / 輪 / 箱と十字 / 斜め2系統 / 坂
  for area in ${AREAS:-ends:3:2 loop:2:8 box:11:9 dg1:10:2 dg2:16:2 slope:20:9}; do
    an=${area%%:*}; r=${area#*:}; ax=$((x0 + ${r%%:*})); ay=$((20 + ${r#*:}))
    python "$M" --port "$PORT" --run-squirrel "gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d($ax,$ay,0)); return 1" >/dev/null 2>&1
    sleep 2
    python "$M" --port "$PORT" --capture "work/check/${sheet}_$an.png" >/dev/null 2>&1
    python "$M" --port "$PORT" --run-squirrel "local s=\"\"; for(local y=$ay-5;y<=$ay+5;y++) for(local x=$ax-5;x<=$ax+5;x++){ local t=square_x(x,y).get_ground_tile(); local w=t.get_way($WT); if(w!=null && w.get_desc().get_name()==\"$way\") s+=x+\" \"+y+\" \"+t.z+\" \"+t.get_slope()+\" \"+w.get_dirs()+\"\n\"; } return s" 2>/dev/null \
      | python -c "import sys,json; print(json.loads(sys.stdin.read())['result'], end='')" > "work/check/${sheet}_$an.txt"
    "$B" -b --factory-startup --python-exit-code 1 --python ../../tools/blender/ingame_diff.py -- "work/check/${sheet}_$an.png" "$sheet" "work/check/${sheet}_$an.txt" "work/check/${sheet}_${an}_diff.png" "$ax,$ay" > "work/check/${sheet}_${an}_diff.log" 2>&1 || fail=1
    grep -E "^\[|Error|Traceback" "work/check/${sheet}_${an}_diff.log" | sed "s/^/$sheet $an /"
  done
done
exit ${fail:-0}  # 比べられなかった所があれば 0 以外（#573）
