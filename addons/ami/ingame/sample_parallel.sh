#!/bin/bash
# AMI の見本を複数のゲームで敷いて撮る。208 画面が 8 台で準備込み約 40 秒（1 台で順に撮ると 2 分以上）。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> TRACK=ami_rail_slab BASE_PORT=<ポート> bash ingame/sample_parallel.sh
# BASE_PORT は必須（台ごとに BASE_PORT から続きのポートを使う）。台数は JOBS（既定 8）、出力先は OUT（既定 work/sample）。PAK・NUT・TRACK・SAVE・SPOTS・ZOOM は sample_check.sh・sample_capture.sh と同じ。
# ラウンドの版（#56）を撮るときは、EXTRA_PAKS（空白区切り）でその pak を足し、SUFFIX（例: _round1）で sample.nut の SUFFIX を替える。
# SEASONS（既定は温暖側と降雪側の「名前:原点 x:原点 y」2 つ）を渡すと、その原点だけ撮る（温暖側だけの見本は SEASONS=temperate:20:20）。
# 狭軌・リニア・モノレール・斜張橋の見本（NUT=ingame/narrow.nut・maglev.nut・monorail.nut・suspended_sample.nut・stayed.nut）は原点が 1 つ（行頭の local OX・OY）
# なので、SEASONS の原点ごとに置き換えて 1 回ずつ敷く（sample_spots.sh の PER_SEASON。一覧に無くても、行頭の local OX・OY と function gz を持つ nut は自動で。#615）。
# 降雪側の原点（x=532）は台地の上なので、塗らなくても雪になる（#696）。車両は EXTRA_PAKS で写しに足す。
# 256 のタイルは PAKSET=pak256poc PAKSET_SRC=<検証用のフォルダ>/pak256poc PAK=dist256/ami.pak（README の「導入と検証」）。
# ゲームは work/parallel/<BASE_PORT>/ の写しで起動し、撮り終えたら閉じて写しも消す。GAME_DIR には書き込まない。
# 同じフォルダで同時に起動すると settings.xml が消えることがある（docs/reference/render-tools-quirks.md の 8.2）ので、GAME_DIR では起動しない。
JOBS=${JOBS:-8}
BASE_PORT=${BASE_PORT:?BASE_PORT を指定する（JOBS 台が BASE_PORT から続きのポートを使う）}
PAK=${PAK:-dist/ami.pak}
NUT=${NUT:-ingame/sample.nut}
OUT=${OUT:-work/sample}
ZOOM=${ZOOM:-3}
WAIT=${WAIT:-0.3}     # 移動してから撮るまでの秒数
SETTLE=${SETTLE:-5}   # 敷いた後、建設費の表示が消えるまで待つ秒数
# STOP_VEHICLES=<秒>: 車両を止めて撮る（#614）。見本が出した車両は、敷いた後（SETTLE の後）さらに <秒> 走らせてから debug.set_game_speed(0) で止め、
# そのまま全部を撮り、撮り終えたら set_game_speed(1) で等速に戻す（debug.pause() は戻せないので使わない。docs/reference/script-api.md の 5 章）。
# 本体は倍率が 0 以下になると 1 にする（simworld.cc の change_time_multiplier）ので、set_game_speed(0) は完全に止めず、等速の 1/16 に落とす。
# 止めた間と戻した後のゲームの時刻（ticks）の進みを測ってログに出す（[parallel] N 台目: …）。
# 空なら止めない。止める時刻は敷き終えた時刻からの経過なので、前後で同じ <秒>・SETTLE なら車両はほぼ同じ位置に止まる
# （PER_SEASON の見本は原点ごとに続けて敷くので、2 つ目の原点の車両は走った時間が短い）。
STOP_VEHICLES=${STOP_VEHICLES:-}
WORK="work/parallel/$BASE_PORT"
LOG="work/parallel/$BASE_PORT.log"
source "$(dirname "$0")/game_lib.sh"   # 起動・停止の共通（#243。PORT は台ごとなので M は使わない）
GAME_TAG=parallel
CLIENT=$MCP_CLIENT
source "$(dirname "$0")/sample_spots.sh"
source "$(dirname "$0")/nut_lib.sh"
# 原点が 1 つの見本（行頭の local OX・OY と function gz を持つ nut）は、sample_spots.sh の一覧に無くても、SEASONS の原点ごとに敷く。
# 一覧に無いと温暖側（OX=20）にしか敷かれず、降雪側の撮影場所は何も無い空の画面になる（#615。turntable_tram_sample.nut）
if [ "$PER_SEASON" != 1 ] && is_single_origin_nut "$NUT"; then
  PER_SEASON=1
  echo "[parallel] 原点が 1 つの見本（local OX・OY）なので、SEASONS の原点ごとに敷く"
