#!/bin/bash
# アイコン・カーソル（#25）をゲームで撮る: 道具のメニュー（鉄道・道路・路面軌道・船）の窓と、道具を選んで地図を押したときのカーソル。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=47200 bash ingame/icon_capture.sh
# ゲームは work/icon_game/<PORT>/ の写しで起動し、GAME_DIR には書き込まない。写しからは AMI のほかのアドオンの pak を外す
# （検証用のフォルダには、古い AMI の写し amib.pak が入っていて、同じ形のアイコンが混ざる）。終わったらゲームを閉じる。
# 撮った画面は OUT（既定 work/icons/）に、menu_<名前>.png（窓の切り抜きを 2 倍）と cursor_<名前>.png（カーソルの辺りを 2 倍）で置く。
# メニューの中の位置は、撮ったメニューの絵と物の icon= の絵を比べて探す（ingame/icon_find.py。#1211）。並びが変わっても直さなくてよい。
# 見つからない・決められないときは止まる。環境変数 CURSORS（"名前:メニュー" の並び。"名前:メニュー:列:行" なら位置を直接使う）で差し替えられる
PORT=${PORT:?PORT に MCP のポートを指定する}
PAK=${PAK:-dist/ami.pak}
OUT=${OUT:-work/icons}
B=${BLENDER:-${SHEET_BLENDER:-blender}}  # Blender の場所（PATH に無ければ BLENDER か SHEET_BLENDER で渡す）
# [ -x ] はフォルダ（アドオンの blender/）も通すので使わない（#764）
command -v "$B" > /dev/null 2>&1 || { echo "[icon] Blender が見つからない: $B（BLENDER か SHEET_BLENDER で渡す）"; exit 1; }
source "$(dirname "$0")/game_lib.sh"   # 起動・停止・MCP のコマンド M（#243）
WORK="work/icon_game/$PORT"
[ -f "$PAK" ] || { echo "[icon] $PAK が無い"; exit 1; }
trap game_cleanup EXIT
trap 'exit 130' INT TERM
mkdir -p "$OUT"
rm -f "$OUT"/menu_*.png "$OUT"/cursor_*.png  # 前回の画像が残って、撮れなかったのに通らないように
GAME_TAG=icon
game_start "$PAK=ami.pak" || exit 1
WORK_WIN=$(cd "$WORK" && pwd -W)
sleep 3
OUT_WIN=$(cd "$OUT" && pwd -W)
TMP="$WORK_WIN/_screen.png"  # 画面の一時ファイル（ゲームの写しと一緒に消える）

crop() {  # crop <入力> <出力> <x0> <y0> <x1> <y1>（2 倍の最近傍）
  "$B" -b --factory-startup --python-expr "
import bpy, numpy as np, sys
i = bpy.data.images.load(r'$1'); w, h = i.size; x = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(x)
x = np.flipud(x.reshape(h, w, 4))[max($4, 0):min($6, h), max($3, 0):min($5, w)].repeat(2, 0).repeat(2, 1)
o = bpy.data.images.new('o', x.shape[1], x.shape[0]); o.pixels.foreach_set(np.flipud(x).ravel())
o.filepath_raw = r'$2'; o.file_format = 'PNG'; o.save()" > /dev/null 2>&1
}

open_menu() {  # open_menu <上の道具の列の x> → 窓の x y w h を出す
  $M --run-squirrel "gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d(40, 40, 0)); return 1;" > /dev/null
  sleep 1
  $M --run-squirrel "gui.click($1, 15); return 1;" > /dev/null
  sleep 1
  $M --run-squirrel 'foreach (w in gui.get_windows()) if (w.top) return w.bounds.x + " " + w.bounds.y + " " + w.bounds.w + " " + w.bounds.h; return "";' |
    python -c "import sys, json; print(json.loads(sys.stdin.read())['result'])"
}

# メニュー: 名前 と 上の道具の列の x
MENUS="rail:145 road:275 tram:240 ship:305"
for e in $MENUS; do
  n=${e%%:*}; tx=${e##*:}
  read wx wy ww wh <<< "$(open_menu "$tx")"
  $M --capture "$TMP" > /dev/null
  crop "$TMP" "$OUT_WIN/menu_$n.png" "$wx" "$wy" $((wx + ww)) $((wy + wh))
  [ -f "$OUT/menu_$n.png" ] || { echo "[icon] menu_$n.png を書けない"; exit 1; }
  echo "[icon] menu_$n.png ($wx,$wy,$ww,$wh)"
done

# カーソル: 名前 と メニュー。道具を選び、窓の外の地図を 1 回押す（way の道具は始点を置き、その上にカーソルの絵が出る）
CURSORS=${CURSORS:-"rail_ballast:rail rail_ballast_base_back:rail rail_ballast_elev_back:rail rail_ballast_bridge:rail
rail_ballast_tunnel:rail rail_slab:rail wall_rail_back:rail wall_rail_twin:rail wall_rail_single_catenary:rail
road_local:road road_general_base_single:road road_expressway_elev_single:road road_general_bridge:road
wall_road_twin:road tram:tram pier_rail:tram pier_rail_gate:tram pier_road:tram sidewalk:ship"}
UNPLACED=$(for e in $CURSORS; do IFS=: read n menu col row <<< "$e"; [ -n "$col" ] || printf '%s:%s ' "$n" "$menu"; done)
FOUND=""
if [ -n "$UNPLACED" ]; then
  FOUND=$("$B" -b --factory-startup --python-exit-code 1 --python ingame/icon_find.py -- "$OUT_WIN" $UNPLACED 2>&1)
  rc=$?
  [ $rc -eq 0 ] || { echo "$FOUND"; echo "[icon] 道具の位置を決められない（上の NG かエラー。物を足した・名前が変わったなら CURSORS を直す）"; exit 1; }
  grep '^\[find\]' <<< "$FOUND"
fi
for e in $CURSORS; do
  IFS=: read n menu col row <<< "$e"
  [ -n "$col" ] || read col row <<< "$(awk -v n="$n" -v m="$menu" '$1 == "[find]" && $2 == n && $3 == m {print $4, $5}' <<< "$FOUND")"
  for m in $MENUS; do [ "${m%%:*}" = "$menu" ] && tx=${m##*:}; done
  read wx wy ww wh <<< "$(open_menu "$tx")"
  $M --run-squirrel "gui.click($((wx + 16 + 32 * col)), $((wy + 37 + 32 * row))); return 1;" > /dev/null
  sleep 1
  $M --run-squirrel "gui.click(660, 490); return 1;" > /dev/null
  sleep 1
  $M --capture "$TMP" > /dev/null
  crop "$TMP" "$OUT_WIN/cursor_$n.png" 560 400 704 540
  [ -f "$OUT/cursor_$n.png" ] || { echo "[icon] cursor_$n.png を書けない"; exit 1; }
  echo "[icon] cursor_$n.png"
done
