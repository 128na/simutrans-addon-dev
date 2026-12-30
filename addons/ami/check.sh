#!/usr/bin/env bash
# AMI の検査を全部回す。CI（.github/workflows/addon-ami.yml）はこれを呼ぶだけなので、手元で回しても同じ検査になる。
#   bash addons/ami/check.sh           # リポジトリのどこからでもよい（Windows は Git Bash）
#   SKIP_BUILD=1 bash addons/ami/check.sh   # pak のビルドを飛ばす
#   CHECK_PART=checks bash addons/ami/check.sh   # 4 つのうち 1 つだけ流す（checks: 画素・表の検査、tests: 単体テスト〔tests/〕、pak: ruff・dat の書き忘れ・pak 作り・本体での読み込み、lint: dat_linter）。指定なしは全部。CI は 4 つのジョブで並べて流す（#1278・#1878）
#   CHECK_256_FULL=1 bash addons/ami/check.sh   # 256 のシート（src256/）を全部そろえた手元で、256 の検査を全部の物に厳しく流す（#261）
#   MAKEOBJ_FROM_PATH=1 bash addons/ami/check.sh   # ci.env の makeobj でなく、PATH の makeobj を使う
#   HEADLESS_SIM_BIN=<sim> HEADLESS_PAKSET=<simutrans-test-base.zip> bash addons/ami/check.sh   # 画面を出さない本体で pak を読む検査（下記）。Windows の手元はこれを渡す。渡さないと飛ばす
# 道具の版は ci.env。makeobj と dat_linter は TOOLS_DIR（既定は ~/.cache/simutrans-addon-dev/ci-tools）に取ってくる。
# 要るもの: Python（と Pillow・numpy。Pillow は check_lib.py（これを読む検査）・check_cells.py が PNG を速く読む（無くても通るが数分かかる）のと、check_snow_edge.py・check_curve_join.py・check_wall_foot.py・check_wall_corner.py・check_deck_edge.py・tools/blender/screen_*.py が要る（tests/test_capture_tools.py は、無いと一部を飛ばす）。numpy は check_embankment.py・check_ground_mask.py・check_tram_band.py・check_snow_edge.py・check_curve_join.py・check_slope_seam.py・check_wall_foot.py・check_wall_corner.py・check_deck_edge.py・screen_*.py と、tests/ のうち sheetlib を読むものが要る。版は ci.env）、gh（道具を取るとき。サインイン済み）、uvx か pipx（ruff）。
# bash は 5.0 以上（所要の時間に EPOCHREALTIME を使う）。
# 手元（GITHUB_ACTIONS が無い）では、検査が落ちても残りを流して、終わりに落ちた検査と飛ばした検査の一覧を出し、0 でない終了コードで抜ける（#1405）。
# 道具の用意とロックの取得の失敗は、すぐ止める。CI は最初の失敗で止まる（裏で並べる検査と dat_linter は、最後まで流してから落ちる）
# シートの描画（Blender）はしない（#50）。
set -euo pipefail
unset CHECK_SKIP_MISSING  # 環境に残っていると、128 の検査もシートの無い物を黙って飛ばす。256 の検査の行だけで付ける
PART="${CHECK_PART:-}"
case "$PART" in "" | checks | tests | pak | lint) ;; *) echo "CHECK_PART は checks・tests・pak・lint のどれか（指定なしは全部）: $PART" >&2; exit 1 ;; esac
want() { [ -z "$PART" ] || [ "$PART" = "$1" ]; }  # 今回流す側か。どの検査も checks・tests・pak・lint のどれか 1 つに入れる

AMI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$AMI/../.." && pwd)"
set -a; . <(grep -E '^[A-Z_]+=' "$AMI/ci.env" | tr -d '\r'); set +a

case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) PY="${PYTHON:-python}" ;;
  *) PY="${PYTHON:-python3}" ;;
esac
TOOLS_DIR="${TOOLS_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/simutrans-addon-dev/ci-tools}"

# ほかの ami_dat.py・build.py・check.sh と同時に走らない（#326。重なって src/*.dat が消え、壊れた pak ができた: #197）。
# 自分をロックの下で走らせ直す。先に取った物があれば待つ。中で呼ぶ ami_dat.py・build.py は取り直さない（blender/src_lock.py）
lock="$("$PY" -c 'import sys; sys.path.insert(0, sys.argv[1]); import src_lock; print(src_lock.LOCK)' "$AMI/blender")"
[ -n "$lock" ] || { echo "blender/src_lock.py のロックの場所が分からない" >&2; exit 1; }
if [ "${AMI_SRC_LOCK:-}" != "$lock" ]; then
  exec "$PY" -X utf8 "$AMI/blender/src_lock.py" run check.sh -- "$BASH" "${BASH_SOURCE[0]}" "$@"  # bash の名前で呼ぶと、Windows では PATH の WSL の bash を拾う
fi

CUR_STEP=""   # いま流している検査の見出し。落ちたときに on_exit が名前を出す（#1062）
step() {
  [ -n "${GITHUB_ACTIONS:-}" ] && echo "::endgroup::"
  CUR_STEP="$1"
  echo "${GITHUB_ACTIONS:+::group::}== $1"
}

# 手元では、落ちても残りを流す（#1405）。検査は try・run に通して流す（直に書いた行は、今までどおり落ちた所で止まる）
failures=(); skipped=(); TRY_RC=0
try() {  # <一覧に出す名前> <コマンドか関数>…。落ちたかは TRY_RC に残す
  local name="$1" rc=0
  shift
  TRY_RC=0
  if [ -n "${GITHUB_ACTIONS:-}" ]; then "$@"; return; fi  # CI は落ちた所で止まる（set -e）
  # || や if の中で呼ぶと、中の set -e が効かず、途中の失敗が通ったことになる。set +e にしてから、set -e を付けた子で流す
  set +e
  ( set -e; "$@" )
  rc=$?
  set -e
  if [ "$rc" != 0 ]; then
    TRY_RC=$rc
    failures+=("$name（終了コード $rc）")
    echo "失敗した（終了コード $rc。残りは続けて流す）: $name"
  fi
}
run() {  # <見出し> <コマンドか関数>…
  step "$1"
  try "$@"
}
skip() {  # <飛ばす検査の名前> <先に落ちた検査の名前>
  skipped+=("$1（理由: $2 が失敗）")
  echo "飛ばした（理由: $2 が失敗）: $1"
}

# 検査の自己テスト（--self-test）は、わざと壊した入力で ERROR などの行を出す。通ったときは出力を捨てて 1 行にし、本物の失敗の行と紛れないようにする。
# 落ちたときだけ、出力を全部出して止める（#1062）
selftest() {  # <自己テストのコマンド>…
  local out rc=0 a label=""
  out=$("$@" 2>&1) || rc=$?
  for a in "$@"; do case "$a" in *.py|*.sh) label="$(basename "$a")"; break ;; esac; done
  if [ "$rc" = 0 ]; then
    echo "  自己テスト ok（$label）"
  else
    printf '%s\n' "$out"
    echo "${GITHUB_ACTIONS:+::error::}自己テストが失敗した（$label。終了コード $rc）"
    return "$rc"
  fi
}

