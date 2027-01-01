#!/bin/bash
# ingame/ のスクリプトが source する、ゲームの起動・停止の共通部分（#243）。
# 検証用のフォルダ（GAME_DIR）の写し（work/…/<PORT>/）でゲームを起動し、閉じて写しを消す。GAME_DIR には書き込まない。
# 写しには exe・dll・設定・pak128・addons・保存データを写し、AMI の pak（addons/pak128/ami*.pak）は外してから、渡した pak だけを入れる。
# 起動の前に必ず strip_usage_log.sh で settings.xml の使用状況の送信用の記録を空にする（#235）。昼夜の切り替えは止める（画面の明るさをそろえる）。
#
# 使い方: スクリプトで PORT を決めてから `source "$(dirname "$0")/game_lib.sh"`（MCP のクライアントの場所 MCP_CLIENT と、MCP のコマンド M も決まる）。
#   WORK=work/<名前>/$PORT          … 写しの置き場（アドオンのディレクトリからの相対でよい）
#   trap game_cleanup EXIT; trap 'exit 130' INT TERM    … 終わりに（GAME_KEEP=1 でないとき）、このスクリプトが起動したゲームだけ閉じる
#   game_start "dist/ami.pak=ami.pak" extra.pak …       … 写しを作って起動し、MCP が応えるまで待つ。pak は「元」か「元=入れる名前」
#   game_stop                                           … 写しの中のゲームだけ閉じて、写しを消す（STOP=1 の呼び出しでも使う）。
#                                                         ジャンクションが外せないときは消さずに 1（game_start も同じ。game_remove）
# 環境変数（既定は v64_3_1 の検証。親の AGENTS.md の「Simutrans 本体の検証環境の使い分け」）:
#   GAME_DIR  … 必須（検証用のフォルダ。pak_dev）。絶対パスは既定に書かない
#   EXE       … 既定 sim-WinGDI64-OTRPv64_3_1.exe（保存形式は v64 と同じ。フォークの試し版 OTRPv64_3.exe は別の物）
#   SAVE      … 既定 flat_1024_left_3（1024 四方・左側通行。x=0〜507 は温暖で高さ 0、x=512〜1022 は降雪の高さの台地で高さ 8、
#                間の x=508〜511 と y=0 は坂。#696）。カタログの保存データは SAVE=ami_catalog
#   SAVE_FILE … GAME_DIR の外の保存データを開くときの場所（写しには $SAVE.sve の名前で入る。save_compare.sh。#1107）
#   SETTINGS  … 写しに入れる設定（GAME_DIR の中のファイル名。既定 settings.xml.v64。settings.xml はフォークの試し版 OTRPv64_3.exe の形）
#   GAME_ARGS … ゲームに足す引数（例: -screensize 2560x1400）
#   DAYNIGHT_LEVEL … 画面の暗さ 0〜9（昼夜の切り替えは止めたまま固定する）。4 で夜（夜に光る色が点き切る）。
#                無いときは SETTINGS の値のまま。効き方は docs/reference/render-tools-quirks.md の 8.2.2
#   CONF_LINES … 写しの config/simuconf.tab の先頭に足す行（撮影だけの設定。例: show_names = 0）
#   EXTRA_TEXTS … 写しの addons/pak128/text/ に入れる訳のファイル（*.tab。空白区切り）
#   GAME_LOG… ゲームの標準出力・エラーの書き先（既定は捨てる）。相対パスは起動するときの場所から数える（game.sh などはアドオンのフォルダ）
#   GAME_WAIT … 起動を待つ回数（2 秒おき。既定 60）
#   GAME_TAG  … メッセージの先頭の名前（既定 game）
#   COPY_DIRS … 写すフォルダ（既定 config font themes text script music pak128 addons）
#   GAME_KEEP=1 … 画面に出して起動し（呼び方によっては最前面に出る）、game_cleanup で閉じない（開いたままにする）。
#                 無いときは最小化して起動する。開いたままのスクリプトの画面を見るときは、タスクバーから戻す
#   NO_SETTINGS=1 … game_copy で settings.xml を写さない（sample_parallel.sh が台ごとに写す）
#   PAKSET    … 地面などの元になる pak のフォルダ名（GAME_DIR の中。既定 pak128）。-objects と addons/<PAKSET>/ に使う
#   PAKSET_SRC … 渡すと、写しの <PAKSET>/ を写さず、この場所へのジャンクション（読むだけ）にする。大きい pak セットを写さないため。
#                写しを消すときは、先にジャンクションだけを外す（rm -rf が元の中身を消さないように。game_remove）
#
# Linux（GitHub Actions とクラウド。配る前の検査。#1369）: OS で道を分け、Windows の道は変えない。
#   GAME_DIR は setup-cloud-game.sh --check が作るフォルダ（EXE の既定は sim）。保存データが GAME_DIR/save/ に無ければ ingame/maps/ の控えを使う。
#   設定のファイルは要らない（SETTINGS のファイルがあれば写し、送信用の記録を空にする）。検査に効く値は次で決まる:
#     自由に建てられることと左側通行（土台の保存データの値）、昼夜を止めること（day_night_shift = 0。Windows と同じ）、
#     使用状況を送らないこと（settings.xml が無ければ記録も無い。起動の後に simu.log の印で確かめ、違えば起動の失敗にする）
#   Xvfb の仮想の画面（SCREEN。既定 1280x800）で動かす。GAME_LOG_DIR を渡すと、写しを消す前に simu.log をそこへ残す。
#   GAME_OS=linux・windows … 道の選び（既定は uname で決める。単体テストが Windows の道を Linux で確かめるために使う）
_GL_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
if [ -z "${GAME_OS:-}" ]; then case $(uname -s) in Linux) GAME_OS=linux ;; *) GAME_OS=windows ;; esac; fi
game_linux() { [ "$GAME_OS" = linux ]; }
if game_linux; then declare -A _GL_RUN; fi  # ポート → 起動した写し（Linux だけ）
source "$_GL_DIR/mcp_client.sh" || return 1
[ -n "${PORT:-}" ] && M="python -X utf8 $MCP_CLIENT --port $PORT"

