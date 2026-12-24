#!/usr/bin/env bash
# クラウドの Claude Code で、ゲームを仮想の画面で起動し、見本を敷いて 1 枚撮る（#1243）。先に setup-cloud-game.sh を流す。
# 使い方（addons/ami で）:
#   bash ingame/cloud_shot.sh <敷く nut> <出力.png>
#   bash ingame/cloud_shot.sh ingame/cloud_sample.nut /tmp/shot.png
# 敷く nut は run_squirrel で 1 回流す（敷いて、gui.jump で撮る場所へ飛ぶ所まで書く）。返り値を出力する。
# 地図は tools/ci/pak_names_scenario/empty-16x16.sve（16 四方・平ら）。pak は今の src/ から組んだ dist/ami.pak（PAK で差し替えられる）。
# 画面の明るさは固定する（昼と夜の切り替えを止める）。DAYNIGHT_LEVEL=4 で夜（夜に光る色が点き切る。ingame/game_lib.sh と同じ決まり）。
# 環境変数: CLOUD_GAME_DIR（setup-cloud-game.sh と同じ）・PORT（既定 47500）・PAK・SCREEN（既定 1280x800）・DAYNIGHT_LEVEL（0〜9。既定 0 = 昼）
# 毎回 settings.xml の無い写しで起動する（本体は settings.xml の記録で、使用状況を外へ送るため）。
set -euo pipefail

nut="${1:?敷く nut が要る}"
out="${2:?出力の png が要る}"
AMI="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT="$(cd "$AMI/../.." && pwd)"
GAME="${CLOUD_GAME_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/simutrans-addon-dev/cloud-game}"
PORT="${PORT:-47500}"
SCREEN="${SCREEN:-1280x800}"
DAYNIGHT_LEVEL="${DAYNIGHT_LEVEL:-0}"
[[ "$DAYNIGHT_LEVEL" =~ ^[0-9]$ ]] || { echo "DAYNIGHT_LEVEL は 0〜9 の整数: $DAYNIGHT_LEVEL" >&2; exit 2; }

[ -x "$GAME/sim" ] || { echo "ゲームが無い: $GAME（先に bash addons/ami/setup-cloud-game.sh）" >&2; exit 1; }
[ -f "$nut" ] || { echo "nut が無い: $nut" >&2; exit 1; }
if [ -z "${PAK:-}" ]; then
  (cd "$AMI" && python3 -X utf8 pack/build.py)
  PAK="$AMI/dist/ami.pak"
fi

run="$(mktemp -d)"
game=""
# 止めるのは自分が起動した写しのゲームだけ（コマンドが写しの sim で始まる物。xvfb-run 自身は含めない）。
# 終わったのを確かめてから写しを消す（動いている間はログなどを書き足すので、消し切れない）
sim_alive() { pgrep -f "^$run/sim " > /dev/null; }
cleanup() {
  if [ -n "$game" ]; then
    pkill -f "^$run/sim " 2> /dev/null || true
    for _ in $(seq 1 20); do sim_alive || break; sleep 0.5; done
    pkill -9 -f "^$run/sim " 2> /dev/null || true
    wait "$game" 2> /dev/null || true
  fi
  rm -rf "$run"
}
trap cleanup EXIT
cp -r "$GAME/." "$run/"
rm -f "$run/settings.xml"
# 同じキーが 2 つあると本体は先の行を使うので、明るさは先頭に足す（docs/reference/render-tools-quirks.md の 8.2.2）
{ printf 'daynight_level = %s\n' "$DAYNIGHT_LEVEL"; cat "$run/config/simuconf.tab"; printf '\nday_night_shift = 0\n'; } > "$run/config/simuconf.tab.new"
mv -f "$run/config/simuconf.tab.new" "$run/config/simuconf.tab"
mkdir -p "$run/addons/pak128" "$run/save"
cp "$PAK" "$run/addons/pak128/ami.pak"
cp "$ROOT/tools/ci/pak_names_scenario/empty-16x16.sve" "$run/save/"

mcp() { timeout 60 python3 "$GAME/mcp_client.py" --port "$PORT" "$@"; }
# 同じポートで別のゲームが動いていると、敷設と撮影がそちらに向くので、起動の前に確かめる
if mcp --timeout 5 --run-squirrel "return 1;" > /dev/null 2>&1; then
  echo "ポート $PORT で既にゲームが動いている（PORT を替える）" >&2; exit 1
fi

(cd "$run" && exec xvfb-run -a -s "-screen 0 ${SCREEN}x24" "$run/sim" -use_workdir -singleuser -objects pak128/ -addons -nosound -nomidi \
  -lang en -screensize "$SCREEN" -load empty-16x16 -mcp-port "$PORT" -debug 3 > "$run/game.log" 2>&1) &
game=$!

up=0
for _ in $(seq 1 60); do
  # 読み込み中もポートは開くので、接続できたかでなく、返り値が返ったかで待つ
  mcp --timeout 5 --run-squirrel "return 1;" 2> /dev/null | python3 -X utf8 "$AMI/ingame/mcp_result.py" > /dev/null && { up=1; break; }
  kill -0 "$game" 2> /dev/null || break  # 落ちたら待たない
  sleep 2
done
[ "$up" = 1 ] || { echo "ゲームが起動しなかった" >&2; tail -20 "$run/game.log" >&2; exit 1; }

# nut の誤り（{"error":…}）と空の応答は mcp_result.py が 1 にする
mcp --timeout 30 --run-squirrel "$(cat "$nut")" | python3 -X utf8 "$AMI/ingame/mcp_result.py"
sleep 3
mcp --timeout 30 --capture "$(realpath -m "$out")"
# 使用状況を外へ送っていないことを出力でも確かめる（tools/ci/check_pak_load.py と同じ印）。ゲームは終わりの trap で閉じる
if grep -q "sent query:" "$run/game.log" || ! grep -q "statistics log is not send\." "$run/game.log"; then
  echo "使用状況を送らない印が出ていないか、送った（settings.xml の扱いを確かめる）" >&2
  exit 1
fi