# どこで抜けても（落ちたときも）、後ろで裏に流した lint の結果を出し、0 でなければ落ちた検査の名前を最後の行に出す（#1062）。
# 先に出す lint の結果が CUR_STEP を書き換えるので、落ちた検査の名前は先に控える
on_exit() {
  local rc=$? failed="$CUR_STEP"
  trap - EXIT
  if declare -F par_report > /dev/null; then par_report || true; fi
  if declare -F lint_report > /dev/null; then lint_report || true; fi
  if [ "$rc" != 0 ] && [ -n "$failed" ]; then
    echo "${GITHUB_ACTIONS:+::error::}== 落ちた検査: $failed（終了コード $rc）"
  fi
  if [ -z "${GITHUB_ACTIONS:-}" ] && [ "${#failures[@]}" != 0 ]; then
    echo "== 失敗した検査: ${#failures[@]} 件"
    printf '  - %s\n' "${failures[@]}"
    if [ "${#skipped[@]}" != 0 ]; then
      echo "== 飛ばした検査: ${#skipped[@]} 件"
      printf '  - %s\n' "${skipped[@]}"
    fi
    [ "$rc" != 0 ] || rc=1
  fi
  return "$rc"
}
trap on_exit EXIT
# Ctrl-C で、落ちた検査として次へ進まない
[ -n "${GITHUB_ACTIONS:-}" ] || trap 'exit 130' INT

# 手元で描いて残った、追跡していない src256/ の絵は、後の 256 の検査・dat_linter・組みが読む。古い絵で落ちたと分かるように、始めに知らせる
# （消さない・止めない。#385・#952）。CHECK_256_FULL=1 は全部描いた手元なので出さない
if [ "${CHECK_256_FULL:-}" != "1" ]; then
  left="$(cd "$AMI" && git ls-files --others -- 'src256/*.png' 2> /dev/null || true)"
  if [ -n "$left" ]; then
    echo "注意: src256/ に追跡していない絵が $(printf '%s\n' "$left" | wc -l) 枚ある。後の 256 の検査と組みはそれも読む。描き残しなら、リポジトリの根元で git clean -Xfq addons/ami/src256 で消す（README の「256 の描き残しの消し方」）"
  fi
fi

