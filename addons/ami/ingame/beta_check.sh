#!/bin/bash
# 配る pak の読み込みの確認（#91）: 配る zip と同じ種類別の pak だけを入れたゲームを起動し、ingame/beta_check.nut で全部の物を 1 つずつ道具で敷く。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=47400 bash ingame/beta_check.sh
# ゲームは work/beta_game/<PORT>/ の写し（GAME_DIR の exe・dll・設定・pak128・addons と保存データ）で起動し、GAME_DIR には書き込まない。
# 写しからは AMI の古い pak（addons/pak128/ami*.pak）を外し、PAKS（既定は build.py の KINDS の種類別の pak 全部から旧描画位置の 1 本を除いたもの）を入れる。
# 敷く物は src/*.dat のうち PAKS に入る物（build.py の belongs）の obj・name・waytype・system_type から作る（提供用の ex_donors.dat は除く）。
# 旧描画位置の物（#26）は新と同じ橋・高架に載る way が混ざる（ADR 0011）ので、既定には入れず PAKS=dist/ami_rail_old.pak で別に確かめる。終わったらゲームを閉じて写しを消す。
# 出力: 敷いた結果（先頭が ok なら全部敷けた）と、ゲームのログ（-log 1 -debug 3 の simu.log。work/beta_game/simu_<PORT>.log に残す）のうち、
# 読んだ AMI の pak と、AMI の物の名前を含む警告・エラーの行（同じ物を二重に読むと「object way::<名前> is overlaid!」が出る）。
# 敷く前に、list_addons_check.py が MCP の list_addons の一覧と dat を比べる（名前・値段・維持費・速さ・導入年。#2051。道具の無い実行ファイルでは「見ていない」と出すだけ）。
# 全部敷けて警告が無く、一覧にも食い違いが無ければ 0、どれかが外れたら 1 で終わる。敷く物の一覧を作れないか 0 件なら、ゲームを起動せずに 1 で終わる（#788）
# squirrel をゲームに渡せなかったとき（mcp_run.py が失敗、返事が読めない）も 1 で終わる（#1063）
# BETA_NUT（既定 ingame/beta_check.nut）は敷く台本、DAT_DIR（既定 src）は敷く物の一覧を作る dat の場所。SAVE_AS=<保存先> と COUNT_OUT=<出力> を渡すと、全部通った後に物を数えて地図を保存する（save_compare.sh。#1107）
PORT=${PORT:?PORT に MCP のポートを指定する}
# 既定の PAKS は build.py の KINDS の全部（旧描画位置の ami_rail_old.pak を除く）。ラインナップが増えても build.py に追従する（#177）
PAKS=${PAKS:-$(python -X utf8 -c "
import sys
sys.path.insert(0, 'pack')
import build
print(' '.join('dist/' + k for k in build.KINDS if k != build.OLD_PAK))
")}
NUT=${BETA_NUT:-ingame/beta_check.nut}
DAT_DIR=${DAT_DIR:-src}
SAVE=${SAVE:-flat_512_left_v64}  # 敷く場所が前の地図向けのまま（#696）
source "$(dirname "$0")/nut_lib.sh"
source "$(dirname "$0")/game_lib.sh"   # 起動・停止・MCP のコマンド M（#243）
source "$(dirname "$0")/count_lib.sh"
WORK="work/beta_game/$PORT"
[ -n "$PAKS" ] || { echo "[beta] PAKS が空（既定の組み立てに失敗した）"; exit 1; }
[ -f "$NUT" ] || { echo "[beta] 敷く台本が無い: $NUT"; exit 1; }
for p in $PAKS; do [ -f "$p" ] || { echo "[beta] $p が無い"; exit 1; }; done

# 一覧はゲームを起動する前に作る（python が落ちたときや敷く物が無いときに、空のまま ok にしない。#788）
# 敷く物の一覧: [名前, obj, waytype, system_type, type, own_waytype]。PAKS の pak に入る物だけ（build.py の belongs。旧描画位置の物は ami_rail_old.pak だけに入る。#26）
KEEP=" $(python -X utf8 -c "
import os, sys
sys.path.insert(0, 'pack')
import build
import check_lib
paks = [os.path.basename(p) for p in sys.argv[2:]]
for path in check_lib.dat_files(sys.argv[1]):  # 提供用の dat は dat_files が除く
    name = os.path.basename(path)[:-4]
    hidden = any(check_lib.is_hidden_way({k.lower(): v for k, v in b}) for b in check_lib.dat_blocks(path))  # 敷けない道（#1594）
    if not hidden and any(build.belongs(p, name) for p in paks):
        print(name, end=' ')
" "$DAT_DIR" $PAKS)" || { echo "[beta] 敷く物の一覧を作る python が失敗した"; exit 1; }
ITEMS=$(for f in "$DAT_DIR"/*.dat; do
  case $KEEP in *" $(basename "$f" .dat) "*) ;; *) continue ;; esac
  awk -F= 'tolower($1)=="obj"{o=$2} tolower($1)=="name"{n=$2} tolower($1)=="waytype"{w=$2} tolower($1)=="system_type"{s=$2} tolower($1)=="type"{t=$2} tolower($1)=="own_waytype"{ow=$2}
    END{gsub(/\r/,"",o); gsub(/\r/,"",n); gsub(/\r/,"",w); gsub(/\r/,"",s); gsub(/\r/,"",t); gsub(/\r/,"",ow); if (s=="") s=0; printf "[\"%s\",\"%s\",\"%s\",%s,\"%s\",\"%s\"],", n, o, w, s, t, ow}' "$f"
done | sed 's/,$//')
[ -n "$ITEMS" ] || { echo "[beta] 敷く物が 0 件（PAKS と $DAT_DIR/*.dat を確かめる: $PAKS）"; exit 1; }
# 地下の way（#477）: 名前 → トンネルの名前（唯一の定義は blender/catalog.py の TUNNEL_ONLY_WAYS）
UNDERGROUND=$(python -X utf8 -c "
import sys
sys.path.insert(0, 'blender')
import catalog
print(', '.join('%s = \\\"%s\\\"' % kv for kv in catalog.TUNNEL_ONLY_WAYS.items()), end='')
") || { echo "[beta] 地下の way の一覧を作る python が失敗した"; exit 1; }

trap game_cleanup EXIT
trap 'exit 130' INT TERM
GAME_TAG=beta
GAME_ARGS="${GAME_ARGS:-} -log 1 -debug 3"  # 警告と読み込みの行まで simu.log に出す
game_start $PAKS || exit 1
sleep 3

# 敷く前に、MCP の list_addons の一覧と dat を比べる（名前の抜け・値段・維持費・速さ・導入年。#2051）。食い違いがあっても敷く確かめは続ける
fail=0
# 保存を作る呼び方（SAVE_AS。save_compare.sh が前の版を敷く）では比べない: 目的は物の数で、一覧の食い違いで保存を止めない
[ -n "$SAVE_AS" ] || MCP_CLIENT="$MCP_CLIENT" python -X utf8 "$(dirname "$0")/list_addons_check.py" --port "$PORT" --dat-dir "$DAT_DIR" $PAKS || fail=1

SQ=$(nut_script "$NUT" "s/^local ITEMS = .*/local ITEMS = [$ITEMS];/" "s/^local UNDERGROUND = .*/local UNDERGROUND = {$UNDERGROUND};/" | guard_nut)
# squirrel は敷く物の一覧で 29,000 文字を超えるので、コマンドラインの引数ではなく標準入力で渡す（mcp_run.py。#1063。引数だと Windows の上限で止まる）
OUT=$(printf '%s\n' "$SQ" | MCP_CLIENT="$MCP_CLIENT" python -X utf8 "$(dirname "$0")/mcp_run.py" --port "$PORT" --timeout 300) \
  || { echo "[beta] squirrel をゲームに渡せなかった（mcp_run.py が失敗した。理由は上の [mcp_run] の行）"; exit 1; }
RESULT=$(python -X utf8 -c "import json,sys; print(json.load(sys.stdin).get('result'))" <<< "$OUT") \
  || { echo "[beta] ゲームの返事を読めなかった: $OUT"; exit 1; }
echo "$RESULT"
[ "${RESULT#ok }" != "$RESULT" ] || fail=1
# ログ（-debug 3 で警告と読み込みの行まで出す。段を下げると 1 行しか出ず、二重に読んだ物の overlaid の警告も出ない）
LOG="work/beta_game/simu_$PORT.log"
[ -f "$WORK/simu.log" ] && cp "$WORK/simu.log" "$LOG"  # 写しを消した後も読めるように
# 踏切は名前が script から読めず、pak128 の踏切でも通るので、ログの登録の行（crossing_logic_t::register_desc）で AMI の踏切が全部読まれたかを見る（#177）
if [ -f "$LOG" ]; then
  for n in $(grep -o '"ami_crossing_[a-z_]*"' <<< "$ITEMS" | tr -d '"'); do
    grep -aq "register_desc():.$n\$" "$LOG" || { echo "[beta] 踏切 $n がログに登録されていない"; fail=1; }
  done
fi
if [ -f "$LOG" ] && grep -aq "obj_reader_t::read_file" "$LOG"; then
  echo "[beta] 読んだ AMI の pak: $(grep -aoE "addons/pak128/ami[a-z_]*\.pak" "$LOG" | sort -u | tr '\n' ' ')"
  echo "[beta] ログの警告・エラー（AMI の物の名前 ami_ を含む行。全体は $LOG）:"
  if grep -aiE "warning|error" "$LOG" | grep -aE "ami_"; then fail=1; else echo "  なし"; fi
else
  echo "[beta] ログに pak の読み込みの行が無い（ログを読めなかった。$LOG）"
  fail=1
fi
if [ -n "$SAVE_AS" ] && [ "$fail" = 0 ]; then
  # 敷いた物の「obj 名前 waytype」。save_compare.py が、全部が数に入ったかを見る
  grep -o '\["[^"]*","[^"]*","[^"]*"' <<< "$ITEMS" | awk -F'"' '{print $4" "$2" "$6}' > "${COUNT_OUT:?SAVE_AS には COUNT_OUT も指定する}.items"
  count_objects "$PORT" "$COUNT_OUT" && save_map "$PORT" "$WORK" "$SAVE_AS" || fail=1
fi
exit $fail  # 敷けない物か、AMI の物の警告があれば 1（trap でゲームを閉じる）
