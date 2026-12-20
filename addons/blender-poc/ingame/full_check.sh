#!/bin/bash
# 全方位の表示確認: ingame/full.nut のレイアウトを敷き、way ごとに 5 か所を撮って work/full/<way>.png に横に並べる。
# 使い方（アドオンのディレクトリで、ゲームを -mcp-port <ポート> で起動しておく。雪は -load flat_snow で起動して OUT=work/full_snow）:
#   PORT=<ポート> bash ingame/full_check.sh
# 並べた画像を目で見る（絵の欠け・縦線・段・すき間・基盤の突き抜け）。見る観点は ACCEPTANCE.md の「全方位の表示確認」。
: "${MCP_CLIENT:?MCP_CLIENT に mcp_client.py の場所を渡す（OTRP の fork の .agents/skills/simutrans-mcp-gui-debug/scripts/）}"
M="python $MCP_CLIENT --port ${PORT:?PORT に MCP のポートを指定する}"
B=${BLENDER:-${SHEET_BLENDER:-blender}}
command -v "$B" > /dev/null 2>&1 || { echo "Blender が見つからない: $B（環境変数 SHEET_BLENDER に blender.exe の場所を渡す）" >&2; exit 1; }
OUT=${OUT:-work/full}
# OY で並べ始める行を変えられる（既定 130。保存データの空いている所に合わせる）
OY=${OY:-130}
mkdir -p "$OUT/shots"
# WAYS で敷く way を選べる（空白区切り。既定は線路の 11 アドオン）。例: WAYS="bpoc_road bpoc_expressway" PORT=<ポート> bash ingame/full_check.sh
WAYS=${WAYS:-"bpoc_track bpoc_track_old bpoc_track_trial bpoc_track_wall_single bpoc_track_wall_back bpoc_track_wall_center bpoc_track_wall_front bpoc_track_elev_single bpoc_track_elev_back bpoc_track_elev_center bpoc_track_elev_front"}
# full.nut の WAYS の行（3 行）を、選んだ way の並びに差し替えて流す
LIST=$(printf '"%s", ' $WAYS)
NUT="local WAYS = [${LIST%, }];
$(sed -e '/^local WAYS = \[/,/\];$/d' -e "s/130 + (i \/ 4)/$OY + (i \/ 4)/" ingame/full.nut)"
$M --run-squirrel "$NUT" | head -c 2000; echo
i=0
for w in $WAYS; do
  ox=$((5 + (i % 4) * 22)); oy=$((OY + (i / 4) * 14)); i=$((i + 1))
  files=""
  for spot in A:2:1 B:3:7 C:10:2 D:11:7 E:17:7; do
    IFS=: read k x y <<< "$spot"
    $M --run-squirrel "gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d($((ox + x)),$((oy + y)),0)); return 1;" >/dev/null 2>&1
    sleep 1
    $M --capture "$OUT/shots/${w}_$k.png" >/dev/null 2>&1
    files="$files $OUT/shots/${w}_$k.png"
  done
  "$B" -b --factory-startup --python ../../tools/blender/hcat.py -- "$OUT/$w.png" $files >/dev/null 2>&1
  echo "[full] $OUT/$w.png"
done
