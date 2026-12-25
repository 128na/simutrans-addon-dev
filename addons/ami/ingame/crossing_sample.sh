#!/bin/bash
# AMI の踏切の見本（#111）。ingame/crossing_sample.nut を流して 線路 × 道路の組 × 2 向きの踏切を温暖・降雪に敷き、開いた絵と閉じた絵を撮る。
# ゲームは work/crossing_game/<PORT>/ の写し（GAME_DIR の exe・dll・設定・pak128・addons と保存データ）に dist/ami.pak を足して起動する。
# GAME_DIR には書き込まない。敷いた後はゲームを開いたままにする。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=47500 bash ingame/crossing_sample.sh > work/crossing/launch.log
#                                                       … 起動して敷き、[check] の行を出す（出力は管に通さずファイルへ。
#                                                         ゲームを起動した子のシェルが管を持ったままになり、ゲームを閉じるまで終わらない）
#   PORT=47500 CAPTURE=open OUT=work/crossing/shots bash ingame/crossing_sample.sh    … 開いた踏切を撮る（<気候>_<線>_<k>_open.png と、
#                                                         温暖側の区画 M の pak128 の way との組 mixed_<j>_open.png）
#   PORT=47500 TRAIN=1 bash ingame/crossing_sample.sh                                 … 列車を走らせる（crossing_train.nut）
#   PORT=47500 CAPTURE=closed OUT=work/crossing/shots bash ingame/crossing_sample.sh  … 列車が踏切の 1〜3 タイル手前に近づいてきたら撮る（閉じた絵。
#                                                         撮った物は飛ばすので流し直せる。WAIT 秒で打ち切る）
#   COMPOSE=1 OUT=work/crossing/shots bash ingame/crossing_sample.sh                  … 撮った画面を切り出し、気候・線・開閉ごとの格子に並べる
#                                                         （Blender が無い・作れない格子があれば終了コード 1。Blender の出力は <OUT>/../compose.log）
#   JUDGE=1 OUT=work/crossing/shots bash ingame/crossing_sample.sh                    … 撮った画面に AMI の踏切の絵が出ているかを判定する
#                                                         （ingame/crossing_judge.py。AMI どうしの組は全部 AMI、区画 M は MIXED_EXPECT のとおりか。
#                                                         違う物か撮っていない物があれば終了コード 1）
#   PORT=47500 STOP=1 bash ingame/crossing_sample.sh                                  … 閉じて写しを消す
# 並びの値は crossing_sample.nut と同じにする（ORIGINS・START・SP・VX・VY）
ORIGINS="temperate:20:24 snow:532:24"
START=10; SP=6; VX=4; VY=12
# 区画 M（crossing_sample.nut の MIXED。温暖側だけ）: j 番目の踏切は (ox + MX + j * 8, oy + 2)。MX = LEN + 14
# 組の数 N = crossing_sample.nut の TRACKS の数 × ROADS の数（count は nut の 1 行で書いた配列を数える）
# TRACKS_NUT・ROADS_NUT（"…", "…" の並び）を渡すと、nut の TRACKS・ROADS をそれに替えて敷く（撮りたい組だけ。#1346。checkmap_shot.sh --closed）
count() { local v=$1_NUT; if [ -n "${!v:-}" ]; then echo "${!v}"; else grep "^local $1 = " "$(dirname "$0")/crossing_sample.nut"; fi | grep -o '"[^"]*"' | wc -l; }
N=$(($(count TRACKS) * $(count ROADS)))
MX=$((START + N * SP + 4 + 14)); NMIXED=6
# 区画 M の組ごとに出る踏切（ami = AMI の踏切、other = ほかの pak の踏切）。docs/objects/crossing.md の「踏切の作り」に書いた結果（2026-11-21）
MIXED_EXPECT=${MIXED_EXPECT:-"other other ami ami ami ami"}
# 画面（704x536、gui.jump で踏切のタイルへ飛んだとき）のうち、格子に並べる範囲（x0,y0,x1,y1）。踏切のタイルが中ほどに来る
CROP=${CROP:-196,250,456,470}

