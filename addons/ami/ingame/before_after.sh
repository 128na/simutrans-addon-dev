#!/bin/bash
# 前後を撮る共通のスクリプト（#197）: カタログの保存データ（ami_catalog.sve）を、指定した pak の組で起動し、決まった座標を等倍（拡大率 3）で撮る。
# 前の pak と後の pak を別の PAKDIR で 2 回流せば、同じ位置・同じ拡大率の前後の画像になる。
# 使い方（アドオンのディレクトリで。pak は dist/ から別の場所に写しておく。後の分を撮る前に build.py が dist/ を上書きするため）:
#   mkdir -p work/ba/before && cp dist/ami.pak dist/ami_rail_old.pak work/ba/before/            # 前（直す前にビルドした pak）
#   PAKDIR=work/ba/before OUT=work/ba/before_shots PORT=47200 bash ingame/before_after.sh        # 既定の座標（下の SPOTS）を撮る
#   PAKDIR=work/ba/after OUT=work/ba/after_shots PORT=47200 SPOTS_FILE=my_spots.txt bash ingame/before_after.sh
#   前後を一度に撮る（#227）: PAKDIR の代わりに PAKDIR_BEFORE と PAKDIR_AFTER を渡す。OUT/before・OUT/after に撮り（同じ PORT で順に 2 回起動する）、
#     OUT/pairs/<名前>.png に前後を横に並べる（ingame/ba_pairs.py）。
#   PAKDIR_BEFORE=work/ba/before PAKDIR_AFTER=work/ba/after OUT=work/ba/shots PORT=47200 LAYOUTS_FILE=layouts.txt SPOTS_FILE=spots.txt bash ingame/before_after.sh
#   LAYOUTS_FILE（敷き方。1 行 1 つ。# で始まる行は飛ばす）: 「NUT の相対パス  OX  OY  SNOW  [名前=値 …]」。NUT の行頭の
#     「local OX = …;」「local OY = …;」「local SNOW = …;」（「local OX = 0, OY = 0;」の 1 行の形も可）を置き換えて、ゲームに流す
#     （ORIGINS の一覧を持つ見本は、自分の原点に敷くので OX・OY の列は効かない）（SNOW は、その行のある crossing_sample.nut の区画 M の有無だけに効く。見本は降雪に塗らない。#696）。
#     平らな地図のカタログでは、地形を上げ下げする敷き方は降雪側のそのタイルが温暖に戻る（塗り直さない）。
#     「名前=値」は、NUT の行頭の「local 名前 = …;」の右辺を値に置き換える（値に空白・/・& を入れない。sed の置き換えに使うため。例: W=way_desc_x("ami_road_general")）。
#     NUT に該当する「local 名前 = …;」の行が無いと警告する（置き換わらないので）。
#     例: ingame/crossing_sample.nut 30 620 9 / ingame/crossing_sample.nut 542 620 0
#     NUT の戻りは全文を出し、OUT/layouts.log にも書く。スクリプトのエラー・応答が無いときは、撮った後に 1 で終わる（#729）。
#     敷いた後は、建物・駅の工事中の絵が消える（5000 ticks）まで待ってから撮る。
#   WAIT_NUT（任意。squirrel のファイル）: 撮る前に、1 を返すまで約 1 秒おきに流し直す（上限 WAIT_TIMEOUT 秒。既定 120）。車両が駅に着くのを待つ、など
#     場面ごとの条件を書く。例（x=38 に車両がいるまで）: foreach (c in world.get_convoy_list()) if (c.get_pos().x == 38) return 1; return 0;
#   前後を並べるときは、違う画素の数も出る（ba_pairs.py。OUT/pairs/diff.tsv）。
#   SPOTS_FILE（撮る場所。1 行 1 か所）: 「名前 x y [cx0 cy0 cx1 cy1]」。後ろの 4 つは、並べる画像で切り抜く範囲（撮った画面の画素の座標。
#     左上が原点、画面は 704×560）。切り抜きは差分から自動で探さず、座標で決める。切り抜きは最近傍で CROP_SCALE（既定 6）倍にする。
#     座標は ami_catalog.sve（1024 四方）のもの。game.sh の既定の地図（flat_1024_left_3）で敷いた見本の座標とは違うので流用しない（README の「カタログ」）。
# 環境変数: PAKDIR（必須。ami.pak と ami_rail_old.pak がある場所。PAKS で名前を替える）、OUT（必須）、PORT（必須。STOP=1 で閉じるときも、起動したときと同じ値）、GAME_DIR（既定
#   検証用のフォルダ。必須）、EXE（既定 sim-WinGDI64-OTRPv64_3_1.exe）、SAVE（既定 ami_catalog）、ZOOM（既定 3）、SPOTS_FILE（1 行 1 か所:
#   名前 x y。# で始まる行は飛ばす）。
# ゲームは work/ba_game/<PORT>/ の写し（GAME_DIR の exe・dll・設定 settings.xml.v64 と pak128 などに、PAKDIR の pak だけを足す）で起動し、
# 撮り終えたら閉じて写しを消す（このスクリプトが起動したゲームだけ）。GAME_DIR には書き込まない。
# 降雪側は温暖側の x に 512 を足した所（カタログの決まり）。画面の撮影（--capture）は 704×560 で、上の道具の帯が写る
OUT=${OUT:?OUT を指定する}; PORT=${PORT:?PORT を指定する（閉じるときも、起動したときと同じ PORT を渡す）}
if [ -n "$PAKDIR_BEFORE$PAKDIR_AFTER" ]; then  # 前後を一度に撮る（#227）。自分を 2 回呼び、撮り終えたら並べる
  [ -n "$PAKDIR_BEFORE" ] && [ -n "$PAKDIR_AFTER" ] || { echo "[ba] PAKDIR_BEFORE と PAKDIR_AFTER を両方渡す"; exit 1; }
  me=$(cd "$(dirname "$0")" && pwd)
  rm -rf "$OUT/pairs"
  for side in before after; do
    eval "pd=\$PAKDIR_$(echo $side | tr a-z A-Z)"
    PAKDIR_BEFORE= PAKDIR_AFTER= PAKDIR="$pd" OUT="$OUT/$side" bash "$me/before_after.sh" || exit 1
  done
  python -X utf8 "$me/ba_pairs.py" "$OUT" ${SPOTS_FILE:+--spots "$SPOTS_FILE"} --scale "${CROP_SCALE:-6}"
  exit $?