fi
# 置き換える行が無いと、降雪側の分も温暖側に敷いて、撮る所が空になる。台地に敷けない nut も同じ。止める
if [ "$PER_SEASON" = 1 ]; then
  grep -qE '^local OY = [0-9]+;' "$NUT" || { echo "[parallel] $NUT に行頭の「local OY = <数>;」が無く、原点を置き換えられない"; exit 1; }
  for season in ${SEASONS:-temperate:20:20 snow:532:20}; do
    IFS=: read -r _ ox _ <<< "$season"
    nut_ox_expr "$NUT" "$ox" > /dev/null || exit 1
  done
fi

game_log() { if [ -n "$GAME_LOG" ]; then echo "$GAME_LOG.$1"; else echo /dev/null; fi; }  # GAME_LOG があれば台ごとに .<台番号> を付けて残す
mcp() { local port=$1; shift; python -X utf8 "$CLIENT" --port "$port" "$@"; }
# ゲームの時刻（ticks）。読めなければ空
game_ticks() { mcp "$1" --run-squirrel "return world.get_time().ticks;" 2>&1 | grep -o '"result":"[0-9]*' | grep -o '[0-9]*$'; }
# ゲームの速さを替える。Squirrel の失敗は終了コードに出ない（mcp_client は 0 で終わる）ので、返り値が 1 かを見る
set_speed() { mcp "$1" --run-squirrel "debug.set_game_speed($2); return 1;" 2>&1 | grep -q '"result":"1'; }
pids() { netstat -ano | tr -d '\r' | awk -v p=":$1" '$4 == "LISTENING" && $2 ~ p "$" {print $NF}' | sort -u; }
# 写しの中の exe で動いているものだけを止める（ポートを開く前のゲームも含む）
stop_games() {
  [ "${#pids_w[@]}" -eq 0 ] || kill "${pids_w[@]}" 2> /dev/null
  game_kill "$WORK"
  sleep 1
  game_unlink_all "$WORK" && rm -rf "$WORK"  # PAKSET_SRC のジャンクションを先に外す。外せなければ残す
}

for ((i = 0; i < JOBS; i++)); do
  [ -z "$(pids $((BASE_PORT + i)))" ] || { echo "[parallel] ポート $((BASE_PORT + i)) で既にゲームが動いている（BASE_PORT を替えるか、そのゲームを閉じる）"; exit 1; }
done
# SUFFIX を渡されたのに nut に置き換える行（行頭の local SUFFIX = ）が無いと、前の回と同じ名前のまま黙って撮れる。止める（#612）
if [ -n "$SUFFIX" ] && ! grep -qE '^local SUFFIX = ' "$NUT"; then
  echo "[parallel] $NUT に「local SUFFIX = 」の行が無く、SUFFIX=$SUFFIX が効かない（前の回と同じ名前のまま撮れてしまう）。nut に SUFFIX の行を足すか、SUFFIX を外す"; exit 1
fi
[ -f "$PAK" ] || { echo "[parallel] $PAK が無い"; exit 1; }