# 読むだけの独立な検査（書くのは一時の置き場だけ）は、数本ずつ裏で並べて流す（#1078）。par で登録して par_start でまとめて始める。
# 枠が空くのを待つのは裏の 1 本なので、後ろの直列の処理（ruff・道具の用意・dat_linter・pak 作り）はすぐ始まる（#1126）。
# 出力は溜めて、par_report が見出しごとに順に出す。
# 並べる本数は CHECK_JOBS（既定: CI は CPU の数、手元は CPU の半分で上限 6。手元のほかの作業を止めない）。1 本ずつにするなら CHECK_JOBS=1
par_dir="$(mktemp -d)"; par_titles=(); par_funcs=(); par_sched=""
par_cap() {
  if [[ "${CHECK_JOBS:-}" =~ ^[0-9]+$ ]] && [ "$CHECK_JOBS" -ge 1 ]; then echo "$CHECK_JOBS"; return; fi
  local n
  n="$(nproc 2> /dev/null || "$PY" -c 'import os; print(os.cpu_count() or 1)')"
  if [ -z "${GITHUB_ACTIONS:-}" ]; then n=$(( n / 2 > 6 ? 6 : n / 2 )); fi
  echo $(( n < 1 ? 1 : n ))
}
PAR_CAP="$(par_cap)"
# 経った時間（秒、小数 1 桁）。並べた検査は裏で重なるので、CI のログの時刻からは 1 本ごとの長さが分からない（#1126）
now_us() { echo "${EPOCHREALTIME//[!0-9]/}"; }
took() {  # <now_us の値> から今まで
  local ds=$(( ($(now_us) - $1 + 50000) / 100000 ))
  echo "$(( ds / 10 )).$(( ds % 10 ))"
}
par() {  # <見出し> <関数> を登録する。関数は、前から順に && でつなぐ（途中で落ちたらそこで止める）
  par_titles+=("$1")
  par_funcs+=("$2")
}
par_start() {  # 登録した順に、PAR_CAP 本ずつ裏で流し始めて、すぐ返る。終了コードは <番号>.rc に書く
  (
    for i in "${!par_funcs[@]}"; do
      while [ "$(jobs -rp | wc -l)" -ge "$PAR_CAP" ]; do sleep 0.2; done
      (
        rc=0; t0="$(now_us)"
        "${par_funcs[$i]}" || rc=$?
        echo "  所要 $(took "$t0") 秒"
        echo "$rc" > "$par_dir/$i.rc"
      ) > "$par_dir/$i.out" 2>&1 &
    done
    wait
  ) &
  par_sched=$!
}
par_report() {  # 裏の検査を待って、見出しごとに出力を出す。落ちた物があれば 1（CUR_STEP に、最初に落ちた検査の名前を残す）
  [ -n "$par_dir" ] || return 0
  if [ -z "$par_sched" ]; then rm -rf "$par_dir"; par_dir=; return 0; fi  # par_start の前に抜けた
  local i rc=0 failed_step="" one
  wait "$par_sched" || true
  for i in "${!par_titles[@]}"; do
    step "${par_titles[$i]}"
    cat "$par_dir/$i.out" || true  # 流れ始める前に止まった物は、出力も .rc も無い。下で失敗にする
    one="$(cat "$par_dir/$i.rc" 2> /dev/null || echo 1)"
    if [ "$one" != 0 ]; then
      echo "${GITHUB_ACTIONS:+::error::}検査が失敗した（終了コード $one）: ${par_titles[$i]}"
      rc=1; [ -n "$failed_step" ] || failed_step="${par_titles[$i]}"
      failures+=("${par_titles[$i]}（終了コード $one）")
    fi
  done
  rm -rf "$par_dir"; par_dir=
  [ -z "$failed_step" ] || CUR_STEP="$failed_step"
  return $rc
}
chk_docs() {  # 物を足した PR が md-links の workflow で初めて落ちないように、手元でも流す（#1126）
  "$PY" -X utf8 -m unittest discover -s "$ROOT/tools/ci" -p "test_doc_lists.py" &&
  if [ -n "${GITHUB_ACTIONS:-}" ]; then  # CI は比べ画像を取らないので、リンクは md-links の workflow が見る
    echo "  md のリンクは md-links の workflow が検査する"
  else
    "$PY" -X utf8 "$ROOT/tools/ci/check_md_links.py"
  fi
}
chk_tests() {  # ファイルごとに別のプロセスで、PAR_CAP 本ずつ並べる（#1278）。ResourceWarning は run_tests.py が出さない（#1062）
  "$PY" -X utf8 "$ROOT/tools/ci/run_tests.py" --jobs "$PAR_CAP" "$AMI/tests"
}
chk_cells() {
  selftest "$PY" -X utf8 "$AMI/checks/check_cells.py" --self-test &&
  "$PY" -X utf8 "$AMI/checks/check_cells.py"
}
chk_released_names() {
  "$PY" -X utf8 "$AMI/checks/check_released_names.py"
}
chk_depot() {
  "$PY" -X utf8 "$AMI/checks/check_depot.py"
}
chk_embankment() {
  "$PY" -X utf8 "$AMI/checks/check_embankment.py"
}
chk_planter_seam() {
  "$PY" -X utf8 "$AMI/checks/check_planter_seam.py"
}
chk_tunnel() {
  "$PY" -X utf8 "$AMI/checks/check_tunnel.py"
}
chk_snow_edge() {
  selftest "$PY" -X utf8 "$AMI/checks/check_snow_edge.py" --self-test &&
  "$PY" -X utf8 "$AMI/checks/check_snow_edge.py"
}
chk_curve_join() {
  selftest "$PY" -X utf8 "$AMI/checks/check_curve_join.py" --self-test &&
  "$PY" -X utf8 "$AMI/checks/check_curve_join.py"
}
chk_slope_seam() {
  selftest "$PY" -X utf8 "$AMI/checks/check_slope_seam.py" --self-test &&
  "$PY" -X utf8 "$AMI/checks/check_slope_seam.py"
}
chk_wall_foot() {
  selftest "$PY" -X utf8 "$AMI/checks/check_wall_foot.py" --self-test &&
  "$PY" -X utf8 "$AMI/checks/check_wall_foot.py"
}
chk_wall_corner() {
  selftest "$PY" -X utf8 "$AMI/checks/check_wall_corner.py" --self-test &&
  "$PY" -X utf8 "$AMI/checks/check_wall_corner.py"
}
chk_deck_edge() {
  selftest "$PY" -X utf8 "$AMI/checks/check_deck_edge.py" --self-test &&
  "$PY" -X utf8 "$AMI/checks/check_deck_edge.py"
}
chk_flat() {  # PR の CI では基点（checkout のマージのコミットの 1 つ目の親）から変わったシートだけ。main の CI と手元は全部（#1743）
  if [ "${GITHUB_EVENT_NAME:-}" = "pull_request" ]; then
    "$PY" -X utf8 "$AMI/checks/check_flat.py" --jobs "$PAR_CAP" --base HEAD^1
  else
    "$PY" -X utf8 "$AMI/checks/check_flat.py" --jobs "$PAR_CAP"
  fi
}
chk_screen() {
  selftest "$PY" -X utf8 "$ROOT/tools/blender/screen_lines.py" --self-test &&
  selftest "$PY" -X utf8 "$ROOT/tools/blender/screen_cells.py" --self-test
}
chk_vehicle_shot() {
  selftest "$PY" -X utf8 "$AMI/ingame/vehicle_shot.py" --self-test
}
# ---- ここから tests の側（単体テストだけ。長いので別のジョブ。#1878） ----
if want tests; then
par "catalog の名前の導き方と、ami_dat の dat の名前の一意性・値（tests/。unittest。Blender なし。#628）" chk_tests
fi
# ---- ここから checks の側（裏で並べる検査） ----
if want checks; then
par "配った版の名前が dat から黙って消えていないか・寸法や道の種類が変わっていないか（check_released_names.py。released_names.tsv と compat.tab。#1829・#1844）" chk_released_names
par "dat が指すセルが空（全部透明）でないか（check_cells.py。意図して空のものは check_cells.allow.txt。#241）" chk_cells
par "車庫・操車場の絵の大きさ（箱積み駅舎の箱 1 段に収まるか。check_depot.py）" chk_depot
par "盛土の絵の形と割り当て（向き・角・T字・十字・1 タイル・坂が期待のセルと形か。check_embankment.py）" chk_embankment
par "中央分離帯の植栽の生け垣と影の帯が、横向きの斜めの升の境でつながるか（check_planter_seam.py。#1293）" chk_planter_seam
par "坑口の奥の絵が全体で、手前の絵がその一部か（check_tunnel.py。#546）" chk_tunnel
par "雪の基盤の版の下の端に路面の板の切り口が出ていないか（暗い列が通常の版より多くないか。check_snow_edge.py。#360・#366）" chk_snow_edge
par "道路のカーブと隣の直線をつないだとき、タイルの辺に地面が透けないか（check_curve_join.py。#378）" chk_curve_join
par "路面表示の坂のセルの奥の縁が、1 画素おきに欠けていないか（check_slope_seam.py。#1112）" chk_slope_seam
par "手前の壁の裾に、下の絵の縁が線でのぞかないか（行き止まりの角も。check_wall_foot.py。#1287・#1306）" chk_wall_foot
par "片側の壁の版の分岐・十字に、角の壁が明るい縦線で立っていないか（check_wall_corner.py。#1297）" chk_wall_corner
par "雪の道路の高架・橋を 2 本並べた境に、床の縁が点線でのぞかないか（盛土の建物の角の点も。check_deck_edge.py。#1314）" chk_deck_edge
par "のっぺりした面（濃淡の無い広い面）の割合が、夏の絵で 0.30 を超える物が一覧に無いか（check_flat.py。check_flat.txt。PR の CI は変わったシートだけ。#1735・#1743）" chk_flat
par "ゲームの画面の筋を拾う・描いたコマを数える道具の自己の確かめ（tools/blender/screen_lines.py・screen_cells.py --self-test。#428）" chk_screen
par "車両が決まったタイルに来た瞬間に撮る道具の自己の確かめ（ingame/vehicle_shot.py --self-test。#428）" chk_vehicle_shot
par "手で写した一覧と md のリンク（tools/ci/test_doc_lists.py・check_md_links.py。#1030・#1126）" chk_docs
fi
par_start  # 登録が無い側（pak・lint）では何もしない。条件を付けないのは、側の条件の書き忘れで単体テストが黙って流れないことを防ぐため

# ---- ここから pak の側 ----
if want pak; then
chk_ruff() {
  if command -v uvx > /dev/null; then
    ruff=(uvx "ruff@$RUFF")
  else
    ruff=(pipx run "ruff==$RUFF")
  fi
  (cd "$ROOT" && "${ruff[@]}" check addons/ami tools)
}
run "ruff $RUFF" chk_ruff

# dat の書き忘れ: ami_dat.py に一時のフォルダへ書かせて、src/（src256/）の dat と比べる（blender/dat_check.py。pack/build.py も使う。#952）。
# src/ の dat は消さない（以前は消して書き直してから戻していたので、ほかの ami_dat.py・build.py と重なったり途中で止めたりすると dat が消えた。#326）
dat_compare() {  # <src のフォルダ名> <SHEET_PAK_SIZE>
  "$PY" -X utf8 "$AMI/blender/dat_check.py" "$AMI/$1" "$2"
}

