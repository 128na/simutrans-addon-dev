#!/bin/bash
# 斜張橋に見せる way（#382）の見本。ingame/stayed.nut を流す。
# ゲームは work/stayed_game/<PORT>/ の写し。GAME_DIR には書き込まない。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=47320 bash ingame/stayed.sh             … 起動して敷く
#   PORT=47320 SNOW=1 bash ingame/stayed.sh                                  … 動いているゲームの降雪側（x+512 の台地）に同じ見本を敷く
#   PORT=47320 CAPTURE=1 OUT=work/stayed/shots bash ingame/stayed.sh         … 区画ごとに撮る（SNOW=1 を足すと降雪側。名前の先頭に snow_）
#   PORT=47320 STOP=1 bash ingame/stayed.sh                                  … 閉じて写しを消す
# ZOOM は gui.set_zoom の値（3 が等倍）。EXTRA_PAKS（空白区切り）の pak は写しにだけ入れる
# 中身は waytype_sample.sh（狭軌・リニア・モノレールと共通）。撮る所は sample_spots.sh の STAYED_SPOTS（sample_parallel.sh と共通）
exec bash "$(dirname "$0")/waytype_sample.sh" stayed