# 写しの元を毎回作り直す（GAME_DIR の今の状態で撮る）。台ごとのフォルダはハードリンクなので容量も時間もほとんど使わない
game_unlink_all "$WORK" || exit 1  # 前の実行が残したジャンクションは、先に外す
rm -rf "$WORK"
BASE="$WORK/base"
mkdir -p "$BASE/save" "$OUT"
rm -f "$OUT/report.txt" "$OUT"/report_*.txt  # 前の回の見本の報告を残さない
pids_w=()
trap stop_games EXIT
trap 'exit 130' INT TERM
NO_SETTINGS=1 game_copy "$BASE" "$PAK=ami.pak" ${EXTRA_PAKS:-} || exit 1  # 設定は台ごとに写す（ハードリンクで共有しない）
for ((i = 0; i < JOBS; i++)); do
  D="$WORK/$i"; mkdir "$D"
  for e in "$BASE"/*; do
    [ "$(basename "$e")" = config ] && continue
    # PAKSET_SRC のジャンクションは cp -al できないので、台ごとに作り直す（元の pak は読むだけ）
    if [ -n "$PAKSET_SRC" ] && [ "$(basename "$e")" = "${PAKSET:-pak128}" ]; then game_junction "$D/$(basename "$e")" "$PAKSET_SRC" || exit 1; else cp -al "$e" "$D/" || exit 1; fi
  done
  cp -r "$BASE/config" "$D/config"  # 昼夜を止めた設定（game_copy）。台ごとに書かれるので共有しない
  game_settings "$D" || exit 1  # 送信用の記録を外した設定（#235）
done

TRACK_SED=${TRACK:+s/^local TRACK = .*/local TRACK = \"$TRACK\";/}
SUFFIX_SED=${SUFFIX:+s/^local SUFFIX = .*/local SUFFIX = \"$SUFFIX\";/}
SCRIPT=$(nut_script "$NUT" "$TRACK_SED" "$SUFFIX_SED" | guard_nut)
OUT_ABS=$(cd "$OUT" && pwd -W)
ALL=()
for season in ${SEASONS:-temperate:20:20 snow:532:20}; do for spot in $SPOTS; do ALL+=("$season/$spot"); done; done

# lay <ポート> <Squirrel> <台番号> [<報告の名前の後ろ>]: 見本を敷く。返り値が ok か check で始まらなければ失敗。
# 1 台目の報告の全文（[check] の行を含む）は OUT/report<後ろ>.txt に書き、画面には要約だけを出す（#737）
lay() {
  local out=() r s
  [ "$3" -ne 0 ] || out=(--out "$OUT/report$4.txt")
  r=$(mcp "$1" --run-squirrel "$2" --timeout 300 2>&1 | python -X utf8 "$(dirname "$0")/mcp_result.py" --sample --who "$3" "${out[@]}")
  s=$?
  # 要約は bash の echo で出す。Python に直に書かせると、台どうしで同じログに追記できず、ほかの台の行を上書きする（MSYS の >> は Windows の実行ファイルに効かない）
  [ -z "$r" ] || echo "${r//$'\r'/}"
  [ "$s" -eq 0 ] || [ -n "$r" ] || echo "[parallel] $3 台目: 見本の報告を読めない（ログ $LOG）"
  return $s
}

worker() {
  local i=$1 port=$((BASE_PORT + i)) n=0 item season spot s ox oy k x y f t1 t2
  GAME_LOG=$(game_log "$i") game_launch "$WORK/$i" "$port"
  game_wait "$port" || { echo "[parallel] $i 台目: 起動しなかった"; return 1; }
  if [ "$PER_SEASON" = 1 ]; then
    # 原点が 1 つの見本は、SEASONS の原点ごとに 1 回ずつ敷く
    for season in ${SEASONS:-temperate:20:20 snow:532:20}; do
      IFS=: read s ox oy <<< "$season"
      lay "$port" "$(sed -e "s/^local OX = [0-9]*;/local OX = $ox;/" -e "s/^local OY = [0-9]*;/local OY = $oy;/" <<< "$SCRIPT")" "$i" "_$s" || return 1
    done
  else
    lay "$port" "$SCRIPT" "$i" || return 1
  fi
  sleep "$SETTLE"
  if [ -n "$STOP_VEHICLES" ]; then
    sleep "$STOP_VEHICLES"
    set_speed "$port" 0 || { echo "[parallel] $i 台目: ゲームの速さを 0 にできない（STOP_VEHICLES）"; return 1; }
    t1=$(game_ticks "$port"); sleep 1; t2=$(game_ticks "$port")
    echo "[parallel] $i 台目: 止めた間の ticks の進み ${t1:-?} → ${t2:-?}（約 1 秒の間。本体は倍率 0 を 1 にするので、戻した後より大きく遅い）"
  fi
  for item in "${ALL[@]}"; do
    if [ $((n % JOBS)) -eq "$i" ]; then
      IFS=/ read season spot <<< "$item"; IFS=: read s ox oy <<< "$season"; IFS=: read k x y <<< "$spot"
      f="$OUT_ABS/${s}_$k.png"; rm -f "$f"
      mcp "$port" --run-squirrel "$(jump_nut $((ox + x)) $((oy + y)) "$ZOOM")" > /dev/null 2>&1
      sleep "$WAIT"
      mcp "$port" --capture "$f" > /dev/null 2>&1
      [ -f "$f" ] && echo "[capture] $OUT/${s}_$k.png" || echo "[parallel] 撮れない: ${s}_$k"
    fi
    n=$((n + 1))
  done
  if [ -n "$STOP_VEHICLES" ]; then   # 撮ったら速さを戻す（このゲームは撮った後に閉じるが、閉じるまでの間も遅いままにしない）
    set_speed "$port" 1 || echo "[parallel] $i 台目: 速さを 1 に戻せない"
    t1=$(game_ticks "$port"); sleep 1; t2=$(game_ticks "$port")
    echo "[parallel] $i 台目: 戻した後の ticks の進み ${t1:-?} → ${t2:-?}（約 1 秒の間。止めた間より大きく増えていれば戻っている）"
  fi
}

# 台ごとのログに分けて書き、終わってから台の順にまとめる（1 つのログに同時に書くと、台どうしの行が混ざる）
rm -f "$LOG" "$LOG".*
for ((i = 0; i < JOBS; i++)); do worker "$i" > "$LOG.$i" 2>&1 & pids_w+=($!); done
status=0
for p in "${pids_w[@]}"; do wait "$p" || status=1; done
for ((i = 0; i < JOBS; i++)); do cat "$LOG.$i"; done > "$LOG"
rm -f "$LOG".*
got=$(grep -c '^\[capture\]' "$LOG")
grep '^\[parallel\]' "$LOG"
echo "[parallel] ${got} / ${#ALL[@]} 画面を $OUT に撮った（$JOBS 台）"
[ "$status" -eq 0 ] && [ "$got" -eq "${#ALL[@]}" ]
