#!/bin/bash
# 公開ページの景観の見本（#1824）を撮る。ゲームを起動して場面を敷き、撮る月まで進めて全景と寄りを撮り、使った物を集めて閉じる。
# MONTH=<1〜12> で撮る月を替えられる（既定 6 = 夏。テーマが DEFAULT_MONTH を持てばその月。待つのは ingame/month_wait.py。MONTH_TIMEOUT 秒〔既定 900〕でならなければ失敗）。
# 画像の名前は月で変わらないので、公開の画像を夏のまま残すなら、撮った後に gallery/<テーマ>/ を戻す。
# 駅名の札は出さない（show_names = 0）。画像と used.json は gallery/<テーマ>/ に書く（頁は pack/gallery_page.py が作る）。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py の後）:
#   GAME_DIR=<検証用のフォルダ> PORT=47200 bash -o igncr ingame/gallery_shots.sh <テーマ>
# テーマを足すときは、下の case に台本・原点・撮る場所（原点からの相対）・物を集める範囲を足し、gallery/<テーマ>/scene.json を書く。
# 夜の絵を足すテーマは NIGHT_VIEWS・NIGHT_CROPS を持つ（昼を撮った後に閉じ、DAYNIGHT_LEVEL=4 で起動し直して撮る。使った物は昼の画像から集める）。
# SLOW は AGAIN=1 の 2 回目の台本の間に進める速さ（既定 1）。速くするとゲーム内の月が進み、撮る月を過ぎると失敗する（台本を手で流し直すと冬の絵になることがある）。
# 秋の絵を足すテーマは AUTUMN_VIEWS・AUTUMN_CROPS を持つ（撮る月の画像を撮った後、同じゲームを 10 月まで進めて撮る。使った物は先の画像から集める）。
# KEEP=1 は閉じずに残す（場面を直しながら撮り直すとき。閉じるのは bash ingame/game.sh STOP）。夜を撮るテーマで残るのは、夜の場面。
PORT=${PORT:?PORT を指定する}
GAME_DIR=${GAME_DIR:?GAME_DIR に検証用のフォルダを指定する}
INGAME=$(cd "$(dirname "$0")" && pwd)
cd "$INGAME/.." || exit 1
THEME=${1:?テーマの名前を指定する}
source "$INGAME/nut_lib.sh"
month_env_check || exit 1
# MONTH は game.sh に渡さない（渡すと RUN のたびに早送りし、月が過ぎていれば翌年まで進む）
SHOT_MONTH=${MONTH:-}; unset MONTH
AFTER=
case "$THEME" in
  river-station)
    NUT=ingame/station_river_sample.nut; OX=200; OY=200; RECT="-44 -36 52 44"
    # 撮る場所「名前:x:y:倍率」（倍率は 3 が等倍、4 は縮小）と、頁に載せる切り出し「名前:左:上:幅:高さ」
    VIEWS="overview:16:6:4 station:4:6:3 bridge:22:6:3"
    CROPS="overview:0:33:2400:1346 station:600:330:1400:850 bridge:700:330:1400:850" ;;
  village)
    NUT=ingame/village_gallery_sample.nut; OX=200; OY=200; RECT="-44 -44 44 44"
    VIEWS="overview:-6:-2:4 homes:-6:-2:3 tea:9:-4:3"
    CROPS="overview:0:33:2400:1346 homes:500:275:1400:850 tea:500:275:1400:850" ;;
  station-city)   # 赤い屋根の洋風の建物（LOW）は使わず、バスは走らせない
    NUT=ingame/station_city_sample.nut; OX=200; OY=200; RECT="-30 -22 46 42"; SED='s/^local GALLERY = false;/local GALLERY = true;/; s/^local LOW = .*/local LOW = MID;/'; MUST="^local GALLERY = true; ^local LOW = MID;"
    VIEWS="overview:8:10:4 front:10:8:3 park:-8:26:3"
    CROPS="overview:0:33:2400:1290 front:500:275:1400:850 park:500:275:1400:850" ;;
  airport)
    NUT=ingame/airport_international_sample.nut; OX=100; OY=500; RECT="-30 -30 60 40"; SED='s/^local GALLERY = false;/local GALLERY = true;/'; MUST="^local GALLERY = true;"
    # 2 回目の台本（AGAIN=1）で、着陸か離陸の機体が滑走路の東に写るまで時間を進める
    SCREEN=3200x1866; AGAIN=1; RETRY=60; SLOW=4; VIEWS="overview:16:8:4 terminal:13:0:3 stands:8:8:3 cargo:31:5:3"
    NIGHT_VIEWS="night:13:3:3"; NIGHT_CROPS="night:900:508:1400:850"
    CROPS="overview:0:44:3200:1720:2400:1290 terminal:900:508:1400:850 stands:900:508:1400:850 cargo:900:508:1400:850" ;;
  tram-town)
    NUT=ingame/tram_town_gallery_sample.nut; OX=200; OY=200; RECT="-40 -40 40 40"
    VIEWS="overview:4:3:4 station:4:1:3 oldtown:-6:-9:3"
    CROPS="overview:0:33:2400:1346 station:500:275:1400:850 oldtown:500:275:1400:850" ;;
  expwy-interchange)   # 2 回目の台本（AGAIN=1）で、煙が写らないのを確かめる
    NUT=ingame/expwy_interchange_gallery_sample.nut; OX=200; OY=200; RECT="-46 -36 40 36"
    SCREEN=3200x1866; AGAIN=1; RETRY=40; VIEWS="overview:-8:0:3 bridge:12:1:3 ramp:-22:0:3 tunnel:-31:0:3"
    CROPS="overview:0:44:3200:1720:2400:1290 bridge:900:508:1400:850 ramp:900:508:1400:850 tunnel:900:508:1400:850" ;;
  harbor)
    NUT=ingame/harbor_sample.nut; OX=200; OY=300; RECT="-34 -34 44 34"; SED='s/^local GALLERY = false;/local GALLERY = true;/'; MUST="^local GALLERY = true;"
    VIEWS="overview:8:-1:4 quay:8:0:3 shrine:14:-10:3"
    CROPS="overview:0:33:2400:1346 quay:500:275:1400:850 shrine:500:275:1400:850" ;;
  temple-town)
    NUT=ingame/temple_town_sample.nut; OX=100; OY=300; RECT="-40 -34 55 45"; SED='s/^local GALLERY = false;/local GALLERY = true;/'; MUST="^local GALLERY = true;"
    VIEWS="overview:11:10:4 shrine:5:7:3 temple:18:9:3"
    CROPS="overview:0:33:2400:1346 shrine:500:275:1400:850 temple:500:275:1400:850" ;;
  onsen)
    NUT=ingame/mountain_resort_sample.nut; OX=200; OY=200; RECT="-36 -40 55 32"; SED='s/^local GALLERY = false;/local GALLERY = true;/'; MUST="^local GALLERY = true;"
    # 縮小の表示（倍率 4）は木の影の網目がつぶれて黒い丸になるので、大きい画面の等倍で撮って 3/4 に縮める（切り出しの 5・6 番目が縮めた後の大きさ）
    SCREEN=3200x1866; VIEWS="overview:8:0:3 town:4:2:3 shrine:10:-4:3"
    CROPS="overview:0:44:3200:1720:2400:1290 town:900:508:1400:850 shrine:900:508:1400:850" ;;   # 下の端に記録のお知らせの帯が出るので短くする
  bay-town)   # 新交通は全部入りの ami.pak に入らないので足す
    NUT=ingame/bay_town_sample.nut; OX=200; OY=300; RECT="-44 -42 44 34"; export EXTRA_PAKS="dist/ami_guideway.pak"
    AFTER=ingame/bay_town_after.nut
    VIEWS="overview:-1:5:4 station:-12:4:3 shore:8:10:3"
    CROPS="overview:0:33:2400:1346 station:500:275:1400:850 shore:500:275:1400:850" ;;
  valley)   # ロープウェイは全部入りの ami.pak に入らないので足す。2 回目の台本（AGAIN=1）で、ゴンドラを止めた信号機を消してから撮る
    NUT=ingame/valley_gallery_sample.nut; OX=200; OY=200; RECT="-20 -33 50 44"; export EXTRA_PAKS="dist/ami_ropeway.pak"
    POWERLINES='"ami_power_275", "ami_power_66"'   # 敷いた送電線の名前（スクリプトから読めない）
    SCREEN=3200x1866; AGAIN=1; VIEWS="overview:17:1:3 ropeway:17:-3:3 gorge:15:2:3"
    CROPS="overview:0:44:3200:1720:2400:1290 ropeway:1000:625:1200:728 gorge:900:508:1400:850" ;;
  highspeed)   # 2 回目の台本（AGAIN=1）で、列車を止めた信号機を消してから撮る
    NUT=ingame/highspeed_gallery_sample.nut; OX=200; OY=200; RECT="-28 -38 40 32"; AGAIN=1
    VIEWS="overview:6:-3:4 hsr:-13:0:3 embankment:14:1:3 maglev:0:-10:3"
    CROPS="overview:0:33:2400:1290 hsr:500:275:1400:850 embankment:500:275:1400:850 maglev:500:275:1400:850" ;;
  pass)   # 2 回目の台本（AGAIN=1）で、貨物列車をトンネルの口で止めた信号機と、車を止める仮の停留所を消してから撮る
    NUT=ingame/pass_gallery_sample.nut; OX=200; OY=200; RECT="-32 -32 36 36"
    SCREEN=3200x1866; AGAIN=1; VIEWS="overview:2:2:3 railmouth:-9:5:3 roadmouth:6:-7:3"
    CROPS="overview:0:44:3200:1720:2400:1290 railmouth:900:508:1400:850 roadmouth:900:508:1400:850" ;;
  yard)   # 2 回目の台本（AGAIN=1）で、列車が狙った位置に止まったかを確かめる
    NUT=ingame/yard_gallery_sample.nut; OX=200; OY=200; RECT="-44 -44 46 44"
    SCREEN=3200x1866; AGAIN=1; VIEWS="overview:-1:0:3 turntable:-5:-6:3 station:-4:2:3"
    CROPS="overview:0:44:3200:1720:2400:1290 turntable:900:508:1400:850 station:900:508:1400:850" ;;
  canal-town)   # 2 回目の台本（AGAIN=1）で、乗り物を止めた信号機を消し、市が建て替えた所を戻してから撮る
    NUT=ingame/canal_gallery_sample.nut; OX=200; OY=200; RECT="-44 -40 40 40"
    AGAIN=1; VIEWS="overview:-3:3:4 station:9:5:3 canal:0:4:3 river:-17:0:3"
    CROPS="overview:0:33:2400:1346 station:500:275:1400:850 canal:500:275:1400:850 river:500:275:1400:850" ;;
  suburb-road)   # 2 回目の台本（AGAIN=1）で、交差点で信号を待つ車を数える
    NUT=ingame/suburb_road_gallery_sample.nut; OX=200; OY=200; RECT="-40 -38 40 38"
    AGAIN=1; RETRY=40; VIEWS="overview:1:0:4 crossing:-1:1:3 shops:-14:8:3 houses:13:-11:3"
    CROPS="overview:0:33:2400:1290 crossing:500:275:1400:850 shops:500:275:1400:850 houses:500:275:1400:850" ;;
  grade-separation)   # 2 回目の台本（AGAIN=1）で、煙が写らないのを確かめる
    NUT=ingame/grade_separation_gallery_sample.nut; OX=200; OY=200; RECT="-36 -36 40 36"
    SCREEN=3200x1866; AGAIN=1; RETRY=40; VIEWS="overview:1:-2:3 elevated:6:1:3 underpass:-9:-7:3 river:17:1:3"
    CROPS="overview:0:44:3200:1720:2400:1290 elevated:900:508:1400:850 underpass:900:508:1400:850 river:900:508:1400:850" ;;
  park-town)   # 2 回目の台本（AGAIN=1）で、市が建て替えた所を戻し、遊園の奥の道を車が通るのを確かめる
    NUT=ingame/park_town_gallery_sample.nut; OX=200; OY=200; RECT="-34 -34 34 34"; DEFAULT_MONTH=4
    AUTUMN_VIEWS="autumn:0:3:3"; AUTUMN_CROPS="autumn:500:275:1400:850"
    AGAIN=1; RETRY=60; VIEWS="overview:-1:0:4 sakura:-7:0:3 plaza:0:3:3 playground:2:-5:3"
    CROPS="overview:0:33:2400:1290 sakura:500:275:1400:850 plaza:500:275:1400:850 playground:500:275:1400:850" ;;
  *) echo "[gallery] 知らないテーマ: $THEME" >&2; exit 1 ;;
