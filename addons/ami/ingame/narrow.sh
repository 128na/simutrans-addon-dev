#!/bin/bash
# 狭軌の見本（#370）。ingame/narrow.nut を流す。
# ゲームは work/narrow_game/<PORT>/ の写し（GAME_DIR の exe・dll・設定・pak128・addons と保存データ）に AMI の pak を足して起動する。
# GAME_DIR には書き込まない。EXTRA_PAKS（空白区切り）の pak は写しの addons/pak128/ にだけ入れる（動作の確かめに使う狭軌の車両。
# pak128 には狭軌の車両が無い。リポジトリにも GAME_DIR にも置かない）。敷いた後はゲームを開いたままにする（撮るのは CAPTURE=1）。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=47320 EXTRA_PAKS="a.pak" bash ingame/narrow.sh  … 起動して敷く
#   PORT=47320 SNOW=1 bash ingame/narrow.sh                         … 動いているゲームの降雪側（x+512 の台地）に同じ見本を敷く
#   PORT=47320 CAPTURE=1 OUT=work/narrow/shots bash ingame/narrow.sh  … 区画ごとに撮る（SNOW=1 を足すと降雪側。名前の先頭に snow_）
#   PORT=47320 STOP=1 bash ingame/narrow.sh                         … 閉じて写しを消す
# ZOOM は gui.set_zoom の値（3 が等倍）
# 中身は waytype_sample.sh（狭軌・リニア・モノレール・斜張橋で共通）。撮る所は sample_spots.sh の NARROW_SPOTS（sample_parallel.sh と共通）
exec bash "$(dirname "$0")/waytype_sample.sh" narrow
