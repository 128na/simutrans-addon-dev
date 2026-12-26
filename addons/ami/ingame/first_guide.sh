#!/bin/bash
# 配布の zip の「はじめての敷き方」の画像（release/guide/first.png。#1497）を撮り直す。場面は ingame/first_guide.nut、組み方は ingame/first_guide.py。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/first_guide.sh
# 撮る間にマウスがゲームの窓の上にあると、タイルのカーソルが写り込む。撮った画像を開いて、写っていれば撮り直す。
PORT=${PORT:?PORT を指定する}
cd "$(dirname "$0")/.." || exit 1
mkdir -p work/first_guide
rm -f work/first_guide/*.png
trap 'PORT=$PORT bash -o igncr ingame/game.sh STOP' EXIT
# 地面を上げる場面があるので、ingame/guide.sh と同じく気候が変わらない平らな地図を使う
# ゲームが出力を握るので、$(...) やパイプで受けずにファイルに向ける
SAVE=${SAVE:-flat_512_left_v64} PORT=$PORT GAME_ARGS="-screensize 1600x900" NUT=ingame/first_guide.nut bash -o igncr ingame/game.sh > work/first_guide/lay.log 2>&1
res=$(cat work/first_guide/lay.log)
echo "$res"
case $res in
  *'"result":"ok"'*) ;;
  *) echo "[first_guide] 敷けなかった所がある"; exit 1 ;;
esac
# 名前は first_guide.py の panels の 1 列目と同じにする（名前で対応する）
PORT=$PORT OUT=work/first_guide SPOTS="track:110:100 crossing:110:130 station:110:161 viaduct:112:190 road:110:220" bash -o igncr ingame/game.sh CAPTURE || exit 1
python -X utf8 ingame/first_guide.py work/first_guide