fi
PAKDIR=${PAKDIR:?PAKDIR を指定する}
mkdir -p "$OUT" || exit 1
# 前の実行の画像を、最初に全部は消さない（止まった回の続きを撮れるように。#571）。代わりに次の決まりで、撮れなかった物が撮れたように見えないようにする:
#   - 画像は一時の名前（.<名前>.new.png。先頭が . なので *.png に拾われない）に撮り、撮れたときだけ <名前>.png に置き換える。撮れなかった物は前の画像も消す
#   - 回の途中は OUT/.incomplete がある（最後まで撮れたら消える）。残っているときは、画像の一部が前の回の物
#   - 今回の撮る名前に無い画像（前の回の別の座標の分）は、最後に消す
#   - SKIP_DONE=1 なら、撮り終えた画像（pak・SPOTS_FILE・LAYOUTS_FILE・敷く NUT・WAIT_NUT より新しい）を撮り直さない。ゲーム本体・保存データを替えたときは付けない
if [ "$STOP" != 1 ]; then rm -f "$OUT/.names" "$OUT/.failed" "$OUT/layouts.log" "$OUT"/.*.new.png; : > "$OUT/.incomplete"; fi
SAVE=${SAVE:-ami_catalog}; ZOOM=${ZOOM:-3}  # カタログの保存データ（GAME_DIR/save/ami_catalog.sve。作り方は README の「カタログ」）
PAKS=${PAKS:-"ami.pak ami_rail_old.pak"}
W="work/ba_game/$PORT"; WORK=$W
source "$(dirname "$0")/nut_lib.sh"
source "$(dirname "$0")/game_lib.sh"  # 起動・停止・MCP のコマンド M（#243）
GAME_TAG=ba

# 既定の座標（温暖 / 降雪。カタログの README の表と catalog.py --list の位置。高速道路の分岐など、ほかの所は SPOTS_FILE で渡す）
SPOTS_DEFAULT="t_x4 118 309
s_x4 630 309
t_m6 17 309
s_m6 529 309
t_cwalk 421 211
s_cwalk 933 211"

if [ "$STOP" = 1 ]; then game_stop || exit 1; echo "[ba] stopped"; exit 0; fi

mkdir -p "$OUT"
GAME_WAIT=${GAME_WAIT:-60}
COPY_DIRS="${COPY_DIRS:-config font themes text script music ${PAKSET:-pak128}}"  # addons/<PAKSET> には前後の pak だけを入れる（256 は PAKSET・PAKSET_SRC）
PAKLIST=""; for p in $PAKS; do PAKLIST="$PAKLIST $PAKDIR/$p"; done

