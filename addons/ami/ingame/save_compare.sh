#!/bin/bash
# 前の版の pak で敷いた保存データを新しい版の pak で開き、物の数が変わらないかを確かめる（#1107。版を配る前）。
# 使い方（アドオンのディレクトリで。pak は配る zip を展開した物）:
#   GAME_DIR=<検証用のフォルダ> PORT=47200 OLD_PAKS="<前の版の pak>..." NEW_PAKS="<新しい版の pak>..." bash ingame/save_compare.sh
# 1. ingame/beta_check.sh に OLD_PAKS を渡して全部の物を敷き、物を数えて保存する
# 2. 同じポートで NEW_PAKS だけを入れた写しを起動して保存データを開き、もう一度数える
# 3. ingame/save_compare.py で物の名前ごとに比べる。一致すれば 0、違えば無くなった・増えた物の名前を出して 1
# 敷く物の一覧は OLD_DAT_DIR（既定 src）の dat のうち OLD_PAKS に入る物。前の版の後に物が増えていたら、
#   git archive <前のタグ> src | tar -x -C work/old_dat   （アドオンのディレクトリで。出力先は先に作る）
# で前の版の dat を出して OLD_DAT_DIR=work/old_dat/src を渡す。
# 旧描画位置の pak（ami_rail_old）は新の pak と混ぜず、別の回にする（beta_check.sh と同じ）。
# 出力は work/save_compare/<PORT>/（before.txt・after.txt・map.sve・lay.log・load.log）。GAME_DIR には書き込まない。
# 途中で止めても、このスクリプトが起動したゲーム（作業フォルダの写しの中の exe）だけを閉じる。
PORT=${PORT:?PORT に MCP のポートを指定する}
: "${OLD_PAKS:?OLD_PAKS に前の版の pak を指定する}" "${NEW_PAKS:?NEW_PAKS に新しい版の pak を指定する}"
: "${GAME_DIR:?GAME_DIR に検証用のフォルダを指定する}"
source "$(dirname "$0")/nut_lib.sh"
source "$(dirname "$0")/game_lib.sh"
source "$(dirname "$0")/count_lib.sh"
for p in $OLD_PAKS $NEW_PAKS; do [ -f "$p" ] || { echo "[save_compare] pak が無い: $p"; exit 1; }; done

OUT="work/save_compare/$PORT"
WORK="$OUT/game"
LAY_WORK="work/beta_game/$PORT"  # beta_check.sh の写し
child=
own=
cleanup() {
  [ -n "$child" ] && kill "$child" 2> /dev/null
  if [ -n "$own" ]; then
    game_kill "$LAY_WORK"
    game_stop
    game_unlink "$LAY_WORK"
    rm -rf "$LAY_WORK"
  fi
}
trap cleanup EXIT
trap 'exit 130' INT TERM

game_up "$PORT" && { echo "[save_compare] ポート $PORT で既にゲームが動いている"; exit 1; }
own=1
game_unlink "$WORK"
rm -rf "$OUT"
mkdir -p "$OUT" || exit 1

echo "[save_compare] 前の版の pak で敷いて保存する"
# 子は裏で流して待つ（前で流すと、終わるまで trap が動かない）
PAKS="$OLD_PAKS" DAT_DIR="${OLD_DAT_DIR:-src}" SAVE_AS="$PWD/$OUT/map.sve" COUNT_OUT="$PWD/$OUT/before.txt" \
  bash "$(dirname "$0")/beta_check.sh" > "$OUT/lay.log" 2>&1 &
child=$!
wait "$child"; rc=$?
child=
if [ "$rc" != 0 ] || [ ! -s "$OUT/map.sve" ]; then
  tail -n 30 "$OUT/lay.log"
  echo "[save_compare] 敷いて保存するところで失敗した（終了コード $rc。全体は $OUT/lay.log）"
  exit 1
fi
head -n 1 "$OUT/lay.log"

echo "[save_compare] 新しい版の pak で開く"
SAVE=save_compare
SAVE_FILE="$PWD/$OUT/map.sve"
GAME_TAG=save_compare
GAME_ARGS="${GAME_ARGS:-} -log 1 -debug 3"
game_start $NEW_PAKS || exit 1
sleep 3
count_objects "$PORT" "$OUT/after.txt" || exit 1
[ -f "$WORK/simu.log" ] && cp "$WORK/simu.log" "$OUT/load.log"
python -X utf8 "$(dirname "$0")/save_compare.py" "$OUT/before.txt" "$OUT/after.txt"
