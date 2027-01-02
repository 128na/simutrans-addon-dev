#!/bin/bash
# 検証用のフォルダの写しでゲームを 1 台起動し、見本を流して開いたままにする。撮る・閉じるも同じスクリプトで行う（#119）。
# ゲームは work/game/<PORT>/ の写し（GAME_DIR の exe・dll・設定・pak128・addons と保存データ）に、AMI の pak（PAK）と EXTRA_PAKS を足して起動する。
# GAME_DIR には書き込まない。EXTRA_TEXTS に訳のファイル（*.tab）を渡すと、写しの addons/pak128/text/ に入れる。
# 道具の窓を日本語の名前で撮る例: EXTRA_TEXTS=release/text/ja_ami.tab SAVE=flat_512_left_v64 を付けて起動する（flat_512_left_v64 は年代設定が無いので、年で隠れる物も一覧に出る）
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=47300 NUT=ingame/sidewalk_struct.nut bash ingame/game.sh   … 起動して NUT を流す
#   PORT=47300 NUT=<見本> bash ingame/game.sh RUN                                         … 動いているゲームに NUT を流す
#   PORT=47300 OUT=work/x SPOTS="名前:x:y 名前:x:y" bash ingame/game.sh CAPTURE             … 等倍（ZOOM）で場所ごとに撮る
#     ZOOM は gui.set_zoom の番号（3 が等倍。小さいほど寄り、4 からは縮小）。開いた道具の窓を撮るときは、CAPTURE は移動で窓が閉じるので、mcp の --capture を直に使う
#   PORT=47300 bash ingame/game.sh STOP                                                    … 閉じて写しを消す
# 同じ PORT で別の地図のゲームが動いていて起動を断ったら、その後の RUN・CAPTURE も断る（#2226）。閉じるか、SAVE=<動いている地図> を付ける
# SPOTS の x:y は地図の絶対のタイル座標（NUT の原点 OX・OY からの相対ではない。原点から (dx, dy) の所は OX+dx:OY+dy）。
# OX を渡して敷いた場所（SNOW=1 も）を撮るときは、SPOTS の x もずらした後の値にする
# OX を渡す（SNOW=1 も）NUT には、行頭の local OX = <数>; と function gz(x)（置き場の高さを返す関数）が要る。
# 無ければ敷く前に止める（OX を使わない NUT には要らない）
# 季節の絵を撮るときは MONTH=<1〜12>（1 = 1 月）を付ける。起動・RUN は NUT を流した後、CAPTURE は撮る前に、その月まで早送りする
# （ingame/month_wait.py。過ぎた月なら翌年まで。MONTH_TIMEOUT 秒〔既定 900〕でならなければ失敗）。指定しなければ月は進めない。
# 早送りの間は車両が走り、市があれば建物が建て替わり、年も変わる（README の「導入と検証」）
# 道路の見本（road_sample.nut）は ROAD_NAMES="ami_road_expressway"・CLIMATES="snow" で種類・気候を絞れる（空白区切り。既定は全部）
# NUT の中の行頭の「local OX = <数>;」は、OX を渡すとその値に置き換える（降雪側に同じ見本を敷くとき）
# 降雪側は x=512 から東の台地（高さ 8。#696）。塗らなくても雪になる。SNOW=1 は OX（渡さなければ、NUT の行頭の local OX に 512 を足した値）で
# 降雪側に敷く。行頭の local OX の無い NUT では止まる
#   ほかの ingame/ のスクリプトと同じ形の STOP=1・RUN=1・CAPTURE=1（環境変数）も同じに扱う（#326。以前は環境変数の STOP=1 を見ずに
#   起動の側へ進み、ゲームが止まらなかった。#208）。PORT が無いと何もせずに止まる
PORT=${PORT:?PORT を指定する（閉じるときも、起動したときと同じ PORT を渡す）}
MODE=${1:-}
if [ -z "$MODE" ]; then
  for m in STOP RUN CAPTURE; do [ "${!m:-}" = 1 ] && MODE=$m && break; done
fi
INGAME=$(cd "$(dirname "$0")" && pwd)
cd "$INGAME/.." || exit 1  # アドオンのディレクトリ（work/ と相対のパスはここから）
WORK="work/game/$PORT"
source "$INGAME/nut_lib.sh"
source "$INGAME/game_lib.sh"  # 起動・停止・MCP のコマンド M（#243）
GAME_TAG=game

