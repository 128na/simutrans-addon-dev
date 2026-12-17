# 撮った画面から Blender の道具で画像を作る（見本の COMPOSE=1）。source して使う。B（Blender の場所）を先に決めておく。

# blender_image <出力.png> <ログ> <Blender の引数 …（--python 道具 -- …）>
# 引数のうち出力でない .png は入力と見て、無ければ理由を出して 1。作れたら「[compose] <出力>」を出して 0（#776）
blender_image() {
  local out=$1 log=$2 a ng=0
  shift 2
  rm -f "$out"  # 作れなかったときに、前回の画像が残らないように
  for a in "$@"; do
    if [[ $a == *.png && $a != "$out" && ! -f $a ]]; then echo "[compose] 入力が無い（撮っていないか、前の段で作れなかった）: $a"; ng=1; fi
  done
  if [ $ng = 0 ]; then
    # --python-exit-code が無いと、道具の中で例外が出ても終了コードは 0（#412）
    "$B" -b --factory-startup --python-exit-code 1 "$@" >> "$log" 2>&1 && [ -f "$out" ] && { echo "[compose] $out"; return 0; }
    echo "[compose] Blender の出力は $log"
  fi
  echo "[compose] 作れない: $out"
  return 1
}