chk_dat() {  # <src のフォルダ名> <SHEET_PAK_SIZE> <違うときの文> <確かめられないときの文>
  local rc=0
  dat_compare "$1" "$2" || rc=$?
  if [ "$rc" = 1 ]; then
    echo "${GITHUB_ACTIONS:+::error::}$3"
    exit 1
  elif [ "$rc" != 0 ]; then
    echo "${GITHUB_ACTIONS:+::error::}$4"
    exit 1
  fi
}
dat128="dat の書き忘れ（blender/ami_dat.py の出力と src/ の dat を比べる）"
run "$dat128" chk_dat src 128 "blender/ami_dat.py の出力と src/ の dat が違う。ami_dat.py を実行し、出た dat をコミットする" "src/ の dat の書き忘れを確かめられなかった（ami_dat.py が落ちた）"
dat128_rc=$TRY_RC

dat256="256 の dat の書き忘れ（SHEET_PAK_SIZE=256 の blender/ami_dat.py の出力と src256/ の dat を比べる。#266）"
run "$dat256" chk_dat src256 256 "SHEET_PAK_SIZE=256 の blender/ami_dat.py の出力と src256/ の dat が違う。ami_dat.py を実行し、出た dat をコミットする" "src256/ の dat の書き忘れを確かめられなかった（ami_dat.py が落ちた）"
dat256_rc=$TRY_RC

step "道具を用意する（makeobj: $MAKEOBJ）"
if [ -z "${MAKEOBJ_FROM_PATH:-}" ] && [ -z "${SKIP_BUILD:-}" ]; then
  spec_dir="$TOOLS_DIR/makeobj/${MAKEOBJ//[:\/]/_}"
  bash "$ROOT/tools/ci/setup-makeobj.sh" "$MAKEOBJ" "$spec_dir"
  export PATH="$spec_dir:$PATH"
fi
fi

# ---- ここから lint の側（dat_linter。長いので別のジョブ。#1878） ----
if want lint; then
step "道具を用意する（dat_linter: $DAT_LINTER）"
bash "$ROOT/tools/ci/setup-dat-linter.sh" "$DAT_LINTER" "$TOOLS_DIR/dat_linter"
export PATH="$TOOLS_DIR/dat_linter:$PATH"

# dat_linter は 1 本ずつ見るので遅い（並べる前は 128 が CI で約 140 秒、手元で約 90 秒。並べた後の手元は約 45〜65 秒。2026-12-23、#1158）。128 と 256 を裏で流し、出力はファイルに
# 溜めて後でまとめて出す（#961）。指定なしの実行では、前の方で始めて後の Python の検査と組みの両方に重ねる。
# 128 は dat を 1 本ずつ別のプロセスに渡して並べる。dat_linter は 1 本の dat（とその絵）だけを見るので、何を落とすかは変わらない
# （v0.3.1 の commands/lint.rs で確かめた。版を上げるときは見直す）。違うのは、まとめの行「Total: …」が出ないことと、複数の dat の指摘の順
lint128() { cd "$AMI/src" && { printf '%s\0' *.dat | xargs -0 -n 1 -P "$PAR_CAP" dat_linter lint --tile-size 256 || return 1; }; }
timed() {  # <関数> を流して、終わりに所要を出す。終了コードは関数の物。|| の中で呼ぶので set -e が効かない。関数は par と同じく && でつなぐ
  local t0 rc=0
  t0="$(now_us)"
  "$@" || rc=$?
  echo "  所要 $(took "$t0") 秒"
  return "$rc"
}
lint256() {
  if [ "${CHECK_256_FULL:-}" = "1" ]; then
    cd "$AMI/src256" && dat_linter lint --tile-size 512 .  # 256 の pak（#266）
  else
    # 256 の PNG は生活道路だけをコミットする（#261）ので、絵のある dat だけを lint する（建物などの絵の無い dat は missing-image-file で落ちる）。
    # v0.3.1 は way の絵を image[-][0] が無いときの image[-] しか見ず、vehicle の絵は見ない。128 の無い絵は check_cells.py（icon・cursor 以外）・check_icons.py（icon・cursor）と pak 作り（makeobj）も落とす（#1904）
    rm -rf "$AMI/work256/lint" &&
    cd "$AMI" && SHEET_PAK_SIZE=256 "$PY" -X utf8 pack/build.py --stage-sheeted work256/lint &&
      cd "$AMI/work256/lint" && dat_linter lint --tile-size 512 .
  fi
}
lint_dir="$(mktemp -d)"
timed lint128 > "$lint_dir/128" 2>&1 & pid128=$!
timed lint256 > "$lint_dir/256" 2>&1 & pid256=$!
lint_report() {  # 2 つの lint を待って出力を出す。どちらかが失敗していれば 1
  [ -n "$lint_dir" ] || return 0
  local size pid rc=0 one failed_step=""
  for size in 128 256; do
    pid="pid$size"; one=0
    wait "${!pid}" || one=$?
    step "dat_linter（$size）"
    cat "$lint_dir/$size"
    if [ "$one" != 0 ]; then
      echo "${GITHUB_ACTIONS:+::error::}dat_linter（$size の dat）が失敗した（終了コード $one）"
      rc=1; failed_step="$CUR_STEP"
      failures+=("dat_linter（$size の dat）（終了コード $one）")
    fi
  done
  rm -rf "$lint_dir"; lint_dir=
  [ -z "$failed_step" ] || CUR_STEP="$failed_step"  # 後の最後の行に、失敗した側の名前を残す（#1062）
  return $rc
}
# 後の組みなどで落ちて抜けるときも、lint の結果は on_exit が出す
fi

# ---- ここから checks の側 ----
if want checks; then
run "256 の dat の名前が pak128 と同じか、組まない物の表が実在するか（check_scaled.py。256 の PNG が無い CI でも見る。#261・#301）" \
  "$PY" -X utf8 "$AMI/checks/check_scaled.py"

run "256 の持ち分マスクが pak256 の地面の形と画素で一致するか（tools/blender/check_ground_mask.py。Blender なし。#321）" \
  "$PY" -X utf8 "$ROOT/tools/blender/check_ground_mask.py"

run "路面軌道の版が、256 でつながる奥の辺の上の帯も塗る印を持つか（check_tram_band.py。Blender なし。#365）" \
  "$PY" -X utf8 "$AMI/checks/check_tram_band.py"

run "PNG の読み（Pillow と純 Python）の画素が一致するか（blender/check_lib.py --self-test。#744）" \
  selftest "$PY" -X utf8 "$AMI/blender/check_lib.py" --self-test