for p in $PAKLIST; do [ -f "$p" ] || { echo "[ba] pak が無い: $p（PAKDIR・PAKS を確かめる）" >&2; exit 1; }; done
[ -z "$SPOTS_FILE" ] || [ -f "$SPOTS_FILE" ] || { echo "[ba] SPOTS_FILE が無い: $SPOTS_FILE" >&2; exit 1; }
[ -z "$LAYOUTS_FILE" ] || [ -f "$LAYOUTS_FILE" ] || { echo "[ba] LAYOUTS_FILE が無い: $LAYOUTS_FILE" >&2; exit 1; }
[ -z "$WAIT_NUT" ] || [ -f "$WAIT_NUT" ] || { echo "[ba] WAIT_NUT が無い: $WAIT_NUT" >&2; exit 1; }
if [ -n "$LAYOUTS_FILE" ]; then  # 敷く NUT が無いと空のスクリプトが流れるので、先に止める
  for nut in $(grep -v '^#' "$LAYOUTS_FILE" | tr -d '\r' | awk 'NF{print $1}'); do [ -f "$nut" ] || { echo "[ba] 敷く NUT が無い: $nut" >&2; exit 1; }; done
fi
if [ -n "$SPOTS_FILE" ]; then SPOTS=$(grep -v '^#' "$SPOTS_FILE"); elif [ -n "$LAYOUTS_FILE" ]; then SPOTS=""; else SPOTS="$SPOTS_DEFAULT"; fi

