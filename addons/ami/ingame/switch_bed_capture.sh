#!/bin/bash
# 分岐の絵 1・2 の道床の見本（ingame/switch_bed_sample.nut を NUT=... ingame/ex_check.sh で敷いたゲーム）を撮る（#676）。区画ごとに 10 か所（T字 8・十字 2）へ移って撮り、OUT に置く。
# 使い方（アドオンのディレクトリで、ゲームを開いたまま）: PORT=47320 OUT=work/676/after bash ingame/switch_bed_capture.sh
#   BLOCKS で撮る区画の番号（nut の WAYS の順、0 から）を絞れる。既定は 0
# 画像の名前: <気候>_<区画の番号>_<0〜9>.png。0〜7 は nse・nsw・new・sew の絵 1・絵 2 の順、8・9 は十字の絵 1・2。区画の原点は (OX, OY + 番号 * SPACING)、降雪は x + 512
source "$(dirname "$0")/mcp_client.sh"
M="python $MCP_CLIENT --port ${PORT:?PORT を指定する}"
OUT=${OUT:-work/switch_bed/capture}
ZOOM=${ZOOM:-3}
OX=150; OY=20; SPACING=20
BLOCKS=${BLOCKS:-0}
mkdir -p "$OUT"
for season in temperate:0 snow:512; do
  IFS=: read s dx <<< "$season"
  for b in $BLOCKS; do
    for i in 0 1 2 3 4 5 6 7 8 9; do
      x=$((OX + dx + 4 + 8 * i)); y=$((OY + b * SPACING + 4))
      $M --run-squirrel "gui.close_all_windows(); gui.set_zoom($ZOOM); gui.jump(coord3d($x, $y, square_x($x, $y).get_ground_tile().z)); return 1;" > /dev/null 2>&1
      sleep 1
      $M --capture "$OUT/${s}_${b}_${i}.png" > /dev/null 2>&1 && echo "[capture] $OUT/${s}_${b}_${i}.png"
    done
  done
done