script_of() {
  snow_env_check || exit 1
  local exprs=() ox=$OX
  if [ "$SNOW" = 1 ] && [ -z "$ox" ]; then
    ox=$(sed -n 's/^local OX = \([0-9]*\);.*/\1/p' "$1")
    [ -n "$ox" ] || { echo "SNOW=1 は、行頭に local OX = <数>; のある NUT だけに効く: $1" >&2; exit 1; }
    ox=$((ox + 512))
  fi
  if [ "$SNOW" = 1 ] && [ "$ox" -lt 512 ]; then
    echo "SNOW=1 の OX は降雪側の台地（512 以上）にする（OX=$ox は温暖側。SNOW=1 だけなら NUT の OX に 512 を足す）" >&2; exit 1
  fi
  if [ -n "$ox" ]; then
    local e; e=$(nut_ox_expr "$1" "$ox") || exit 1
    # 温暖側のずらしでも gz を求める（nut_ox_expr が gz を見るのは台地の側だけ。#928）
    grep -qE '^function gz\(x\)' "$1" || { echo "OX を使う（OX・SNOW=1）には、NUT の行頭に function gz(x)（置き場の高さを返す関数。手本は ingame/sidewalk_struct.nut）が要る: $1" >&2; exit 1; }
    exprs+=("$e")
  fi
  # 道路の見本の絞り込み（#208）: ROAD_NAMES="ami_road_general ..."・CLIMATES="temperate snow"
  if [ -n "$ROAD_NAMES$CLIMATES" ]; then
    case "$1" in *road_sample.nut) ;; *) echo "ROAD_NAMES・CLIMATES は road_sample.nut だけに効く: $1" >&2; exit 1 ;; esac
  fi
  if [ -n "$ROAD_NAMES" ]; then
    [[ "$ROAD_NAMES" =~ ^[A-Za-z0-9_\ ]+$ ]] || { echo "ROAD_NAMES は英数字・_・空白だけ" >&2; exit 1; }
    local rl; rl=$(printf '"%s", ' $ROAD_NAMES); exprs+=("s/^local ROADS = .*/local ROADS = [${rl%, }];/")
  fi
  if [ -n "$CLIMATES" ]; then
    local ol="" c; for c in $CLIMATES; do
      case "$c" in temperate) ol+="[20, 20, 0], " ;; snow) ol+="[532, 20, 1], " ;; *) echo "CLIMATES は temperate・snow（空白区切り）: $c" >&2; exit 1 ;; esac
    done
    [ -n "$ol" ] || { echo "CLIMATES が空" >&2; exit 1; }
    exprs+=("s/^local ORIGINS = .*/local ORIGINS = [${ol%, }];/")
  fi
  nut_script "$1" "${exprs[@]}"
}

[ "$MODE" = STOP ] || month_env_check || exit 1  # STOP は MONTH を読まないので、残っていても閉じる
month_to() {
  [ -z "${MONTH:-}" ] && return 0
  python -X utf8 "$INGAME/month_wait.py" --port "$PORT" --month "$MONTH" --timeout "${MONTH_TIMEOUT:-900}"
}

# 絞り込みの値が不正なら、ゲームを起動する前に止める（script_of の中の exit は $(...) では効かない）
[ -n "$NUT" ] && { script_of "$NUT" > /dev/null || exit 1; }

case "$MODE" in
  "") ;;
  STOP|RUN|CAPTURE) ;;
  *) echo "game.sh の引数は STOP・RUN・CAPTURE か、無し（起動）: $MODE" >&2; exit 1 ;;