chk_icon_cards() {
  selftest "$PY" -X utf8 "$AMI/checks/check_icon_cards.py" --self-test
  "$PY" -X utf8 "$AMI/checks/check_icon_cards.py"
}
run "アイコン・カーソルの札の中身（色の種類と字）が控え check_icon_cards.txt と同じか（check_icon_cards.py。Blender なし。#767）" chk_icon_cards

step "アイコン・カーソルの参照先（セルの重なり・絵の有無・背景色・同じ絵のアイコン・別のシートの絵・カーソルの offset・icons.py が書いた物か（*.icon_cells.txt と比べる。#330）。check_icons.py）"
try "check_icons.py" "$PY" -X utf8 "$AMI/checks/check_icons.py" --jobs auto  # 分けて並べる。出力は 1 本で流したのと同じ（行の順は除く。#1078）
try "icons_config.py" "$PY" -X utf8 "$AMI/blender/icons_config.py"  # icons.py をほかのアドオンから使うときの設定の読み（自己テスト。#532）

run "踏切のシートが今の道路のシートから描かれているか（check_crossing.py）" \
  "$PY" -X utf8 "$AMI/checks/check_crossing.py"

chk_crossing_sample() {
  selftest "$PY" -X utf8 "$AMI/checks/check_crossing_sample.py" --self-test
  "$PY" -X utf8 "$AMI/checks/check_crossing_sample.py"
}
run "踏切の見本の並び（組の数 N・START・SP・VX・VY・ORIGINS）が nut・列車の nut・撮影の sh・撮影場所でそろっているか（check_crossing_sample.py。#492）" chk_crossing_sample

chk_lineup() {
  selftest "$PY" -X utf8 "$AMI/pack/lineup.py" --self-test
  "$PY" -X utf8 "$AMI/pack/lineup.py" --check
}
run "物の一覧が全部の dat から作れるか、種類別の pak で全部を覆うか（lineup.py --check）" chk_lineup

run "一覧のページが全部の dat から作れるか（出ない物・名前や絵の無い物が無いか。lineup_page.py --check。#1601）" \
  "$PY" -X utf8 "$AMI/pack/lineup_page.py" --check

run "景観の見本のページが作れるか（使った物の名前が dat にあるか。gallery_page.py --check。#1824）" \
  "$PY" -X utf8 "$AMI/pack/gallery_page.py" --check

chk_checkmap() {
  selftest "$PY" -X utf8 "$AMI/ingame/catalog.py" --self-test
  "$PY" -X utf8 "$AMI/ingame/checkmap.py" --self-test
  "$PY" -X utf8 "$AMI/ingame/checkmap.py" --plan --out "$AMI/work/checkmap/plan"
  "$PY" -X utf8 "$AMI/ingame/checkmap_shot.py" --self-test
  selftest "$PY" -X utf8 "$AMI/ingame/month_wait.py" --self-test
}
run "検証マップの割り付け（全部の物が地図に入るか）と、風景の見本の区画の重なり（ingame/checkmap.py・catalog.py。#1349・#837）" chk_checkmap

chk_release() {
  selftest "$PY" -X utf8 "$AMI/pack/release.py" --self-test
  "$PY" -X utf8 "$AMI/pack/release.py" --check
}
run "配る readme の元に固定の版名が無いか、pak の行が KINDS と合うか・盛土のアイコンの字が控えと合うか（release.py --check。#345・#422・#1047）" chk_release

chk_texts() {
  selftest "$PY" -X utf8 "$AMI/checks/check_texts.py" --self-test
  "$PY" -X utf8 "$AMI/checks/check_texts.py"
}
run "名前の訳（ja・en）と dat の name= がそろっているか（check_texts.py。#396）" chk_texts

chk_beta() {
  selftest "$PY" -X utf8 "$AMI/checks/check_beta.py" --self-test
  "$PY" -X utf8 "$AMI/checks/check_beta.py"
}
run "配る pak の読み込みの確認（ingame/beta_check.nut）の敷き方と表が dat の物の種類にそろっているか、踏切を敷けるか（check_beta.py。#408・#777）" chk_beta

run "shoot.py が見本の check の失敗・ポートの空き・絵の古さを読めるか（shoot.py --self-test。#487・#606・#588）" \
  selftest "$PY" -X utf8 "$AMI/ingame/shoot.py" --self-test

chk_single_origin() {
. "$AMI/ingame/nut_lib.sh"
is_single_origin_nut "$AMI/ingame/turntable_tram_sample.nut" || { echo "turntable_tram_sample.nut が原点 1 つの見本と読めない" >&2; exit 1; }
for n in scenic_sample turntable_vehicle_sample marking_sample ex_sample under_t_sample; do
  if is_single_origin_nut "$AMI/ingame/$n.nut"; then echo "$n.nut を原点 1 つの見本と誤って読んだ" >&2; exit 1; fi
done
}
run "原点が 1 つの見本の nut の見分け（ingame/nut_lib.sh の is_single_origin_nut。sample_parallel.sh が降雪側にも敷くか。#615）" chk_single_origin