esac
SHOT_MONTH=${SHOT_MONTH:-${DEFAULT_MONTH:-6}}
W=work/gallery/$THEME; OUT=gallery/$THEME; mkdir -p "$W" "$OUT"
export PORT GAME_DIR GAME_ARGS="-screensize ${SCREEN:=2400x1400}" CONF_LINES="show_names = 0"
g() { bash -o igncr ingame/game.sh "$@"; }
running=0
trap '[ "$running" = 1 ] && [ "${KEEP:-}" != 1 ] && g STOP' EXIT
running=1
# 台本の一部を変えて流すテーマ（SED）は写しを作る
if [ -n "${SED:-}" ]; then sed -e "$SED" "$NUT" > "$W/scene.nut" || exit 1
  # sed は一致が無くても成功するので、置き換わったかを見る
  IFS=';' read -ra must <<< "$MUST"
  for m in "${must[@]}"; do grep -q "${m# }" "$W/scene.nut" || { echo "[gallery] 台本の置き換えが外れた: $m" >&2; exit 1; }; done
  NUT=$W/scene.nut
fi
NUT=$NUT g > "$W/lay.log" 2>&1 || { echo "[gallery] 起動に失敗: $W/lay.log" >&2; exit 1; }
# game.sh は敷けなくても終了コード 0 なので、返り値で確かめる
grep -q '"result":"ok' "$W/lay.log" || { echo "[gallery] 敷けなかった物がある: $W/lay.log" >&2; exit 1; }
printf 'debug.set_game_speed(%s); return 1;\n' "${SLOW:-1}" > "$W/slow.nut"
printf 'debug.set_game_speed(0); return 1;\n' > "$W/stop.nut"
wait_month() { python -X utf8 ingame/month_wait.py --port "$PORT" --month "$SHOT_MONTH" --timeout "${MONTH_TIMEOUT:-900}" "$@"; }
# 撮る月まで早送りする（等速に戻して、季節の絵の描き直しも待つ。docs/reference/script-api.md の 15 章）
wait_month || exit 1
# 早送りの間に市が建て替えた所を戻す（テーマが AFTER を持つとき）
if [ -n "${AFTER:-}" ]; then NUT=$AFTER g RUN > "$W/after.log" 2>&1; grep -q '"result":"ok' "$W/after.log" || { echo "[gallery] 建て直しに失敗: $W/after.log" >&2; exit 1; }; fi
sleep 40
NUT=$W/stop.nut g RUN > /dev/null
# 時間を止めた後に台本をもう一度流すテーマ（AGAIN=1）
# RETRY を持つテーマは、check が返る間（待つ車が足りない・煙が写る、など）、時間を 5 秒進めて止め直し、もう一度流す
again() {   # again <ログ>
  for i in $(seq 0 "${RETRY:-0}"); do
    [ "$i" = 0 ] || { NUT=$W/slow.nut g RUN > /dev/null; sleep 5; NUT=$W/stop.nut g RUN > /dev/null; }
    NUT=$NUT g RUN > "$1"
    grep -q '"result":"ok' "$1" && return 0
  done
  return 1
}
if [ "${AGAIN:-}" = 1 ]; then
  again "$W/again.log" || { echo "[gallery] 2 回目の台本が失敗: $W/again.log" >&2; exit 1; }