# 撮り終えた画像か（SKIP_DONE=1 のとき）: 画像があり、pak・SPOTS_FILE・LAYOUTS_FILE・敷く NUT・WAIT_NUT のどれより新しい
[ -n "$(echo "$SPOTS" | grep .)" ] || [ -n "$LAYOUTS_FILE" ] || { echo "[ba] 撮る場所が 0 か所（SPOTS_FILE に行が無い）" >&2; exit 1; }
REFS="$PAKLIST $SPOTS_FILE $LAYOUTS_FILE $WAIT_NUT"
[ -n "$LAYOUTS_FILE" ] && REFS="$REFS $(grep -v '^#' "$LAYOUTS_FILE" | awk 'NF{print $1}' | tr '\n' ' ')"
fresh() { # 名前
  [ "$SKIP_DONE" = 1 ] && [ -f "$OUT/$1.png" ] && [ -z "$(find $REFS -newer "$OUT/$1.png" -print -quit 2>/dev/null)" ]
}
if [ "$SKIP_DONE" = 1 ] && [ -z "$LAYOUTS_FILE" ]; then  # 全部撮り終えていれば、ゲームを起こさない
  todo=$(echo "$SPOTS" | while read -r name x y _; do [ -n "$name" ] && { echo "$name" >> "$OUT/.names"; fresh "$name" || echo "$name"; }; done)
  if [ -z "$todo" ]; then
    echo "[ba] 撮り終えているので飛ばす（SKIP_DONE=1）: $(echo "$SPOTS" | grep -c .) か所"
    for f in "$OUT"/*.png; do [ -e "$f" ] || continue; grep -qxF "$(basename "$f" .png)" "$OUT/.names" || { rm -f "$f"; echo "[ba] 今回の名前に無い画像を消した: $f"; }; done
    rm -f "$OUT/.incomplete" "$OUT/.names"; echo "[ba] done"; exit 0
  fi
  rm -f "$OUT/.names"
fi
game_start $PAKLIST || exit 1

shot() { # 名前 x y
  echo "$1" >> "$OUT/.names"
  if fresh "$1"; then echo "[ba] 撮り終えているので飛ばす: $OUT/$1.png"; return 0; fi
  timeout 60 $M --run-squirrel "$(jump_nut "$2" "$3" "$ZOOM")" > /dev/null 2>&1; sleep 1
  rm -f "$OUT/.$1.new.png"
  if timeout 60 $M --capture "$OUT/.$1.new.png" > /dev/null 2>&1 && [ -s "$OUT/.$1.new.png" ]; then
    if mv -f "$OUT/.$1.new.png" "$OUT/$1.png"; then echo "[ba] $OUT/$1.png"
      # 撮る前の失敗（敷き方・待ち）がある回の画像は、古い日時にして SKIP_DONE=1 で撮り直させる（#729）
      [ -z "$NOT_READY" ] || touch -d @0 "$OUT/$1.png"
    else rm -f "$OUT/.$1.new.png" "$OUT/$1.png"; echo "[ba] 置き換えられない: $1" >&2; echo "$1" >> "$OUT/.failed"; fi
  else
    rm -f "$OUT/.$1.new.png" "$OUT/$1.png"  # 前の回の画像が撮れたように残らないようにする
    echo "[ba] 撮れない: $1" >&2; echo "$1" >> "$OUT/.failed"
  fi
}

# run_squirrel を流して、戻りを切り詰めずに出す。スクリプトのエラー・応答が無いときは、理由を出して 1（mcp_result.py。#729）
run_nut() { # 秒 スクリプト
  timeout "$(($1 + 20))" $M --run-squirrel "$2" --timeout "$1" < /dev/null 2>&1 | python -X utf8 "$(dirname "$0")/mcp_result.py" | tr -d '\r'
  return "${PIPESTATUS[1]}"
}
ticks() { run_nut 30 'return world.get_time().ticks;'; }
# 敷いた直後の建物・駅は、本体が 5000 ticks のあいだ工事中の敷地の絵を出す（obj/gebaeude.cc の sync_step）。終わるまで待つ（#729）
wait_built() {
  local t0 now end=$((SECONDS + 120))
  t0=$(ticks) && [[ $t0 =~ ^[0-9]+$ ]] || { echo "[ba] ticks が読めない: $t0" >&2; return 1; }
  while [ "$SECONDS" -lt "$end" ]; do
    now=$(ticks) && [[ $now =~ ^[0-9]+$ ]] || { echo "[ba] ticks が読めない: $now" >&2; return 1; }
    [ $((now - t0)) -gt 5100 ] && return 0
    sleep 1
  done
  return 1
}
# WAIT_NUT が 1 を返すまで、約 1 秒おきに流し直す（車両の到着など、場面ごとの条件。#729）
wait_nut() {
  local r end=$((SECONDS + ${WAIT_TIMEOUT:-120}))
  while :; do
    r=$(run_nut 30 "$(sed 's/\r$//' "$WAIT_NUT")") || { echo "[ba] WAIT_NUT: $r" >&2; return 1; }
    [ "$r" = 1 ] && return 0
    [ "$SECONDS" -lt "$end" ] || { echo "[ba] WAIT_NUT が ${WAIT_TIMEOUT:-120} 秒で 1 を返さなかった（最後の戻り: $r）" >&2; return 1; }
    sleep 1
  done
}

if [ -n "$LAYOUTS_FILE" ]; then
  # 敷き方（#227）: NUT の OX・OY・SNOW と、名前=値で渡した行頭の local を置き換えて流す
  grep -v '^#' "$LAYOUTS_FILE" | while read -r nut ox oy snow extra; do
    [ -n "$nut" ] || continue
    split_locals "$nut" > "$W/split.nut"  # 「local OX = 0, OY = 0;」の行は 1 変数 1 行にしてから置き換える（#1255）
    for k in OX OY; do grep -q "^local $k = " "$W/split.nut" || echo "[ba] 警告: $nut に local $k の行が無い（置き換わらない）"; done
    exprs=("s/^local SNOW = .*;/local SNOW = $snow;/" "s/^local OX = .*;/local OX = $ox;/" "s/^local OY = .*;/local OY = $oy;/")
    for kv in $extra; do grep -q "^local ${kv%%=*} = " "$W/split.nut" || echo "[ba] 警告: $nut に local ${kv%%=*} の行が無い（置き換わらない）"; exprs+=("s/^local ${kv%%=*} = .*;/local ${kv%%=*} = ${kv#*=};/"); done
    nut_script "$W/split.nut" "${exprs[@]}" | guard_nut > "$W/run.nut"
    echo "[ba] layout $nut ($ox,$oy)" | tee -a "$OUT/layouts.log"
    r=$(run_nut 280 "$(cat "$W/run.nut")"); s=$?
    echo "$r" | tee -a "$OUT/layouts.log"
    # 無い名前で止まった返り値（先頭の行が missing。guard_nut）も失敗にする
    { [ "$s" = 0 ] && [ "${r%%$'\n'*}" != missing ]; } || echo "layout:$nut($ox,$oy)" >> "$OUT/.failed"
  done
  wait_built || { echo "[ba] 工事中の絵が消えるのを待てなかった（ゲームの時間が進まないか、MCP が応えない）" >&2; echo "wait_built" >> "$OUT/.failed"; }
fi
if [ -n "$WAIT_NUT" ]; then wait_nut || echo "WAIT_NUT" >> "$OUT/.failed"; fi

NOT_READY=; [ -s "$OUT/.failed" ] && NOT_READY=1
echo "$SPOTS" | while read -r name x y _; do [ -n "$name" ] && shot "$name" "$x" "$y"; done
game_stop
for f in "$OUT"/*.png; do  # 今回の名前に無い画像（前の回の別の座標の分）を消す
  [ -e "$f" ] || continue
  grep -qxF "$(basename "$f" .png)" "$OUT/.names" || { rm -f "$f"; echo "[ba] 今回の名前に無い画像を消した: $f"; }
done
if [ -s "$OUT/.failed" ]; then echo "[ba] 失敗した: $(tr '\n' ' ' < "$OUT/.failed")（OUT/.incomplete を残す）" >&2; exit 1; fi
rm -f "$OUT/.incomplete" "$OUT/.names" "$OUT/.failed"
echo "[ba] done"