esac
# 同じ PORT で別のゲームが動いているときの起動は断られる。続けて流す RUN・CAPTURE が別の地図で走らないように（#2226）、
# 起動した地図（1 行目 SAVE、2 行目 SAVE_FILE）を $WORK/.save に控え、違う地図か分からない地図の起動を断ったら $WORK/.refused を残す
# （どちらも STOP と次の起動で消える）
same_map_check() {
  local name= file= same=
  [ -f "$WORK/.save" ] && { name=$(sed -n 1p "$WORK/.save"); file=$(sed -n 2p "$WORK/.save"); }
  if [ -n "${SAVE:-}${SAVE_FILE:-}" ]; then
    same=1
    [ -z "${SAVE:-}" ] || [ "$SAVE" = "$name" ] || same=
    [ -z "${SAVE_FILE:-}" ] || [ "$SAVE_FILE" = "$file" ] || same=
  fi
  if [ -f "$WORK/.refused" ]; then
    [ -n "$same" ] && { rm -f "$WORK/.refused"; return 0; }
    local how="閉じる（PORT=$PORT bash ingame/game.sh STOP。ほかの場所で起動したゲームは起動した側で閉じるか PORT を替える）"
    [ -z "$name" ] || how="$how か、動いている地図 $name で続けるなら SAVE=$name を付ける"
    echo "[game] 直前の起動（地図 $(cat "$WORK/.refused")）は、ポート $PORT で別のゲーム（地図 ${name:-不明}）が動いていて断った。流さない。$how" >&2
    return 1
  fi
  [ -z "$name" ] || [ -z "${SAVE:-}${SAVE_FILE:-}" ] || [ -n "$same" ] ||
    { echo "[game] ポート $PORT のゲームの地図は $name（指定は ${SAVE_FILE:-$SAVE}）。流さない" >&2; return 1; }
}
case "$MODE" in RUN|CAPTURE) same_map_check || exit 1 ;; esac

case "$MODE" in
  STOP) game_stop || exit 1; echo "[game] stopped"; exit 0 ;;
  RUN) echo "$($M --run-squirrel "$(script_of "${NUT:?NUT を指定する}" | guard_nut)" --timeout 300)"; month_to || exit 1; exit 0 ;;
  CAPTURE)
    OUT=${OUT:-work/game_shots}; ZOOM=${ZOOM:-3}; mkdir -p "$OUT"
    # 大文字と小文字だけが違う名前（a3 と A3）は Windows で同じファイルになり、後の絵が前を上書きする（#2105）。撮る前に止める
    dup=$(for spot in ${SPOTS:?SPOTS を指定する}; do printf '%s\n' "${spot%%:*}"; done | tr 'A-Z' 'a-z' | sort | uniq -d | tr '\n' ' ')
    [ -z "$dup" ] || { echo "SPOTS の名前が重なる（大文字と小文字の違いは同じファイルになる）: $dup" >&2; exit 1; }
    # 前の回の絵とも比べる（#2226）。まったく同じ名前は撮り直しなので上書きする
    clash=$(for spot in $SPOTS; do n=${spot%%:*}.png; for f in "$OUT"/*; do b=${f##*/}; [ "${b,,}" = "${n,,}" ] && [ "$b" != "$n" ] && printf '%s（撮る名前は %s） ' "$b" "$n"; done; done)
    [ -z "$clash" ] || { echo "OUT に大文字と小文字だけが違うファイルがある（上書きになる）: $clash" >&2; exit 1; }
    month_to || exit 1
    for spot in ${SPOTS:?SPOTS を指定する}; do
      IFS=: read n x y <<< "$spot"
      $M --run-squirrel "$(jump_nut "$x" "$y" "$ZOOM")" > /dev/null 2>&1
      sleep "${WAIT:-1}"
      $M --capture "$OUT/$n.png" > /dev/null 2>&1 && echo "[capture] $OUT/$n.png"
    done
    # 撮っている間に次の月へ進んでいたら失敗にする
    [ -z "${MONTH:-}" ] || python -X utf8 "$INGAME/month_wait.py" --port "$PORT" --month "$MONTH" --check || exit 1
    exit 0 ;;
esac

PAK=${PAK:-dist/ami.pak}
map=$(game_defaults; printf '%s\n%s' "$SAVE" "${SAVE_FILE:-}") || exit 1
want=${map%%$'\n'*}
if ! game_start "$PAK=ami.pak" ${EXTRA_PAKS:-}; then
  if game_up "$PORT"; then
    # 落ちた・窓を閉じた後の控えは信じない（この写しのゲームが動いていなければ、動いている地図は分からない）
    game_alive "$WORK" || rm -f "$WORK/.save"
    if [ "$(cat "$WORK/.save" 2> /dev/null)" != "$map" ]; then
      mkdir -p "$WORK" && printf '%s\n' "$want" > "$WORK/.refused"
      echo "[game] 起動していない。指定の地図は $want。続けて RUN・CAPTURE を流しても、断る" >&2
    fi
  fi
  exit 1
fi
printf '%s' "$map" > "$WORK/.save"
[ -n "$NUT" ] && echo "$($M --run-squirrel "$(script_of "$NUT" | guard_nut)" --timeout 300)"
month_to || { echo "[game] 月を進められなかった。ゲームは開いたまま（PORT=$PORT bash ingame/game.sh STOP で閉じる）" >&2; exit 1; }
exit 0
