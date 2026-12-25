#!/usr/bin/env bash
# クラウドの Claude Code（Claude Code on the web）で、ゲームの画面を撮る（ingame/cloud_shot.sh）ための物を用意する（#1243）。
# 撮るセッションが、要るときだけ流す（root。apt と makeobj は毎回確かめ、本体・pak128 は用意済みなら作り直さない）。検査だけの作業には要らないので、setup-cloud.sh からは呼ばない。
#   bash addons/ami/setup-cloud-game.sh
#   bash addons/ami/setup-cloud-game.sh --check   # 配る前の検査（pack/release_check.py。#1369）の用。本体と pak128 を手元に近い版（ci.env の CHECK_SIM・CHECK_PAK128_URL）にし、置き場も分ける（cloud-game-check）
# 作る物（CLOUD_GAME_DIR。既定は ~/.cache/simutrans-addon-dev/cloud-game）: 画面を持つ OTRP 本体（BACKEND=sdl2。版は ci.env の HEADLESS_SIM と同じ
#   コミット。Xvfb の仮想の画面で動かす）、本体のテーマと言語、pak128（ci.env の PAK128_URL）、MCP のクライアント。本体は改修しない。
set -euo pipefail

AMI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$AMI/../.." && pwd)"
set -a; . <(grep -E '^[A-Z0-9_]+=' "$AMI/ci.env" | tr -d '\r'); set +a
CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/simutrans-addon-dev"
TOOLS_DIR="${TOOLS_DIR:-$CACHE/ci-tools}"
case "${1:-}" in
  "") name=cloud-game ;;
  --check) name=cloud-game-check; HEADLESS_SIM="$CHECK_SIM"; PAK128_URL="$CHECK_PAK128_URL" ;;
  *) echo "引数は --check だけ: $1" >&2; exit 2 ;;
esac
GAME="${CLOUD_GAME_DIR:-$CACHE/$name}"
ref="${HEADLESS_SIM#otrp:}"
stamp="$ref $PAK128_URL $(sha1sum "${BASH_SOURCE[0]}" | cut -c1-12)"  # ci.env の版とこのスクリプトが変われば作り直す

step() { echo "== [setup-cloud-game] $1"; }

[ "$(uname -s)" = Linux ] || { echo "Linux（クラウド）だけで使う。手元のゲームの確認は親フォルダの決まりの検証環境を使う" >&2; exit 1; }

step "apt の Xvfb・SDL2・開発用ライブラリ"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q build-essential pkg-config libbz2-dev libpng-dev zlib1g-dev libzstd-dev libsdl2-dev xvfb xauth unzip

step "makeobj $MAKEOBJ"
mo_dir="$TOOLS_DIR/makeobj/${MAKEOBJ//[:\/]/_}"
bash "$ROOT/tools/ci/setup-makeobj.sh" "$MAKEOBJ" "$mo_dir"
ln -sfn "$mo_dir/makeobj" /usr/local/bin/makeobj

if [ -x "$GAME/sim" ] && [ "$(cat "$GAME/.stamp" 2> /dev/null)" = "$stamp" ]; then
  step "用意済みのものを使う（$GAME）"
  exit 0
fi

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

step "本体 $ref を BACKEND=sdl2 でビルド"
git init -q "$work/src"
git -C "$work/src" fetch -q --depth 1 https://github.com/128na/simutrans "$ref"
git -C "$work/src" checkout -q FETCH_HEAD
printf 'BACKEND = sdl2\nOSTYPE = linux\nCOLOUR_DEPTH = 16\nDEBUG = 0\nMSG_LEVEL = 3\nOPTIMISE = 1\nMULTI_THREAD = 1\nUSE_ZSTD = 1\nUSE_FREETYPE = 0\n' > "$work/src/config.default"
make -C "$work/src" -j"$(nproc)" > "$work/make.log" 2>&1 || { tail -40 "$work/make.log" >&2; exit 1; }

step "テーマと言語"
sed 's#\.\./makeobj pak#makeobj pak#' "$work/src/themes.src/build_themes.sh" > "$work/themes.sh"
(cd "$work/src/themes.src" && bash "$work/themes.sh" > "$work/themes.log" 2>&1) || { tail -20 "$work/themes.log" >&2; exit 1; }
# 言語は translator.simutrans.com から取る。取れなくても撮影はできるので、止めずに知らせる
(cd "$work/src" && timeout 120 bash get_lang_files.sh > "$work/lang.log" 2>&1) || echo "言語の取得に失敗した（英語の既定のまま続ける）" >&2

step "pak128"
curl -sSfL --retry 3 --max-time 600 -o "$work/pak128.zip" "$PAK128_URL"
unzip -q "$work/pak128.zip" -d "$work/pak"
ground="$(find "$work/pak" -name ground.Outside.pak | head -1)"
[ -n "$ground" ] || { echo "pak128 の中に ground.Outside.pak が無い: $PAK128_URL" >&2; exit 1; }

step "$GAME"
rm -rf "$GAME"
mkdir -p "$GAME"
cp -r "$work/src/simutrans/." "$GAME/"
cp "$work/src/build/default/sim" "$GAME/sim"
cp -r "$(dirname "$ground")" "$GAME/pak128"
cp "$work/src/.agents/skills/simutrans-mcp-gui-debug/scripts/mcp_client.py" "$GAME/mcp_client.py"
echo "$stamp" > "$GAME/.stamp"

step "済んだ"