chk_nut_script() {
. "$AMI/ingame/nut_lib.sh"
nutdir=$(mktemp -d)
printf 'local OX = 20;\r\n// 注記\r\n\r\nfunction gz(x) { return 0; }\r\nfunction f() {\r\n  local OX = 1;  // 中\r\n}\r\n' > "$nutdir/a.nut"
want=$'local OX = 532;\nfunction gz(x) { return 0; }\nfunction f() {\nlocal OX = 1;  // 中\n}'
got=$(nut_script "$nutdir/a.nut" "" "$(nut_ox_expr "$nutdir/a.nut" 532)")
[ "$got" = "$want" ] || { printf 'nut_script の出力が違う:\n%s\n' "$got" >&2; exit 1; }
printf 'local OX = 20;\n' > "$nutdir/flat.nut"  # gz が無いので台地に敷けない
printf 'function gz(x) { return 0; }\n' > "$nutdir/no_ox.nut"
printf 'local OX = 20;\nlocal SNOW_DX = 512;\nfunction gz(x) { return 0; }\n' > "$nutdir/snow_dx.nut"
nut_ox_expr "$nutdir/flat.nut" 511 > /dev/null || { echo "nut_ox_expr が温暖側のずらしを止めた" >&2; exit 1; }
for case in flat:512 no_ox:40 snow_dx:532; do
  if nut_ox_expr "$nutdir/${case%:*}.nut" "${case#*:}" > /dev/null 2>&1; then echo "nut_ox_expr が止めるべきずらしを通した: $case" >&2; exit 1; fi
done
# split_locals は、値が単純な 1 行の複数の local だけを分ける（before_after.sh の敷き方の置き換え。#1255）
printf 'local OX = 1, OY = -2, P = "", L = true;  // 注記\r\nlocal a = 1, b = [2, 3];\r\nlocal c = 1, d = 2; f();\r\n' > "$nutdir/multi.nut"
want=$'local OX = 1;\nlocal OY = -2;\nlocal P = "";\nlocal L = true;\nlocal a = 1, b = [2, 3];\nlocal c = 1, d = 2; f();'
got=$(split_locals "$nutdir/multi.nut")
[ "$got" = "$want" ] || { printf 'split_locals の出力が違う:\n%s\n' "$got" >&2; exit 1; }
# game_lib.sh は、任意の変数を渡さず set -euo pipefail でも、写しの作成と後片付けが通る（ゲームは起こさない。#1255）
mkdir -p "$nutdir/game/save" "$nutdir/game/pak128" && touch "$nutdir/game/sim-WinGDI64-OTRPv64_3_1.exe" "$nutdir/game/a.dll" "$nutdir/game/pak128/ground.pak" \
  "$nutdir/game/save/flat_1024_left_3.sve" "$nutdir/game/settings.xml.v64" "$nutdir/mcp.py"
env -u GAME_KEEP -u DAYNIGHT_LEVEL -u PAKSET -u PAKSET_SRC -u NO_SETTINGS -u EXTRA_TEXTS -u COPY_DIRS -u SAVE -u SAVE_FILE -u SETTINGS -u EXE -u PORT \
  GAME_OS=windows MCP_CLIENT="$nutdir/mcp.py" GAME_DIR="$nutdir/game" bash -c 'set -euo pipefail; . "$1"; game_copy "$2/copy"; game_cleanup; { [ -d "$2/copy/pak128" ] || [ -d "$2/copy/addons/pak128" ]; }; game_remove "$2/copy"; [ ! -e "$2/copy" ]' \
  _ "$AMI/ingame/game_lib.sh" "$nutdir" || { echo "game_lib.sh が set -euo pipefail で止まる" >&2; exit 1; }
# game.sh は、OX を渡した gz の無い nut を、温暖側のずらしでも起動の前に止める。OX を使わない nut と、gz のある nut は通す（#928）。
# MCP_CLIENT は在るファイルなら何でもよい（CI には本体の mcp_client.py が無い）。GAME_DIR も外す。
# どの場合も無い引数（CHECK）を渡すので、nut の確かめを通ると直後の「引数は」で止まり、ゲームは起動しない
igncr=()
if bash -o igncr -c : 2> /dev/null; then igncr=(-o igncr); fi  # 手元の CRLF
printf 'local OX = 20;\nfunction gz(x) { return 0; }\n' > "$nutdir/gz.nut"
game_stops() {  # <出るはずの文言> <env に渡す値>…
  local want=$1 out rc=0
  shift
  out=$(env -u GAME_DIR -u OX -u SNOW -u MONTH -u ROAD_NAMES -u CLIMATES MCP_CLIENT="$AMI/check.sh" PORT=1 "$@" bash "${igncr[@]}" "$AMI/ingame/game.sh" CHECK 2>&1) || rc=$?
  # 止める側は、文言を出すだけで先（引数の確かめ）へ進んでいないことも見る
  [ "$rc" != 0 ] && grep -qF "$want" <<< "$out" && { [[ $want == *引数は* ]] || ! grep -qF '引数は' <<< "$out"; } ||
    { echo "game.sh の nut の確かめ（$*）が違う（終了コード $rc、出るはずの文言: $want）: $out" >&2; exit 1; }
}
game_stops 'function gz(x)' OX=40 NUT="$nutdir/flat.nut"
game_stops 'game.sh の引数は' NUT="$nutdir/flat.nut"
game_stops 'game.sh の引数は' OX=40 NUT="$nutdir/gz.nut"
# 月の指定（#1893）: 範囲外は起動の前に止め、STOP は通す。checkmap_shot.sh の --closed は MONTH を断る
game_stops '環境変数 MONTH' MONTH=13 NUT="$nutdir/gz.nut"
out=$(env MONTH=13 MCP_CLIENT="$AMI/check.sh" PORT=1 bash "${igncr[@]}" "$AMI/ingame/game.sh" STOP 2>&1) && grep -qF '[game] stopped' <<< "$out" ||
  { echo "game.sh の STOP が MONTH で止まる: $out" >&2; exit 1; }
# 風景集と谷の撮影（#1901）も、範囲外の MONTH は何も作る前に止める
for s in gallery_shots.sh valley_shots.sh; do
  if out=$(env MONTH=13 GAME_DIR="$nutdir" PORT=1 bash "${igncr[@]}" "$AMI/ingame/$s" village 2>&1); then rc=0; else rc=$?; fi
  [ "$rc" != 0 ] && grep -qF '環境変数 MONTH' <<< "$out" || { echo "$s が MONTH=13 を断らない（終了コード $rc）: $out" >&2; exit 1; }
done
if out=$(env MONTH=4 PORT=1 bash "${igncr[@]}" "$AMI/ingame/checkmap_shot.sh" --closed local 2>&1); then rc=0; else rc=$?; fi
[ "$rc" != 0 ] && grep -qF -- '--closed は MONTH を使えない' <<< "$out" || { echo "checkmap_shot.sh --closed が MONTH を断らない: $out" >&2; exit 1; }
rm -rf "$nutdir"
}
run "見本の nut の前処理（ingame/nut_lib.sh の nut_script と nut_ox_expr。#750）" chk_nut_script

chk_snow_env() {
. "$AMI/ingame/nut_lib.sh"
for v in 1 0 ""; do SNOW=$v snow_env_check || { echo "snow_env_check が SNOW=[$v] を止めた" >&2; exit 1; }; done
( unset SNOW; snow_env_check ) || { echo "snow_env_check が SNOW 未指定を止めた" >&2; exit 1; }
for v in true yes 2 01 " "; do
  if SNOW=$v snow_env_check 2> /dev/null; then echo "snow_env_check が SNOW=[$v] を通した" >&2; exit 1; fi
done
}
run "環境変数 SNOW の値の見張り（ingame/nut_lib.sh の snow_env_check。1・0・未指定だけ通す。#840）" chk_snow_env

chk_month_env() {
. "$AMI/ingame/nut_lib.sh"
for v in 1 9 04 10 12 ""; do MONTH=$v month_env_check || { echo "month_env_check が MONTH=[$v] を止めた" >&2; exit 1; }; done
for v in 0 13 -1 4.5 summer " "; do
  if MONTH=$v month_env_check 2> /dev/null; then echo "month_env_check が MONTH=[$v] を通した" >&2; exit 1; fi
done
}
run "撮る月の指定の値の見張り（ingame/nut_lib.sh の month_env_check。1〜12・未指定だけ通す。#1893）" chk_month_env

