#!/bin/bash
# 配布の zip に入れる置き方の画像（release/guide/*.png。#544）を撮り直す。手順の表と注記は ingame/guide.py。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/guide.sh [名前...]
# 名前（release/guide/ のファイル名から .png を除いた物）を渡すと、その画像だけを撮り直す。無ければ全部。
# 場面の図（field・onsen ほか。#1965）の名前は ingame/guide_scene.py の表にあり、ingame/guide_scene.sh が撮る。
# ゲームは ingame/game.sh の写し（work/game/<PORT>/）で起動し、撮り終えたら閉じる。撮った生の画面は work/guide/。
# 画面の大きさは guide.py の画素の位置の値と組なので、変えない。
# 撮る間にマウスがゲームの窓の上にあると、タイルのカーソルが写り込む。撮った画像を開いて、写っていれば撮り直す。
PORT=${PORT:?PORT を指定する}
cd "$(dirname "$0")/.." || exit 1
mkdir -p work/guide
# 名前を、場面の図と手順の図に分ける。知らない名前は、手順の図の側（guide.py）が止める
scene_names=$(python -X utf8 ingame/guide_scene.py names) || exit 1
scene_names=${scene_names//$'\r'/}
steps=(); scenes=()
for n in "$@"; do
  if [[ " $scene_names " == *" $n "* ]]; then scenes+=("$n"); else steps+=("$n"); fi
done
[ $# -eq 0 ] && scenes=($scene_names)
# 知らない名前が混ざっていたら、場面の図を撮って上書きする前に止める
if [ ${#steps[@]} -gt 0 ]; then
  python -X utf8 ingame/guide.py nut work/guide/names.nut "${steps[@]}" > /dev/null || { echo "[guide] 場面の図の名前: $scene_names"; exit 1; }
fi
if [ ${#scenes[@]} -gt 0 ]; then
  PORT=$PORT bash -o igncr ingame/guide_scene.sh "${scenes[@]}" || exit 1
  [ $# -gt 0 ] && [ ${#steps[@]} -eq 0 ] && exit 0
fi
set -- "${steps[@]}"
# パイプでつなぐと終了コードが後ろのコマンドのものになる（#775）ので、CR はシェルで落とす
spots=$(python -X utf8 ingame/guide.py nut work/guide/guide.nut "$@") || exit 1
spots=${spots//$'\r'/}
[ -n "$spots" ] || { echo "[guide] 撮る場所が無い"; exit 1; }
rm -f work/guide/*.png  # 名前の確かめ（guide.py nut）で止まるときは、前に撮った生の画面を残す
trap 'PORT=$PORT bash -o igncr ingame/game.sh STOP' EXIT
# 地図は ingame/ の既定（flat_1024_left_3）でなく、前の平らな地図を使う。既定の地図は地面を上げると気候が変わり、斜張橋の手順の
# 上げた地面が周りと違う模様の草になる（#740）。
# ゲームが出力を握るので、$(...) やパイプで受けずにファイルに向ける
SAVE=${SAVE:-flat_512_left_v64} PORT=$PORT GAME_ARGS="-screensize 1600x900" NUT=work/guide/guide.nut bash -o igncr ingame/game.sh > work/guide/lay.log 2>&1
res=$(cat work/guide/lay.log)
echo "$res"
case $res in
  *'"result":"ok"'*) ;;
  *) echo "[guide] 敷けなかった所がある"; exit 1 ;;
esac
PORT=$PORT OUT=work/guide SPOTS="$spots" bash -o igncr ingame/game.sh CAPTURE || exit 1
python -X utf8 ingame/guide.py draw work/guide "$@"
