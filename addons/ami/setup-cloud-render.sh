#!/usr/bin/env bash
# クラウドの Claude Code（Claude Code on the web）で、Blender の描画（案の見本）に使う物を入れる（#1243）。
# 描くセッションが、要るときだけ流す（root。何度流しても同じ結果になる）。検査だけの作業には要らないので、setup-cloud.sh からは呼ばない。
#   bash addons/ami/setup-cloud-render.sh
# 入れる物: apt の Xvfb と Mesa（画面と GPU の無い所で EEVEE を動かす）、PyPI の bpy（版は ci.env の BPY。Python 3.11 の venv に入れる）、
#   /usr/local/bin/blender（tools/ci/bpy_blender.py の呼び口。画面が無ければ xvfb-run を挟む）。
# 本番の絵は手元の Blender で描く。ここで描いた絵は、縁と影が手元の絵と違う（addons/ami/README.md の「クラウドの Claude Code での描画」）。
set -euo pipefail

AMI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$AMI/../.." && pwd)"
set -a; . <(grep -E '^[A-Z_]+=' "$AMI/ci.env" | tr -d '\r'); set +a
VENV="${BPY_VENV:-${XDG_CACHE_HOME:-$HOME/.cache}/simutrans-addon-dev/bpy-$BPY}"
BIN=/usr/local/bin/blender

step() { echo "== [setup-cloud-render] $1"; }

[ "$(uname -s)" = Linux ] || { echo "Linux（クラウド）だけで使う。手元は README の「必要なもの」の Blender を使う" >&2; exit 1; }
if [ -e "$BIN" ] && ! grep -q bpy_blender.py "$BIN"; then
  echo "$BIN に別の blender がある。消さずに止める" >&2; exit 1
fi

step "apt の Xvfb と Mesa"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q xvfb xauth libgl1 libgl1-mesa-dri libegl1 libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6

step "bpy $BPY（$VENV）"
command -v uv >/dev/null || python3 -m pip install -q --break-system-packages uv
[ -x "$VENV/bin/python" ] || uv venv -q --python 3.11 "$VENV"
uv pip install -q --python "$VENV/bin/python" "bpy==$BPY"

step "$BIN"
cat > "$BIN" <<EOF
#!/bin/sh
# addons/ami/setup-cloud-render.sh が作った呼び口（tools/ci/bpy_blender.py）
export BPY_BLENDER_BIN="$BIN"
if [ -z "\${DISPLAY:-}" ]; then
  exec xvfb-run -a "$VENV/bin/python" "$ROOT/tools/ci/bpy_blender.py" "\$@"
fi
exec "$VENV/bin/python" "$ROOT/tools/ci/bpy_blender.py" "\$@"
EOF
chmod +x "$BIN"
blender --version

step "済んだ"