fi
# 撮れなくても game.sh は終了コード 0 なので、前の回の画像を消しておく（無ければ切り出しで失敗する）
rm -f "$W"/*.png
for v in $VIEWS; do
  IFS=: read n x y z <<< "$v"
  OUT=$W ZOOM=$z SPOTS="$n:$((OX + x)):$((OY + y))" g CAPTURE || exit 1
done
# 撮っている間に次の月へ進んでいたら失敗にする
wait_month --check || exit 1
read x0 y0 x1 y1 <<< "$RECT"
# 使った物は画像に写る物だけ。切り出しごとに [中心, 倍率×100, 切り出し]（倍率の番号 3 は等倍、4 は 3/4 倍）
views=""
for c in $CROPS; do
  IFS=: read cn left top w h _ <<< "$c"
  for v in $VIEWS; do
    IFS=: read n x y z <<< "$v"
    [ "$n" = "$cn" ] || continue
    case $z in 3) f=100 ;; 4) f=75 ;; *) echo "[gallery] 倍率 $z の大きさを足していない" >&2; exit 1 ;; esac
    views="$views[$((OX + x)), $((OY + y)), $f, $left, $top, $w, $h], "
  done
done
sed -e "s/^local X0 = 0;/local X0 = $((OX + x0));/" -e "s/^local Y0 = 0;/local Y0 = $((OY + y0));/" \
  -e "s/^local X1 = 0;/local X1 = $((OX + x1));/" -e "s/^local Y1 = 0;/local Y1 = $((OY + y1));/" \
  -e "s/^local VIEWS = \[\];/local VIEWS = [${views%, }];/" -e "s/^local POWERLINES = \[\];/local POWERLINES = [${POWERLINES:-}];/" -e "s/^local CX = 1200, CY = 700;/local CX = $((${SCREEN%x*} / 2)), CY = $((${SCREEN#*x} / 2));/" ingame/gallery_used.nut > "$W/used.nut"
grep -q "^local CX = $((${SCREEN%x*} / 2)), CY = " "$W/used.nut" || { echo "[gallery] 画面の中心の置き換えが外れた" >&2; exit 1; }
NUT=$W/used.nut g RUN > "$W/used.log" 2>&1
python -X utf8 pack/gallery_page.py --used "$W/used.log" "$THEME" || exit 1
if [ -n "${AUTUMN_VIEWS:-}" ]; then
  python -X utf8 ingame/month_wait.py --port "$PORT" --month 10 --timeout "${MONTH_TIMEOUT:-900}" || exit 1
  sleep 40
  NUT=$W/stop.nut g RUN > /dev/null
  # 進める間に市が建て替えた所を戻す
  if [ "${AGAIN:-}" = 1 ]; then
    again "$W/autumn.log" || { echo "[gallery] 秋の 2 回目の台本が失敗: $W/autumn.log" >&2; exit 1; }
  fi
  for v in $AUTUMN_VIEWS; do
    IFS=: read n x y z <<< "$v"
    OUT=$W ZOOM=$z SPOTS="$n:$((OX + x)):$((OY + y))" g CAPTURE || exit 1
  done
  python -X utf8 ingame/month_wait.py --port "$PORT" --month 10 --check || exit 1
fi
if [ -n "${NIGHT_VIEWS:-}" ]; then
  g STOP
  DAYNIGHT_LEVEL=4 NUT=$NUT g > "$W/night.log" 2>&1 || { echo "[gallery] 夜の起動に失敗: $W/night.log" >&2; exit 1; }
  grep -q '"result":"ok' "$W/night.log" || { echo "[gallery] 夜に敷けなかった物がある: $W/night.log" >&2; exit 1; }
  wait_month || exit 1
  sleep 40
  NUT=$W/stop.nut g RUN > /dev/null
  for v in $NIGHT_VIEWS; do
    IFS=: read n x y z <<< "$v"
    OUT=$W ZOOM=$z SPOTS="$n:$((OX + x)):$((OY + y))" g CAPTURE || exit 1
  done
  wait_month --check || exit 1
fi
python -X utf8 pack/gallery_page.py --crop "$W" "$THEME" $CROPS ${AUTUMN_CROPS:-} ${NIGHT_CROPS:-} || exit 1
