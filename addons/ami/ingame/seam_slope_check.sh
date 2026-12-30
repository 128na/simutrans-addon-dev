#!/bin/bash
# AMI の線路の、pak128 標準の線路とのつなぎ目（tools/blender/seam_judge.py）と、坂・急坂でのレールの寄り（tools/blender/slope_measure.py）を測る。
# 見本は ingame/seam_slope.nut（線路の種類ごとに、つなぎ目の 4 か所と、急坂・1 段の坂の十字）。
# 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
#   GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/seam_slope_check.sh
# 旧描画位置の線路を SIS の新幹線の線路とつなぐとき（#26）: PAK=dist/ami_rail_old.pak に、
#   TRACKS_LIST="ami_rail_ballast_old ami_rail_concrete_old ami_rail_ladder_old ami_rail_slab_old ami_rail_wood_old" REF=SIS_ST_TGbl_E01-999B を足す
#   （見本の NUT の TRACKS・REF を、この 2 つで置き換える。SIS の pak は GAME_DIR の addons/pak128 に入れておく）
# 対照つきの判定（#790）: 同じ形を AMI の道だけ・相手の道だけで敷いて撮り（PURE=mine と PURE=ref。OUT を別にする）、その OUT を CONTROL_DIRS="<mine の OUT> <ref の OUT>" で渡して
#   本番の判定を流す。どちらの単独でも草の画素（絵の縁の形）は継ぎ目の草に数えず、混ぜたときだけ草になる画素が残れば NG（tools/blender/seam_judge.py の冒頭）
# ゲームは work/seam_game/<PORT>/ の写し（GAME_DIR の exe・dll・設定・pak128・addons と保存データ）に PAK を足して起動し、
# 撮り終えたら閉じて写しも消す。GAME_DIR には書き込まない。
# 出力: OUT（既定 work/seam_slope）に <種類>_<場所>.png（画面）・.txt（タイル一覧）・_judge.png・_measure.png（拡大）。
# [seam] の行がつなぎ目ごとの判定、[slope] の行が坂のタイルごとの判定（読み方は各道具の冒頭）
# 終了コード: Blender が見つからない・調べる場所のどれかで判定（OK・NG）の数が足りない・画面の外で飛ばした継ぎ目があるときは 1（#764・#776・#783。Blender の出力は OUT/blender.log）。
# NG があっても 0（合否は判定の行で読む）。道具が OK・NG を付けずに出す「道の帯が見つからない」「レールが見つからない」は、判定が無いと数える
PORT=${PORT:?PORT に MCP のポートを指定する}
PAK=${PAK:-dist/ami.pak}
NUT=${NUT:-ingame/seam_slope.nut}
OUT=${OUT:-work/seam_slope}
B=${BLENDER:-${SHEET_BLENDER:-blender}}  # Blender の場所（PATH に無ければ BLENDER か SHEET_BLENDER で渡す）
# [ -x ] はフォルダ（アドオンの blender/）も通すので使わない
command -v "$B" > /dev/null 2>&1 || { echo "[seam] Blender が見つからない: $B（BLENDER か SHEET_BLENDER で渡す）"; exit 1; }
SAVE=${SAVE:-flat_512_left_v64}  # 敷く場所が前の地図向けのまま（#696）
source "$(dirname "$0")/nut_lib.sh"
source "$(dirname "$0")/game_lib.sh"   # 起動・停止・MCP のコマンド M（#243）
WORK="work/seam_game/$PORT"
[ -f "$PAK" ] || { echo "[seam] $PAK が無い"; exit 1; }
trap game_cleanup EXIT
trap 'exit 130' INT TERM
mkdir -p "$OUT"
GAME_TAG=seam
game_start "$PAK=ami.pak" $EXTRA_PAKS || exit 1  # EXTRA_PAKS: つなぐ相手の pak（SIS など。GAME_DIR に無いもの）
exprs=()
if [ -n "$TRACKS_LIST" ]; then  # 見本の TRACKS（線路の種類）と REF（つなぐ相手）を替える
  q=$(for t in $TRACKS_LIST; do printf '"%s", ' "$t"; done); q=${q%, }
  exprs=("s/^local TRACKS = .*/local TRACKS = [$q];/" "s/^local REF = .*/local REF = \"${REF:-Rail_160_Tracks}\";/")
fi
# 対照の撮影（#790）: PURE=mine でこのアドオンの道だけ、PURE=ref で相手の道だけを同じ形に敷いて撮る（判定はしない）。
# その OUT を、本番の判定に CONTROL_DIRS="<mine の OUT> <ref の OUT>" で渡すと、対照でも草の画素（絵の縁の形）を継ぎ目の草に数えない
# （CONTROL_DIRS・OUT に空白・カンマを含むパスは使えない）
case ${PURE:-} in
  mine) exprs+=('s/out += seam(name, ref, w,/out += seam(name, w, w,/') ;;
  ref) exprs+=('s/out += seam(name, ref, w,/out += seam(name, ref, ref,/') ;;
  '') ;;
  *) echo "[seam] PURE は mine か ref"; exit 1 ;;
esac
if [ -n "${PURE:-}" ]; then
  # 本番の OUT（既定）と別にする。置き換える行が見本に無いと、混ぜた敷き方のまま「対照」になるので止める
  [ "$OUT" != work/seam_slope ] || { echo "[seam] PURE のときは OUT を本番と別にする"; exit 1; }
  grep -q 'out += seam(name, ref, w,' "$NUT" || { echo "[seam] $NUT に置き換える行（out += seam(name, ref, w,）が無い"; exit 1; }
