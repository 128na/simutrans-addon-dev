#!/usr/bin/env bash
# sparse-checkout で取らなかったファイルの場所に、空のファイルを置く（CI の docs-lint・md-links 用。#1278）。
# docs-lint のリンク検査も tools/ci のテストも、画像は在るかだけを見る（中身は読まない）ので、画像を取らなくても、全部取ったときと同じ判定になる。
# 画像を PNG として読むテストは、空のファイルで落ちる。画像の中身を見るテストを足すときは、その画像を sparse-checkout の除外から外す。
#   bash tools/ci/touch-skipped.sh   # リポジトリの直下で流す。手元の全部を取った作業ツリーでは何もしない
# 空にするのは画像だけ。中身を読む検査の対象（md など）が skip-worktree なら、空のまま通さずに止める。
set -euo pipefail

list="$(mktemp)"
trap 'rm -f "$list"' EXIT
git ls-files -t -z | sed -z -n 's/^S //p' > "$list"
n=0
while IFS= read -r -d '' p; do
  case "${p,,}" in
    *.png | *.jpg | *.jpeg | *.gif | *.webp) ;;
    *) echo "touch-skipped: 画像でないファイルが取られていない: $p" >&2; exit 1 ;;
  esac
  [ -e "$p" ] && continue
  d="${p%/*}"
  [ "$d" = "$p" ] || [ -d "$d" ] || mkdir -p "$d"
  : > "$p"
  n=$((n + 1))
done < "$list"
echo "touch-skipped: 空のファイルを $n 個置いた"
