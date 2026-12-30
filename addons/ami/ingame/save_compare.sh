#!/bin/bash
# 前の版の pak で敷いた保存データを新しい版の pak で開き、物の数が変わらないかを確かめる（#1107。版を配る前）。
# 使い方（アドオンのディレクトリで。pak は配る zip を展開した物）:
#   GAME_DIR=<検証用のフォルダ> PORT=47200 OLD_PAKS="<前の版の pak>..." NEW_PAKS="<新しい版の pak>..." bash ingame/save_compare.sh
# COMPAT=<新しい版の compat.tab> を渡すと、開き直すゲームの addons/pak128/ に入れ、読み替えた名前で比べる（配る zip の pak128/compat.tab）。
# REMOVED=<checks/released_names.tsv> を渡すと、「替わる物」が「無し」の物（作り替えで消える物）は無くなっても失敗にしない。
# pak の一覧は空白か改行で区切る。例（前の版と新しい版の配る zip を空のフォルダに展開して、中の pak128/ の pak を全部渡す）:
#   unzip -o ami-<前の版>.zip "pak128/*.pak" -d work/old_zip && unzip -o ami-<新しい版>.zip "pak128/*.pak" -d work/new_zip
#   GAME_DIR=<検証用のフォルダ> PORT=47200 OLD_PAKS="$(ls work/old_zip/pak128/*.pak)" NEW_PAKS="$(ls work/new_zip/pak128/*.pak)" bash ingame/save_compare.sh
# 1. ingame/beta_check.sh に OLD_PAKS を渡して全部の物を敷き、物を数えて保存する
# 2. 同じポートで NEW_PAKS だけを入れた写しを起動して保存データを開き、もう一度数える
# 3. ingame/save_compare.py で比べる。全部通れば 0、どれかが外れたら理由を出して 1
#    - 物の名前ごとの数が同じ（車両は車庫の中の編成も名前ごと。送電線の電線は名前を読めないので升の位置ごと）
#    - 前の版の pak に入っている物（makeobj list）が新しい版の pak にもある（踏切は名前が script から読めず、数では分からない）
#    - 敷いた物が全部数に入っている（送電線は、電線の升の数が送電線の数以上）
#    - 開き直したときのログに、AMI の物の警告・エラーが無い（置き換えなど）
# 敷く物の一覧は OLD_DAT_DIR（既定 src）の dat のうち OLD_PAKS に入る物、敷く台本は OLD_NUT（既定 ingame/beta_check.nut）。
# 今の台本は今の版の物を使って敷く（水路の踏切は景観の運河）ので、前の版に無い物があると敷けない。前の版の dat と台本は、
#   git archive <前のタグ> src ingame/beta_check.nut | tar -x -C work/old_dat   （アドオンのディレクトリで。出力先は先に作る）
# で出して OLD_DAT_DIR=work/old_dat/src OLD_NUT=work/old_dat/ingame/beta_check.nut を渡す。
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
unset GAME_KEEP SAVE_AS  # 残っていると、敷くゲームが開いたままになる・起動の前提が崩れる
cleanup() {
  [ -n "$child" ] && kill "$child" 2> /dev/null
  if [ -n "$own" ]; then
    game_kill "$LAY_WORK"
    [ -n "$child" ] && wait "$child" 2> /dev/null  # ゲームを閉じてから、子の終了を待って写しを消す
    # 起動した後に失敗したときも、開き直したゲームのログを残す（起動の失敗は game_start が先に写しを消すので残らない）
    [ -f "$WORK/simu.log" ] && cp "$WORK/simu.log" "$OUT/load.log"
    game_stop
    game_remove "$LAY_WORK"
  fi
}
trap cleanup EXIT
trap 'exit 130' INT TERM

game_up "$PORT" && { echo "[save_compare] ポート $PORT で既にゲームが動いている"; exit 1; }
game_remove "$OUT" || exit 1  # 前の回の写し（$OUT/game）のジャンクションが外せなければ、$OUT ごと残す
own=1
mkdir -p "$OUT" || exit 1
for p in $OLD_PAKS; do makeobj list "$p" || exit 1; done > "$OUT/old_list.txt"
for p in $NEW_PAKS; do makeobj list "$p" || exit 1; done > "$OUT/new_list.txt"

echo "[save_compare] 前の版の pak で敷いて保存する"
# 子は裏で流して待つ（前で流すと、終わるまで trap が動かない）
PAKS="$OLD_PAKS" DAT_DIR="${OLD_DAT_DIR:-src}" BETA_NUT="${OLD_NUT:-ingame/beta_check.nut}" SAVE_AS="$PWD/$OUT/map.sve" COUNT_OUT="$PWD/$OUT/before.txt" \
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
[ -z "${COMPAT:-}" ] || [ -f "$COMPAT" ] || { echo "[save_compare] compat.tab が無い: $COMPAT"; exit 1; }
game_start $NEW_PAKS ${COMPAT:+"$COMPAT=compat.tab"} || exit 1
sleep 3
count_objects "$PORT" "$OUT/after.txt" || exit 1
[ -f "$WORK/simu.log" ] && cp "$WORK/simu.log" "$OUT/load.log"
python -X utf8 "$(dirname "$0")/save_compare.py" "$OUT/before.txt" "$OUT/after.txt" \
  "$OUT/before.txt.items" "$OUT/old_list.txt" "$OUT/new_list.txt" "$OUT/load.log" \
  ${COMPAT:+--compat "$COMPAT"} ${REMOVED:+--removed "$REMOVED"}