chk_guard_nut() {
. "$AMI/ingame/nut_lib.sh"
guarded=$(printf '%s\n' 'local OX = 20;' 'local a = [way_desc_x("a"), wayobj_desc_x("b"), bridge_desc_x("c"), sign_desc_x("d")];' \
  'foreach (w in way_desc_x.get_available_ways(wt_rail, st_flat)) {}' | guard_nut)
for want in 'local OX = 20;' 'local a = [ami_way("a"), ami_wayobj("b"), ami_bridge("c"), ami_sign("d")];' \
  'foreach (w in way_desc_x.get_available_ways(wt_rail, st_flat)) {}' 'try {' 'if (ami_missing.len() == 0) throw ami_error;'; do
  grep -qxF "$want" <<< "$guarded" || { echo "guard_nut の出力に無い行: $want" >&2; exit 1; }
done
grep -qF 'local s = "missing\n' <<< "$guarded" || { echo "guard_nut の失敗の返り値が missing で始まらない（ok・check だと sample_parallel.sh が成功にする）" >&2; exit 1; }
}
run "見本の nut の無い名前の見張り（ingame/nut_lib.sh の guard_nut の置き換え。#737）" chk_guard_nut

chk_blender_dir() {
emptydir=$(mktemp -d)
for n in seam_slope_check icon_capture crossing_sample curve_base_study; do
  # 文言まで見る（拒まなくても後の段で 0 以外になる）。手元の CRLF は tr で落とす
  if out=$(tr -d '\r' < "$AMI/ingame/$n.sh" | (cd "$emptydir" && PORT=1 COMPOSE=1 BLENDER="$AMI/blender" bash 2>&1)); then rc=0; else rc=$?; fi
  [ "$rc" != 0 ] && grep -q 'Blender が見つからない' <<< "$out" || { echo "$n.sh が BLENDER=フォルダを拒まない（終了コード $rc）: $out" >&2; exit 1; }
done
rm -rf "$emptydir"
}
run "Blender を使う ingame のスクリプトが、Blender の代わりのフォルダを拒むか（seam_slope_check・icon_capture・crossing_sample と curve_base_study の COMPOSE=1。ゲームは起動しない。#764・#776）" chk_blender_dir

chk_compose() {
imgdir=$(mktemp -d)
(
  . <(tr -d '\r' < "$AMI/ingame/blender_lib.sh")
  out="$imgdir/out.png"
  makes() { : > "$out"; }
  silent() { :; }
  broken() { makes; return 1; }
  compose() { B=$1; shift; blender_image "$out" "$imgdir/log" "$@" > /dev/null; }
  fail() { echo "blender_image: $1" >&2; exit 1; }
  compose makes || fail "作れたのに失敗になる"
  if compose silent; then fail "出力が無いのに成功になる（前回の画像が残っている）"; fi
  if compose broken; then fail "道具が失敗したのに成功になる"; fi
  if compose makes "$imgdir/none.png"; then fail "入力が無いのに成功になる"; fi
)
rm -rf "$imgdir"
}
run "見本の COMPOSE=1 が、画像を作れないときに失敗にするか（ingame/blender_lib.sh の blender_image。Blender の代わりの関数で確かめる。#776）" chk_compose

chk_beta_stops() {
igncr=()
if bash -o igncr -c : 2> /dev/null; then igncr=(-o igncr); fi  # 手元の CRLF
# PAKS は在るファイルなら何でもよい（python の代わりが読まない）。GAME_DIR を外すので、止め損ねてもゲームは起動しない
beta_stops() {  # <python の代わりの中身> <出るはずの文言>
  local out rc=0
  out=$(cd "$AMI" && env -u GAME_DIR PORT=1 PAKS=ingame/beta_check.nut MCP_CLIENT="$AMI/check.sh" STUB="$1" \
    bash -c 'python() { eval "$STUB"; }; export -f python; exec "$BASH" "$@"' _ "${igncr[@]}" ingame/beta_check.sh 2>&1) || rc=$?
  # 文言を出しても先へ進むと、game_start が GAME_DIR の無さで落ちて 0 以外になるので、そこまで進んでいないことも見る
  [ "$rc" != 0 ] && grep -qF "$2" <<< "$out" && ! grep -q 'GAME_DIR' <<< "$out" ||
    { echo "beta_check.sh が止まらない（終了コード $rc、出るはずの文言: $2）: $out" >&2; exit 1; }
}
# 一覧の呼び出しだけが、一部を出して落ちる
beta_stops 'case "$*" in *TUNNEL_ONLY_WAYS*) ;; *) printf "ami_rail_ballast "; return 1 ;; esac' '敷く物の一覧を作る python が失敗した'
beta_stops ':' '敷く物が 0 件'
beta_stops 'case "$*" in *TUNNEL_ONLY_WAYS*) return 1 ;; *) printf "ami_rail_ballast " ;; esac' '地下の way の一覧を作る python が失敗した'
}
run "配る pak の読み込みの確認（ingame/beta_check.sh）が、敷く物の一覧を作れないとき・0 件のときに失敗にするか（python の代わりの関数で確かめる。ゲームは起動しない。#788）" chk_beta_stops

# 256 のシート（src256/。SHEET_PAK_SIZE=256。#261）。256 の PNG は dat と生活道路だけをコミットする（全部は大きすぎる）ので、CI は絵のある物だけを見る
# （CHECK_SKIP_MISSING=1: シートの無い物は飛ばす）。全部のシートを描いた手元では CHECK_256_FULL=1 を付けて、全部を厳しく見る
# （絵の無い物があると落ちる。踏切・車庫・盛土のシートの検査も含む）
export SHEET_PAK_SIZE=256
if [ "${CHECK_256_FULL:-}" = "1" ]; then
  step "256 のシートの検査（全部。アイコン・カーソル・空のセル・踏切・車庫・盛土・雪の基盤の版の下の端。SHEET_PAK_SIZE=256。#261）"
  try "256: check_icons.py" "$PY" -X utf8 "$AMI/checks/check_icons.py" --jobs auto
  for c in cells crossing depot embankment tunnel snow_edge curve_join wall_foot wall_corner deck_edge; do
    try "256: check_$c.py" "$PY" -X utf8 "$AMI/checks/check_$c.py"
  done
else
  step "256 のシートの検査（絵のある物だけ。アイコン・カーソル・空のセル・雪の基盤の版の下の端。SHEET_PAK_SIZE=256。#261）"
  try "256: check_icons.py" env CHECK_SKIP_MISSING=1 "$PY" -X utf8 "$AMI/checks/check_icons.py" --jobs auto
  for c in cells snow_edge curve_join wall_foot wall_corner deck_edge; do
    try "256: check_$c.py" env CHECK_SKIP_MISSING=1 "$PY" -X utf8 "$AMI/checks/check_$c.py"
  done
fi
unset SHEET_PAK_SIZE
fi