if [ "$JUDGE" = 1 ]; then
  OUT=${OUT:-work/crossing/shots}
  BLENDER=${BLENDER:-${SHEET_BLENDER:-blender}}
  files=(); want=()
  for o in $ORIGINS; do for line in H V; do for k in $(seq 0 $((N - 1))); do for st in open closed; do
    files+=("$OUT/${o%%:*}_${line}_${k}_${st}.png"); want+=(ami)
  done; done; done; done
  set -- $MIXED_EXPECT
  [ $# = "$NMIXED" ] || { echo "[judge] MIXED_EXPECT の数（$#）が区画 M の組の数（$NMIXED）と違う"; exit 1; }
  j=0
  for e in $MIXED_EXPECT; do files+=("$OUT/mixed_${j}_open.png"); want+=("$e"); j=$((j + 1)); done
  ng=0; have=()
  for i in "${!files[@]}"; do
    if [ -f "${files[$i]}" ]; then have+=("${files[$i]}"); else echo "[judge] 撮っていない: ${files[$i]}"; ng=$((ng + 1)); fi
  done
  declare -A got
  while read -r _ f y v; do got[$f]="$v $y"; done < <("$BLENDER" -b --factory-startup --python ingame/crossing_judge.py -- \
    "$CROP" "${JUDGE_MIN:-20}" "${JUDGE_RED:-40}" "${have[@]}" 2> "$OUT/judge.err" | tr -d '\r' | grep '^\[judge\]')
  [ ${#got[@]} = ${#have[@]} ] || echo "[judge] 判定の出ない画面があった（Blender のエラーは $OUT/judge.err）"
  for i in "${!files[@]}"; do
    f=${files[$i]}; [ -f "$f" ] || continue
    read -r v y <<< "${got[$f]}"
    if [ "$v" != "${want[$i]}" ]; then echo "[judge] NG $f: ${want[$i]} のはずが ${v:-判定なし}（$y）"; ng=$((ng + 1)); fi
  done
  echo "[judge] ${#files[@]} 枚のうち NG $ng"
  [ $ng = 0 ]; exit
fi

if [ "$COMPOSE" = 1 ]; then
  OUT=${OUT:-work/crossing/shots}
  B=${BLENDER:-${SHEET_BLENDER:-blender}}
  # [ -x ] はフォルダ（アドオンの blender/）も通すので使わない（#764）
  command -v "$B" > /dev/null 2>&1 || { echo "[compose] Blender が見つからない: $B（BLENDER か SHEET_BLENDER で渡す）"; exit 1; }
  [ -d "$OUT" ] || { echo "[compose] 撮った画面のフォルダが無い: $OUT"; exit 1; }
  source "$(dirname "$0")/blender_lib.sh"
  LOG="$OUT/../compose.log"
  : > "$LOG"
  rc=0
  for o in $ORIGINS; do
    clim=${o%%:*}
    for line in H V; do
      for st in open closed; do
        files=()
        for k in $(seq 0 $((N - 1))); do files+=("$OUT/${clim}_${line}_${k}_${st}.png"); done
        g="$OUT/../grid_${clim}_${line}_${st}.png"
        blender_image "$g" "$LOG" --python ../../tools/blender/grid.py -- "$g" "$CROP" "$(count TRACKS)" "${files[@]}" || rc=1
      done
    done
  done
  exit $rc
fi

PORT=${PORT:?PORT を指定する}
source "$(dirname "$0")/nut_lib.sh"
source "$(dirname "$0")/game_lib.sh"   # 起動・停止・MCP のコマンド M（#243）
WORK="work/crossing_game/$PORT"


squirrel() { $M --run-squirrel "$1" | sed 's/.*"result":"\(.*\)".*/\1/'; }

if [ "$STOP" = 1 ]; then game_stop || exit 1; echo "[crossing] stopped"; exit 0; fi

if [ "$TRAIN" = 1 ]; then
  echo "$($M --run-squirrel "$(nut_script ingame/crossing_train.nut "s/^local N = [0-9]*;/local N = $N;/" | guard_nut)" --timeout 120)"
  exit 0
fi

# 踏切のタイル: 線 H は (ox + i, oy + 2)、線 V は (ox + VX, oy + VY + i)。i = START + k * SP
tile_of() {  # $1=ox $2=oy $3=線 $4=k
  local i=$((START + $4 * SP))
  if [ "$3" = H ]; then echo "$(($1 + i)) $(($2 + 2))"; else echo "$(($1 + VX)) $(($2 + VY + i))"; fi
}

shoot() {  # $1=x $2=y $3=ファイル
  $M --run-squirrel "$(jump_nut $1 $2 3)" > /dev/null 2>&1
  # 飛んだ直後の 1 回目の撮影は、前に飛んだ場所の画面になることがある（2026-11-21、閉じた絵の 48 枚のうち 8 枚。待ちを 2 秒にしても 3 枚）。
  # 1 回目は捨てて、2 回目を残す
  sleep "${SHOT_WAIT:-1}"
  $M --capture "$3" > /dev/null 2>&1
  sleep 1
  $M --capture "$3" > /dev/null 2>&1 && echo "[capture] $3 ($1,$2)"
}

if [ "$CAPTURE" = open ]; then
  OUT=${OUT:-work/crossing/shots}
  mkdir -p "$OUT"
  for o in $ORIGINS; do
    IFS=: read -r clim ox oy <<< "$o"
    for line in H V; do
      for k in $(seq 0 $((N - 1))); do
        read -r x y <<< "$(tile_of "$ox" "$oy" "$line" "$k")"
        shoot "$x" "$y" "$OUT/${clim}_${line}_${k}_open.png"
      done
    done
  done
  IFS=: read -r _ ox oy <<< "${ORIGINS%% *}"
  for j in $(seq 0 $((NMIXED - 1))); do shoot $((ox + MX + j * 8)) $((oy + 2)) "$OUT/mixed_${j}_open.png"; done
  exit 0
fi

if [ "$CAPTURE" = closed ]; then
  # 4 本の線の列車をまとめて見張り、列車が 1〜3 タイル手前に近づいてきた踏切のうち、まだ撮っていないものを撮る。
  # 踏切は列車が手前で予約してから抜けるまで閉じ、抜けると開く（crossing_logic.cc）。script からは開閉を読めないので、列車の位置で確かめる（#473）:
  #   - 向きは直前に居た場所から見る。通り過ぎて離れていく列車（もう開いている）は撮らない
  #   - 1 回の問い合わせで撮るのは 1 か所（続けて撮ると位置が古くなる）
  #   - 仮の名前で撮り、撮った後もその列車が踏切を通り過ぎていないときだけ _closed.png にする。違えば捨てて、次に近づいたときに撮る
  # 撮った物（ファイルがある物）は飛ばすので、途中で止めても流し直せる。WAIT 秒で打ち切り、撮れなかった物を出す（開いた絵を閉じた名前で残さない）
  OUT=${OUT:-work/crossing/shots}
  mkdir -p "$OUT"
  # 返り値は列車ごとに "<気候>:<線>:<線に沿った座標>"
  sq="local out = \"\"; foreach (c in world.get_convoy_list()) { local q = c.get_pos();"
  for o in $ORIGINS; do
    IFS=: read -r clim ox oy <<< "$o"
    sq="$sq if (q.y == $((oy + 2)) && q.x >= $ox && q.x <= $((ox + START + N * SP + 4))) out += \"${clim}:H:\" + q.x + \" \";"
    sq="$sq if (q.x == $((ox + VX)) && q.y >= $((oy + VY)) && q.y <= $((oy + VY + START + N * SP + 4))) out += \"${clim}:V:\" + q.y + \" \";"
  done
  sq="$sq } return out;"
  declare -A now last dir
  poll() {  # now[<気候>:<線>] に今の座標、dir に直前に動いた向き（+1・-1）を入れる
    local tok key p
    now=()
    for tok in $(squirrel "$sq"); do
      key=${tok%:*}; p=${tok##*:}
      [[ $key == *:[HV] && $p =~ ^[0-9]+$ ]] || continue
      now[$key]=$p
      if [ -n "${last[$key]}" ] && [ "$p" != "${last[$key]}" ]; then dir[$key]=$((p > last[$key] ? 1 : -1)); fi
      last[$key]=$p
    done
  }
  ahead() {  # $1=<気候>:<線> $2=k。列車から踏切までの残りタイル数（進む向きに測る。負なら通り過ぎた）。位置か向きが分からなければ -99
    local o c2 ox oy at
    if [ -z "${now[$1]}" ] || [ -z "${dir[$1]}" ]; then echo -99; return; fi
    for o in $ORIGINS; do IFS=: read -r c2 ox oy <<< "$o"; [ "$c2" = "${1%:*}" ] && break; done
    if [ "${1#*:}" = H ]; then at=$((ox + START + $2 * SP)); else at=$((oy + VY + START + $2 * SP)); fi
    echo $(((at - now[$1]) * dir[$1]))
  }
  end_at=$((SECONDS + ${WAIT:-1500}))
  while [ $SECONDS -lt $end_at ]; do
    left=0
    for o in $ORIGINS; do for line in H V; do for k in $(seq 0 $((N - 1))); do
      [ -f "$OUT/${o%%:*}_${line}_${k}_closed.png" ] || left=$((left + 1))
    done; done; done
    [ $left = 0 ] && { echo "[capture] 全部撮った"; exit 0; }
    poll
    # 撮れる所のうち、残りがいちばん長い（撮る間に通り過ぎにくい）1 か所
    best=0; pick=""
    for key in "${!now[@]}"; do
      for k in $(seq 0 $((N - 1))); do
        [ -f "$OUT/${key%:*}_${key#*:}_${k}_closed.png" ] && continue
        d=$(ahead "$key" "$k")
        if [ "$d" -le 3 ] && [ "$d" -gt "$best" ]; then best=$d; pick="$key $k"; fi
      done
    done
    if [ -z "$pick" ]; then sleep 0.3; continue; fi
    read -r key k <<< "$pick"
    for o in $ORIGINS; do IFS=: read -r c2 ox oy <<< "$o"; [ "$c2" = "${key%:*}" ] && break; done
    read -r x y <<< "$(tile_of "$ox" "$oy" "${key#*:}" "$k")"
    f="$OUT/${key%:*}_${key#*:}_${k}_closed.png"
    tmp="${f%.png}.tmp.png"
    shoot "$x" "$y" "$tmp" > /dev/null || { rm -f "$tmp"; continue; }
    was=${dir[$key]}
    poll
    d=$(ahead "$key" "$k")
    if [ "${dir[$key]}" = "$was" ] && [ "$d" -ge 0 ] && [ "$d" -le 3 ]; then
      mv "$tmp" "$f" && echo "[capture] $f ($x,$y) 手前 $best → $d"
    else
      rm -f "$tmp"; echo "[capture] 捨てた（撮る間に通り過ぎた）: $f 手前 $best → $d"
    fi
  done
  for o in $ORIGINS; do for line in H V; do for k in $(seq 0 $((N - 1))); do
    [ -f "$OUT/${o%%:*}_${line}_${k}_closed.png" ] || echo "[capture] 撮れなかった: ${o%%:*} ${line} ${k}"
  done; done; done
  exit 1
fi

PAK=${PAK:-dist/ami.pak}

GAME_TAG=crossing
game_start "$PAK=ami.pak" || exit 1
echo "$($M --run-squirrel "$(nut_script ingame/crossing_sample.nut "${TRACKS_NUT:+s/^local TRACKS = .*;/local TRACKS = [$TRACKS_NUT];/}" \
  "${ROADS_NUT:+s/^local ROADS = .*;/local ROADS = [$ROADS_NUT];/}" | guard_nut)" --timeout 300)"
$M --run-squirrel "gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d(30, 26, 0)); return 1;" > /dev/null