fi
for d in ${CONTROL_DIRS:-}; do
  [ "$d" != "$OUT" ] || { echo "[seam] CONTROL_DIRS に OUT と同じ場所は使えない（撮り直しで対照が消える）: $d"; exit 1; }
done
SCRIPT=$(nut_script "$NUT" "${exprs[@]}" | guard_nut)
r=$($M --run-squirrel "$SCRIPT" --timeout 300 2>&1)
case $r in *'"result":"'*) ;; *) echo "[seam] 見本を敷けない: ${r:0:400}"; exit 1 ;; esac
# pak に無い名前で途中で止まったとき（guard_nut の返り値）
case $r in *'"result":"missing'*) echo "[seam] 見本を敷けない: ${r:0:600}"; exit 1 ;; esac
# 敷く命令のうち失敗したもの（名前=[理由]）
echo "$r" | python -c "import sys,json; print(json.loads(sys.stdin.read())['result'], end='')" | grep '=\[' | sed 's/^/[seam] 失敗: /'
sleep 5

shot() {  # shot <名前> <x> <y> <半径>
  local n=$1 x=$2 y=$3 d=$4
  rm -f "$OUT/$n.png" "$OUT/$n.txt"  # 撮れなかったときに、前回の画面で判定しないように
  $M --run-squirrel "gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d($x,$y,0)); return 1;" > /dev/null 2>&1
  sleep 1
  $M --capture "$OUT/$n.png" > /dev/null 2>&1
  $M --run-squirrel "local s=\"\"; for(local yy=$y-$d;yy<=$y+$d;yy++) for(local xx=$x-$d;xx<=$x+$d;xx++){ local t=square_x(xx,yy).get_ground_tile(); local w=t.get_way(wt_rail); if(w!=null) s+=xx+\" \"+yy+\" \"+t.z+\" \"+t.get_slope()+\" \"+w.get_dirs()+\" \"+w.get_desc().get_name()+\"\n\"; } return s" 2>/dev/null \
    | python -c "import sys,json; print(json.loads(sys.stdin.read())['result'], end='')" > "$OUT/$n.txt"
}

: > "$OUT/judge.log"
: > "$OUT/blender.log"
rc=0
SEAM_LINE='\[seam\] (OK|NG) '           # seam_judge.py の判定の行
SLOPE_LINE='\[slope\] .* (OK|NG)$'      # slope_measure.py の判定の行（行末の OK・NG）
judge() {  # judge <行の前置き> <判定の数> <判定の行の形> <Blender の引数 …>: 道具の [ ] の行を出し、judge.log にも控える。判定が足りなければ rc=1
  local pre=$1 want=$2 re=$3 lines n; shift 3
  [ -z "${PURE:-}" ] || return 0  # 対照の撮影は撮るだけ
  lines=$("$B" -b --factory-startup "$@" 2>&1 | tr -d '\r' | tee -a "$OUT/blender.log" | grep "^\[" | sed "s/^/$pre /")
  [ -z "$lines" ] || echo "$lines" | tee -a "$OUT/judge.log"
  # 画面の外で飛ばした継ぎ目があれば、数が足りていても失敗にする（#783）
  ! grep -q '\[seam\] 画面の外で飛ばした' <<< "$lines" || rc=1
  n=$(grep -cE "$re" <<< "$lines")
  [ "$n" -ge "$want" ] || { echo "[seam] $pre: 判定が $n 件（$want 件のはず。Blender の出力は $OUT/blender.log）" | tee -a "$OUT/judge.log"; rc=1; }
}

i=0
for t in ${TRACKS_LIST:-$(sed -n 's/^local TRACKS = \[\(.*\)\];/\1/p' "$NUT" | tr -d '",')}; do
  y0=$((100 + 30 * i)); k=${t#ami_}
  # 欄は 場所:x:dy（画面の中心）:判定の数（その場所の継ぎ目の数）。斜めは 2 か所が画面に入るように中心を 2 か所の間に置く（#783）。
  # 半径は 5（6 にすると ns と sl の一覧に隣の列の継ぎ目が入り、画面の外で飛ばしたことになる）
  for spec in ew:136:0:2 ns:146:6:2 dg:135:9:2 sl:152:2:2; do
    IFS=: read s x dy want <<< "$spec"
    shot "${k}_$s" "$x" $((y0 + dy)) 5
    ctl=""; for d in ${CONTROL_DIRS:-}; do ctl="$ctl,$d/${k}_$s.png"; done
    SEAM_CONTROLS=${ctl#,} judge "$k $s" "$want" "$SEAM_LINE" --python ../../tools/blender/seam_judge.py -- "$OUT/${k}_$s.png" "$OUT/${k}_$s.txt" "$OUT/${k}_${s}_judge.png" "$x,$((y0 + dy))"
  done
  for spec in steep:40 slope:60; do
    IFS=: read s y <<< "$spec"
    x=$((20 + 20 * i))
    shot "${k}_$s" "$x" "$y" 4
    judge "$k $s" 4 "$SLOPE_LINE" --python ../../tools/blender/slope_measure.py -- "$OUT/${k}_$s.png" "$OUT/${k}_$s.txt" "$x,$y" "$OUT/${k}_${s}_measure.png"
  done
  i=$((i + 1))
done

[ $i -gt 0 ] || { echo "[seam] 調べる線路の種類が無い（$NUT の TRACKS か TRACKS_LIST）"; rc=1; }
exit $rc