# ---- ここから pak の側 ----
if want pak; then
step "dat の静かな誤り（行末の # 注記・数値でない値・行頭の空白・知らない obj・way の絵の綴りと坂。dat_lint_extra.py）"
try "dat_lint_extra.py の自己テスト" selftest "$PY" -X utf8 "$ROOT/tools/dat_lint_extra/dat_lint_extra.py" --self-test
try "dat_lint_extra.py（src/）" "$PY" -X utf8 "$ROOT/tools/dat_lint_extra/dat_lint_extra.py" "$AMI/src"
try "dat_lint_extra.py（src256/）" "$PY" -X utf8 "$ROOT/tools/dat_lint_extra/dat_lint_extra.py" "$AMI/src256"  # 256 の dat（#266）

pak128_failed=""  # pak が作れなかったときに、その pak を読む後の段を流さない（前の回の dist/ の pak で通らないように。#1405）
if [ -n "${SKIP_BUILD:-}" ]; then
  step "pak のビルドは飛ばした（SKIP_BUILD）"
else
  step "pak を作る"
  build128() {
    { makeobj || true; } | head -1
    (cd "$AMI" && "$PY" -X utf8 pack/build.py) &&
    "$PY" -X utf8 "$AMI/pack/release.py" --check-tools  # CI の成果物 ami-pak に入る dist/tool/（#1923）
  }
  # build.py は古い dat では組まずに止まる
  if [ "$dat128_rc" != 0 ]; then
    pak128_failed="$dat128"
    skip "pak を作る" "$dat128"
  else
    try "pak を作る" build128
    [ "$TRY_RC" = 0 ] || pak128_failed="pak を作る"
  fi
  step "256 の pak を作る（SHEET_PAK_SIZE=256。makeobj pak512。警告があれば止まる。#266。256 の PNG は dat と生活道路だけなので、CHECK_256_FULL=1 が無いときは BUILD_SKIP_MISSING=1 で絵のある物だけを組む。#261）"
  build256() {
    if [ "${CHECK_256_FULL:-}" = "1" ]; then
      (cd "$AMI" && SHEET_PAK_SIZE=256 "$PY" -X utf8 pack/build.py)
    else
      (cd "$AMI" && SHEET_PAK_SIZE=256 BUILD_SKIP_MISSING=1 "$PY" -X utf8 pack/build.py)
    fi
  }
  if [ "$dat256_rc" != 0 ]; then
    skip "256 の pak を作る" "$dat256"
  else
    try "256 の pak を作る" build256
  fi
fi

fi

# 手元では、ここで落ちていても先へ進む（落ちた名前は failures に入っている）
par_report || [ -z "${GITHUB_ACTIONS:-}" ]
if want lint; then lint_report || [ -z "${GITHUB_ACTIONS:-}" ]; fi

refs="配る pak の欠けと参照先の無い名前（ゲームを使わない。tools/ci/check_pak_refs.py。#1843）"
if [ -n "${SKIP_BUILD:-}" ] || ! want pak; then
  :
elif [ -n "$pak128_failed" ]; then
  step "$refs"
  skip "$refs" "$pak128_failed"
else
  step "$refs"
  # 種類別の pak は一緒に置く組（参照が全部そろうので --external-complete）。ami.pak は単独で読む
  pr=("$PY" -X utf8 "$ROOT/tools/ci/check_pak_refs.py" --external "$AMI/checks/pak_external.tab")
  kinds=(); for f in "$AMI"/dist/ami_*.pak; do kinds+=("$f"); done
  try "欠けと参照先（種類別の pak）" "${pr[@]}" --external-complete "${kinds[@]}"
  try "欠けと参照先（ami.pak）" "${pr[@]}" "$AMI/dist/ami.pak"
  # 壊した pak（末尾の欠け・半分・空・余り・参照先の名前の違い）で失敗することの確かめ
  try "check_pak_refs.py の自己テスト" selftest "${pr[@]}" --self-test "$AMI/dist/ami_ropeway.pak"
fi

headless="画面を出さない本体で配る pak を読む（tools/ci/check_pak_load.py。#236）"
if [ -n "${SKIP_BUILD:-}" ] || ! want pak; then
  :
elif [ -n "$pak128_failed" ]; then
  step "$headless"
  skip "$headless" "$pak128_failed"
else
  step "$headless"
  sim="${HEADLESS_SIM_BIN:-}"; pakset="${HEADLESS_PAKSET:-}"
  if [ -n "$sim" ] && [ -z "$pakset" ]; then
    echo "HEADLESS_SIM_BIN だけで HEADLESS_PAKSET が無い（本体の tests/simutrans-test-base.zip を渡す）" >&2
    exit 1
  fi
  if [ -z "$sim" ]; then
    case "$(uname -s)" in
      MINGW*|MSYS*|CYGWIN*) ;;
      *)
        hdir="$TOOLS_DIR/headless-sim/${HEADLESS_SIM//[:\/]/_}"
        bash "$ROOT/tools/ci/setup-headless-sim.sh" "$HEADLESS_SIM" "$hdir"
        sim="$hdir/sim"; pakset="$hdir/simutrans-test-base.zip" ;;
    esac
  fi
  if [ -z "$sim" ]; then
    SKIPPED_HEADLESS=1
    echo "飛ばした（Windows の手元で HEADLESS_SIM_BIN・HEADLESS_PAKSET が無い。addons/ami/README.md の「画面を出さない本体での読み込みの検査」）"
  else
    # 種類別の pak は全部一緒に、全部入りの ami.pak は単独で読む（一緒に置くと名前が重複する）
    kinds=(); for f in "$AMI"/dist/ami_*.pak; do kinds+=("$f"); done
    # --makeobj: makeobj list の名前（way・橋・トンネル・架線・標識・建物・車両）を本体に 1 つずつ引く（#245・#1843）
    # --hidden: わざと道具の一覧に出さない物。種類別の pak は全部そろうので --hidden-complete
    pl=("$PY" -X utf8 "$ROOT/tools/ci/check_pak_load.py" --sim "$sim" --pakset "$pakset" --makeobj makeobj --hidden "$AMI/checks/pak_hidden.tab")
    try "本体での読み込み（種類別の pak）" "${pl[@]}" --hidden-complete "${kinds[@]}"
    try "本体での読み込み（ami.pak）" "${pl[@]}" "$AMI/dist/ami.pak"
    # 壊した pak（空・ROOT の大きさ・参照切れ・名前の重複・登録されない物・半分で切れた pak・余る物・名前の違い・車両の欠け）で失敗することの確かめ
    # （XREF と車両を持つ種類別の pak から作る）
    try "check_pak_load.py の自己テスト" selftest "${pl[@]}" --self-test "$AMI/dist/ami_ropeway.pak"
  fi
fi

[ -n "${GITHUB_ACTIONS:-}" ] && echo "::endgroup::"
if [ "${#failures[@]}" != 0 ]; then
  CUR_STEP=""  # 一覧は on_exit が出す
  exit 1
fi
echo "== AMI の検査はすべて通った${PART:+（$PART の側だけ）}${SKIPPED_HEADLESS:+（画面を出さない本体での pak の読み込みは飛ばした）}"