game_defaults() {
  GAME_DIR=${GAME_DIR:?GAME_DIR に検証用のフォルダを指定する（pak_dev の場所は親の AGENTS.md）}
  if game_linux; then EXE=${EXE:-sim}; else EXE=${EXE:-sim-WinGDI64-OTRPv64_3_1.exe}; fi
  SAVE=${SAVE:-flat_1024_left_3}
  SETTINGS=${SETTINGS:-settings.xml.v64}
}

# jump_nut <x> <y> <倍率>: タイル (x, y) の地面の高さへ飛ぶ squirrel。降雪側の台地は高さ 8（#696）で、平らな地図では 0 になる
jump_nut() {
  echo "gui.close_all_windows(); gui.set_zoom($3); gui.jump(coord3d($1, $2, square_x($1, $2).get_ground_tile().z)); return 1;"
}

# game_up <ポート>: MCP が応えるか
game_up() { timeout 20 python -X utf8 "$MCP_CLIENT" --port "$1" --timeout 5 --run-squirrel "return 1;" > /dev/null 2>&1; }

# game_settings <写し>: 設定を写して、使用状況の送信用の記録を空にする
game_settings() {
  if [ -f "$GAME_DIR/$SETTINGS" ]; then
    cp "$GAME_DIR/$SETTINGS" "$1/settings.xml" && chmod u+w "$1/settings.xml" || return 1
  fi
  bash "$_GL_DIR/strip_usage_log.sh" "$1/settings.xml" || return 1
}

# game_junction <リンク> <元>: ディレクトリのジャンクションを作る
game_junction() {
  if game_linux; then ln -s "$(realpath "$2")" "$1"; return; fi
  MSYS2_ARG_CONV_EXCL="*" cmd.exe /c mklink /J "$(cygpath -w "$1")" "$(cygpath -w "$2")" > /dev/null
}

