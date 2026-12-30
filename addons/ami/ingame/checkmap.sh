#!/bin/bash
# 検証マップ（すべての物を見て回る保存データ。#1349）を 1 本で作る。敷く物と一覧は ingame/checkmap.py。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=47300 VERSION=v1.11 PREV=ami-v1.10 bash ingame/checkmap.sh
# 出力は work/checkmap/<版>/（保存データ ami_checkmap_<版>.sve・index.md・index.tsv・missing.tsv）。GAME_DIR には書き込まない。
# ゲームは写し（work/checkmap_game/<PORT>/）で起動し、pak128 と AMI の pak（PAKS。既定は dist/ の種類別の全部と旧描画位置）だけを入れる。
# 1 枚の地図に入らない版は、2 枚目以降を ami_checkmap_<版>_map<番号>.sve に保存する（地図ごとにゲームを起動し直す。一覧は全部の地図をまとめた 1 つ。#1573）。
# 置けなかった物があれば、保存データと一覧は残して終了コード 1。DAT_DIR は敷く物の dat の場所（既定 src）、PREV が無ければ 00 の区画は作らない。
PORT=${PORT:?PORT を指定する}
VERSION=${VERSION:?VERSION を指定する（例 v1.11）}
INGAME=$(cd "$(dirname "$0")" && pwd)
cd "$INGAME/.." || exit 1
WORK="work/checkmap_game/$PORT"
OUT=${OUT:-work/checkmap/$VERSION}
PAKS=${PAKS:-$(python -X utf8 -c "
import sys
sys.path.insert(0, 'pack')
import build
print(' '.join('dist/' + k for k in build.KINDS))
")}
[ -n "$PAKS" ] || { echo "[checkmap] PAKS が空"; exit 1; }
for p in $PAKS; do [ -f "$p" ] || { echo "[checkmap] $p が無い（python -X utf8 pack/build.py）"; exit 1; }; done
source "$INGAME/game_lib.sh"  # 起動・停止・MCP のコマンド M（#243）
GAME_TAG=checkmap
SAVE=${BASE:-flat_1024_left_3}  # 土台の保存データ（GAME_DIR/save/）
COPY_DIRS="${COPY_DIRS:-config font themes text script music pak128}"  # addons/ は写さず、AMI の pak だけを入れる
START=$(date +%s)
GAME_ARGS="${GAME_ARGS:-} -log 1 -debug 3"  # 踏切の登録の行を simu.log に出す（checkmap.py が読む）
trap game_cleanup EXIT
trap 'exit 130' INT TERM
mkdir -p "$OUT"
NAME="ami_checkmap_${VERSION//./_}"  # 名前に点があると、本体は後ろを拡張子と取って読めない
rm -f "$OUT/$NAME.sve" "$OUT/$NAME"_map*.sve "$OUT/index.md" "$OUT/index.tsv" "$OUT/missing.tsv" "$OUT/maps.txt" "$OUT"/laid_*.json  # 途中で落ちたときに、前の回の物が残らないように
# 旧描画位置の pak だけは別の zip（ami-<版>-old.zip）で配る。無いまま開くと旧の線路が別の線路に置き換わる
OLD_NOTE=
case " $PAKS " in *ami_rail_old.pak*) OLD_NOTE="ami_rail_old.pak は ami-${VERSION}-old.zip に入っている（ami-${VERSION}.zip だけで開くと、旧描画位置の線路が別の線路に置き換わる）" ;; esac
game_defaults  # EXE を渡さないときの既定を、下の index.md に書く（game_start より前）
EXE_NOTE=$EXE  # CI の下書きに添える index.md（#1346）に、Linux の実行ファイル名を出さない
game_linux && EXE_NOTE="OTRP の v64 系（sim-WinGDI64-OTRPv64_3_1.exe など）"
k=1
maps=1
code=0
while [ "$k" -le "$maps" ]; do
  if [ "$k" -gt 1 ]; then
    game_stop || exit 1
    GAME_TAG=checkmap$k  # ゲームのログ（GAME_LOG_DIR）を地図ごとに分ける
  fi
  game_start $PAKS || exit 1
  sleep 3
  python -X utf8 ingame/checkmap.py --port "$PORT" --out "$OUT" ${PREV:+--prev "$PREV"} --dat-dir "${DAT_DIR:-src}" --log "$WORK/simu.log" \
    --map "$k" --save-name "$NAME" \
    --condition "実行ファイル: ${EXE_NOTE}（保存形式は v64。フォークの試し版 OTRPv64_3.exe は読めない）" \
    --condition "pakset: pak128" \
    --condition "アドオン: AMI の pak だけ（$(for p in $PAKS; do basename "$p"; done | tr '\n' ' ')）を addons/pak128/ に入れる。ほかのアドオンは入れない" \
    ${OLD_NOTE:+--condition "$OLD_NOTE"} \
    --condition "保存データ: $NAME.sve（地図は 1024 四方。降雪側は x=512〜の台地）"
  code=$?
  [ -f "$OUT/maps.txt" ] || { echo "[checkmap] 敷けていない"; exit 1; }
  maps=$(tr -d '\r' < "$OUT/maps.txt")
  if [ "$k" -lt "$maps" ]; then
    [ "$code" = 0 ] && [ -f "$OUT/laid_$k.json" ] || { echo "[checkmap] 地図 $k を敷けていない"; exit 1; }
  else
    [ -f "$OUT/index.tsv" ] || { echo "[checkmap] 一覧ができていない"; exit 1; }
  fi
  save=$NAME
  [ "$k" = 1 ] || save=${NAME}_map$k
  out=$($M --run-squirrel "return world.save_game(\"$save\");" --timeout 600)
  [ "$out" = '{"result":null}' ] || { echo "[checkmap] save_game が失敗: $out"; exit 1; }
  cp "$WORK/save/$save.sve" "$OUT/$save.sve" || exit 1
  echo "[checkmap] 保存データ: $OUT/$save.sve（$(($(date +%s) - START)) 秒）"
  k=$((k + 1))
done
rm -f "$OUT/maps.txt" "$OUT"/laid_*.json
exit $code
