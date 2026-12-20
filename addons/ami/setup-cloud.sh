#!/usr/bin/env bash
# クラウドの Claude Code（Claude Code on the web）で、AMI の check.sh が使う道具を前もって入れる。
# 環境のセットアップスクリプト（root で流れる）から呼ぶ。何度流しても同じ結果になる（入っている物は取り直さない）。
#   bash addons/ami/setup-cloud.sh
# 入れる物（版は ci.env）: apt の開発用ライブラリ（画面を出さない本体のビルド用）、Pillow・numpy、ruff（uvx の取り置き）、
#   TOOLS_DIR（既定は ~/.cache/simutrans-addon-dev/ci-tools。check.sh と同じ）の dat_linter・makeobj・画面を出さない本体。
#   makeobj は /usr/local/bin にもリンクする（AGENTS.md の「makeobj は PATH にある」）。
# Blender とゲームは入れない。
set -euo pipefail

AMI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$AMI/../.." && pwd)"
set -a; . <(grep -E '^[A-Z_]+=' "$AMI/ci.env" | tr -d '\r'); set +a
TOOLS_DIR="${TOOLS_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/simutrans-addon-dev/ci-tools}"

step() { echo "== [setup-cloud] $1"; }

step "apt の開発用ライブラリ"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q build-essential pkg-config libbz2-dev libpng-dev zlib1g-dev libzstd-dev

step "Pillow $PILLOW・numpy $NUMPY"
python3 -m pip install -q --break-system-packages "Pillow==$PILLOW" "numpy==$NUMPY"

step "ruff $RUFF（uvx の取り置き）"
uvx "ruff@$RUFF" --version

step "dat_linter $DAT_LINTER"
bash "$ROOT/tools/ci/setup-dat-linter.sh" "$DAT_LINTER" "$TOOLS_DIR/dat_linter"

step "makeobj $MAKEOBJ"
mo_dir="$TOOLS_DIR/makeobj/${MAKEOBJ//[:\/]/_}"
bash "$ROOT/tools/ci/setup-makeobj.sh" "$MAKEOBJ" "$mo_dir"
ln -sfn "$mo_dir/makeobj" /usr/local/bin/makeobj
{ makeobj || true; } | head -1

step "画面を出さない本体 $HEADLESS_SIM"
bash "$ROOT/tools/ci/setup-headless-sim.sh" "$HEADLESS_SIM" "$TOOLS_DIR/headless-sim/${HEADLESS_SIM//[:\/]/_}"

step "済んだ"