# game_copy <写し> [pak …]: 写しを作る（起動はしない）。pak は「元」か「元=入れる名前」
game_copy() {
  local dir=${1:?写しの場所を渡す} p src dest d; shift
  game_defaults
  case ${DAYNIGHT_LEVEL:-} in
    '' | [0-9]) ;;
    *) echo "[${GAME_TAG:-game}] DAYNIGHT_LEVEL は 0〜9 の整数にする: $DAYNIGHT_LEVEL" >&2; return 1 ;;
  esac
  mkdir -p "$dir/save" || return 1
  if game_linux; then cp "$GAME_DIR/$EXE" "$dir/" || return 1
  else cp "$GAME_DIR/$EXE" "$GAME_DIR"/*.dll "$dir/" || return 1; fi
  for d in ${COPY_DIRS:-config font themes text script music ${PAKSET:-pak128} addons}; do
    if [ -n "${PAKSET_SRC:-}" ] && [ "$d" = "${PAKSET:-pak128}" ]; then
      [ -d "$PAKSET_SRC" ] || { echo "[${GAME_TAG:-game}] PAKSET_SRC が無い: $PAKSET_SRC" >&2; return 1; }
      game_junction "$dir/$d" "$PAKSET_SRC" || return 1
      continue
    fi
    [ -d "$GAME_DIR/$d" ] && { cp -r "$GAME_DIR/$d" "$dir/" || return 1; }
  done
  mkdir -p "$dir/addons/${PAKSET:-pak128}" "$dir/config" || return 1
  rm -f "$dir"/addons/${PAKSET:-pak128}/ami*.pak  # 検証用のフォルダに古い AMI の写しがあっても、二重に読まない
  printf '\nday_night_shift = 0\n' >> "$dir/config/simuconf.tab"
  if [ -n "${DAYNIGHT_LEVEL:-}" ]; then
    # 同じキーが 2 つあると本体は先の行を使うので、先頭に足す（docs/reference/render-tools-quirks.md の 8.2.2）
    { printf 'daynight_level = %s\n' "$DAYNIGHT_LEVEL"; cat "$dir/config/simuconf.tab"; } > "$dir/config/simuconf.tab.new" &&
      mv -f "$dir/config/simuconf.tab.new" "$dir/config/simuconf.tab" || return 1
  fi
  if [ -n "${CONF_LINES:-}" ]; then
    # 撮影だけの設定（"キー = 値" を改行で並べる。例: show_names = 0）。同じキーは先の行が効くので、先頭に足す
    { printf '%s\n' "$CONF_LINES"; cat "$dir/config/simuconf.tab"; } > "$dir/config/simuconf.tab.new" &&
      mv -f "$dir/config/simuconf.tab.new" "$dir/config/simuconf.tab" || return 1
  fi
  src=${SAVE_FILE:-$GAME_DIR/save/$SAVE.sve}
  if game_linux; then
    [ -n "${SAVE_FILE:-}" ] || [ -f "$src" ] || src=$_GL_DIR/maps/$SAVE.sve
    # 既定のフォント（prop.fnt）に日本語が無い。config/ の方に書いた fontname は本体が元に戻すので、写しの直下に置く（simmain.cc）
    if [ -f "$dir/font/m+10r.bdf" ]; then echo 'fontname = font/m+10r.bdf' > "$dir/simuconf.tab" || return 1; fi
  fi
  cp "$src" "$dir/save/$SAVE.sve" || return 1
  [ -n "${NO_SETTINGS:-}" ] || game_settings "$dir" || return 1
  # 訳のファイル（EXTRA_TEXTS。addons/pak128/text/<言語>_<名前>.tab。本体は名前の先頭 2 文字で言語を決める: dataobj/translator.cc）
  for p in ${EXTRA_TEXTS:-}; do mkdir -p "$dir/addons/${PAKSET:-pak128}/text" && cp "$p" "$dir/addons/${PAKSET:-pak128}/text/$(basename "$p")" || return 1; done
  for p in "$@"; do
    src=${p%%=*}; dest=$(basename "$src"); [ "$src" = "$p" ] || dest=${p#*=}
    [ -f "$src" ] || { echo "[${GAME_TAG:-game}] pak が無い: $src" >&2; return 1; }
    cp "$src" "$dir/addons/${PAKSET:-pak128}/$dest" || return 1
  done
}

# game_launch <写し> <ポート>: 写しの中の exe を MCP つきで起動する（待たない）。
# 最小化・非アクティブで起動して、ユーザーが使っている窓から最前面を奪わない（launch_min.py。#654）。GAME_KEEP=1 は画面に出して起動する
game_launch() {
  local args=(-objects ${PAKSET:-pak128}/ -addons -load "$SAVE" -mcp-port "$2" ${GAME_ARGS:-})
  local log=${GAME_LOG:-/dev/null}
  case $log in [/\\]* | [A-Za-z]:*) ;; *) log=$PWD/$log ;; esac  # 写しへ cd する前の場所から数える（#754）
  [ "$log" = /dev/null ] || mkdir -p "$(dirname "$log")"  # 書き先のフォルダが無いと、ゲームが起動しない
  if game_linux; then
    local dir screen=${SCREEN:-1280x800}; dir=$(cd "$1" && pwd -P) || return 1
    _GL_RUN[$2]=$dir
    case " ${GAME_ARGS:-} " in *" -debug "*) ;; *) args+=(-log 1 -debug 3) ;; esac  # game_no_usage_log が simu.log を読む
    (cd "$dir" && setsid xvfb-run -a -s "-screen 0 ${screen}x24" "$dir/$EXE" -use_workdir -singleuser -nosound -nomidi -lang ja \
      -screensize "$screen" "${args[@]}" > "$log" 2>&1 < /dev/null &)
    return 0
  fi
  if [ -n "${GAME_KEEP:-}" ]; then
    (cd "$1" && "./$EXE" "${args[@]}" > "$log" 2>&1 &)
  else
    (cd "$1" && python -X utf8 "$_GL_DIR/launch_min.py" "./$EXE" "${args[@]}" > "$log" 2>&1)
  fi
}

# game_wait <ポート>: MCP が応えるまで待つ（GAME_WAIT 回、2 秒おき）。応えなければ 1。
# 応えたら画面の外を 1 回クリックする。最小化の起動では左上の道具の帯の吹き出しが撮影に写るので、何も押さずに消す
# （#654。docs/reference/render-tools-quirks.md の 8.2.2）
game_wait() {
  if game_linux; then game_wait_linux "$1"; return; fi
  local i
  for i in $(seq 1 "${GAME_WAIT:-60}"); do
    if game_up "$1"; then
      timeout 20 python -X utf8 "$MCP_CLIENT" --port "$1" --run-squirrel "gui.click(-10000000, -10000000); return 1;" 2>&1 | grep -q '"result":"1' \
        || echo "[${GAME_TAG:-game}] 画面の外のクリックに失敗した（撮影に吹き出しが写ることがある。ポート $1）" >&2
      sleep 1
      return 0
    fi
    sleep 2
  done
  echo "[${GAME_TAG:-game}] ゲームが起動しなかった（ポート $1）" >&2
  return 1
}

# game_pids <写し>: 写しの中の exe で動いているプロセスの番号（Linux。コマンドの文字でなく、実行ファイルの場所で見分ける）
game_pids() {
  local dir p exe; dir=$(cd "$1" 2> /dev/null && pwd -P) || return 0
  for p in /proc/[0-9]*; do
    exe=$(readlink "$p/exe" 2> /dev/null) || continue
    case $exe in "$dir"/*) echo "${p#/proc/}" ;; esac
  done
}

# game_no_usage_log <写し>: 使用状況を送っていないことを simu.log の印で確かめる（tools/ci/check_pak_load.py と同じ印）
game_no_usage_log() {
  if grep -aq "sent query:" "$1/simu.log" || ! grep -aq "statistics log is not send\." "$1/simu.log"; then
    echo "[${GAME_TAG:-game}] 使用状況を送らない印がログに無いか、送った（$1/simu.log）" >&2
    return 1
  fi
}

# game_wait_linux <ポート>: 読み込みの途中でもポートは開くので、返り値が返るまで待つ。ゲームが落ちたら待たずに 1
game_wait_linux() {
  local i seen= dir=${_GL_RUN[$1]:?game_launch を先に呼ぶ}
  for i in $(seq 1 "${GAME_WAIT:-60}"); do
    if timeout 20 python -X utf8 "$MCP_CLIENT" --port "$1" --timeout 5 --run-squirrel "return 1;" 2> /dev/null | grep -q '"result": *"\?1'; then
      game_no_usage_log "$dir"; return
    fi
    grep -aq "^FATAL ERROR" "$dir/simu.log" 2> /dev/null && break  # 知らせの窓を出したまま終わらない
    if [ -n "$(game_pids "$dir")" ]; then seen=1
    elif [ -n "$seen" ] || [ "$i" -gt 5 ]; then break; fi
    sleep 2
  done
  echo "[${GAME_TAG:-game}] ゲームが起動しなかった（ポート $1）" >&2
  tail -n 20 "$dir/simu.log" >&2
  return 1
}

# game_kill <写し>: 写しの中の exe で動いているものだけを止める（ポートを開く前のゲームも含む）
game_kill() {
  if game_linux; then
    local i pids; pids=$(game_pids "$1")
    [ -n "$pids" ] && kill $pids 2> /dev/null
    for i in $(seq 1 20); do pids=$(game_pids "$1"); [ -n "$pids" ] || return 0; command sleep 0.5; done
    kill -9 $pids 2> /dev/null
    return 0
  fi
  local win; win=$(cd "$1" 2> /dev/null && pwd -W) || return 0
  powershell.exe -NoProfile -Command "\$d = '$win'.Replace('/', '\') + '\'; Get-Process | Where-Object { \$_.Path -and \$_.Path.StartsWith(\$d, 'OrdinalIgnoreCase') } | Stop-Process -Force" > /dev/null 2>&1
}

# game_alive <写し>: 写しの中の exe が動いているか
game_alive() {
  if game_linux; then [ -n "$(game_pids "$1")" ]; return; fi
  local win; win=$(cd "$1" 2> /dev/null && pwd -W) || return 1
  powershell.exe -NoProfile -Command "\$d = '$win'.Replace('/', '\') + '\'; if (-not (Get-Process | Where-Object { \$_.Path -and \$_.Path.StartsWith(\$d, 'OrdinalIgnoreCase') })) { exit 1 }" > /dev/null 2>&1
}

# game_unlink_all <置き場>: 置き場の下の 2 段まで（<置き場>/*/<PAKSET> など）にあるジャンクションを、すべて外す。
# 台ごとの写しを持つ置き場（sample_parallel.sh）の rm -rf の前に呼ぶ。MSYS ではジャンクションは -L で見分けられる。
# 外せずに残った物があれば 1（そのときは rm -rf しない。元の pak を守る）
game_unlink_all() {
  local d left=0
  for d in "$1"/* "$1"/*/*; do
    [ -L "$d" ] || continue
    [ -L "${d%/*}" ] && continue  # 外せずに残ったジャンクションの先（元のフォルダ）の中の物は、触らない
    if game_linux; then rm -- "$d" 2> /dev/null || true
    else MSYS2_ARG_CONV_EXCL="*" cmd.exe /c rmdir "$(cygpath -w "$d")" > /dev/null 2>&1 || true; fi
    [ -L "$d" ] && { echo "[${GAME_TAG:-game}] ジャンクションを外せない: $d" >&2; left=1; }
  done
  return $left
}

# game_remove <置き場>: ジャンクションを外してから、置き場を消す。1 つでも外せなければ、何も消さずに 1（元の pak を守る。#1276）。
# 写しを含むフォルダは、必ずこれで消す（PAKSET を替えた前の回の残りも、game_unlink_all が名前によらず外す）
game_remove() {
  game_unlink_all "$1" || { echo "[${GAME_TAG:-game}] ジャンクションが残っているので消さない: $1" >&2; return 1; }
  rm -rf "$1"
}

# game_start [pak …]: PORT のゲームを WORK の写しで起動する。同じポートで別のゲームが動いていたら何もせず 1
game_start() {
  : "${WORK:?WORK に写しの置き場を決める}"
  game_up "$PORT" && { echo "[${GAME_TAG:-game}] ポート $PORT で既にゲームが動いている（PORT を替えるか、そのゲームを閉じる）" >&2; return 1; }
  game_remove "$WORK" || return 1
  _GL_OWN=1
  game_copy "$WORK" "$@" || { game_stop; return 1; }
  game_launch "$WORK" "$PORT"
  game_wait "$PORT" || { game_stop; return 1; }
}

# game_stop: WORK の写しの中のゲームだけ閉じて、写しを消す
game_stop() {
  : "${WORK:?WORK に写しの置き場を決める}"
  game_kill "$WORK"
  if game_linux && [ -n "${GAME_LOG_DIR:-}" ] && [ -f "$WORK/simu.log" ]; then
    mkdir -p "$GAME_LOG_DIR" && cp "$WORK/simu.log" "$GAME_LOG_DIR/${GAME_TAG:-game}.log"
  fi
  sleep 1
  game_remove "$WORK"
}

# game_cleanup: trap 用。GAME_KEEP=1 なら開いたままにする。game_start に着手する前（別のゲームが動いていたとき）は何もしない
game_cleanup() {
  [ -n "${GAME_KEEP:-}" ] && return 0
  [ -n "${_GL_OWN:-}" ] && game_stop
  return 0
}
