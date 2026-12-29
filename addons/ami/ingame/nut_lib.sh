#!/bin/bash
# ingame/ のスクリプトが source する、見本の nut の見分け（#615）と前処理（#750）。check.sh が確かめる
# is_single_origin_nut <nut>: 原点が 1 つの見本か。行頭に local OX = <数>;・local OY = <数>; と、台地の高さを読む function gz(x) を持つ nut
# （sample_parallel.sh は、OX・OY の 2 行を SEASONS の原点ごとに置き換えて敷く。gz の無い nut は降雪側の台地に敷けない。#696）。
# 複数の原点を ORIGINS の一覧で持つ nut や、local OX = 20, OY = 20; のように 1 行にまとめた nut は含まない
is_single_origin_nut() {
  # 降雪側も自分で敷く nut（local SNOW_DX を持つ ex_sample.nut）は除く
  grep -qE '^[[:space:]]*local OX = [0-9]+;' "$1" && grep -qE '^[[:space:]]*local OY = [0-9]+;' "$1" && grep -qE '^[[:space:]]*function gz\(x\)' "$1" \
    && ! grep -qE '^[[:space:]]*local SNOW_DX' "$1"
}

# snow_env_check: 環境変数 SNOW は「降雪側（x+512 の台地）に敷く」の印で、値は 1（降雪側）か 0・空（温暖側）だけ（#840）。
# true・yes・2 などは `[ "$SNOW" = 1 ]` に当たらず、黙って温暖側に敷かれる（降雪側のつもりで撮ると温暖側の絵になる）。別の意味の SNOW を
# 渡していないかを、敷く前に止める。NUT の中の local SNOW（crossing_sample.nut など。区画 M を敷かない原点の番号）や before_after.sh の敷き方の
# SNOW の列は NUT・一覧の中の値で、この環境変数とは別（環境変数は Squirrel に渡らない）
snow_env_check() {
  case "${SNOW:-}" in
    "" | 0 | 1) ;;
    *) echo "環境変数 SNOW は 1（降雪側に敷く）か未指定・0（温暖側）だけ: SNOW=$SNOW（別の意味で SNOW を export していないか。シェルに残っていれば unset SNOW）" >&2; return 1 ;;
  esac
}

# month_env_check: 環境変数 MONTH は撮る月（1〜12。ingame/month_wait.py でその月まで早送りする。#1893）か、空（月を進めない）だけ
month_env_check() {
  case "${MONTH:-}" in
    "" | [1-9] | 0[1-9] | 1[0-2]) ;;
    *) echo "環境変数 MONTH は撮る月の 1〜12: MONTH=$MONTH（別の意味で MONTH を export していないか。シェルに残っていれば unset MONTH）" >&2; return 1 ;;
  esac
}

# nut_script <nut> [sed の式 …]: ゲームに流す形にして標準出力に出す（#750）。改行の CR・行頭の字下げ・// で始まる行・空行を除く
# （コマンドラインで渡すので、Windows の長さの上限 32,767 文字に収める）。行単位で消すので、nut に複数行の文字列を書かない。
# 式は字下げを除く前の行に当てる（「^local 名前 = 」は、元の nut で行頭にある行だけに当たる）。空の式は飛ばす
nut_script() {
  local nut=$1 e args=()
  shift
  for e in "$@"; do [ -n "$e" ] && args+=(-e "$e"); done
  sed -e 's/\r$//' "${args[@]}" -e 's/^[[:space:]]*//' -e '/^\/\//d' -e '/^$/d' "$nut"
}

# split_locals <nut>: 値が数・文字列・真偽値だけの「local A = 0, B = 0;」を 1 変数 1 行にして標準出力に出す（#1255）。
# 「^local 名前 = .*;」で 1 つの値を置き換える式が、同じ行のほかの変数を消さないようにする。分けた行の後ろのコメントは落とす。
# 宣言の後ろに別の文が続く行は分けない
split_locals() {
  sed -E -e 's/\r$//' -e '/^local [A-Za-z_0-9]+ = (-?[0-9]+|"[^",;]*"|true|false)(, [A-Za-z_0-9]+ = (-?[0-9]+|"[^",;]*"|true|false))+;[[:space:]]*(\/\/.*)?$/{' \
    -e 's/;.*$/;/' -e 's/, ([A-Za-z_0-9]+ = )/;\nlocal \1/g' -e '}' "$1"
}

# nut_ox_expr <nut> <x>: 行頭の local OX を <x> にする sed の式を出す（降雪側へのずらし）。置き換える行が無いか、
# 台地（x が 512 以上。#696）に敷けない nut なら、理由を出して 1。$(...) で受けて || で止める
nut_ox_expr() {
  grep -qE '^local OX = [0-9]+;' "$1" || { echo "行頭に local OX = <数>; が無く、OX を置き換えられない: $1" >&2; return 1; }
  if [ "$2" -ge 512 ]; then
    grep -qE '^function gz\(x\)' "$1" || { echo "function gz(x) の無い NUT は台地（OX=$2）に敷けない: $1" >&2; return 1; }
    ! grep -qE '^local SNOW_DX' "$1" || { echo "降雪側も自分で敷く NUT（local SNOW_DX）は、OX・SNOW を渡さずに流す: $1" >&2; return 1; }
  fi
  echo "s/^local OX = [0-9]*;/local OX = $2;/"
}

# guard_nut: 見本の nut（行頭のコメント・字下げ・空行を除いた後のもの）を標準入力で受け、pak に無い名前を返せる形にして出す（#737）。
# 無い名前の desc を使うと例外になり、本体は「Call function failed」しか返さない（throw した文も返らない。docs/reference/script-api.md の 4 章）。
# そこで way・壁などの desc の引き方を見張る関数に置き換えて全体を try で包み、例外で止まったときは、pak に無かった名前を返り値で返す
# （先頭の行は missing。ok・check ではないので sample_parallel.sh は失敗にする）。無い名前が 1 つも無い例外は、そのまま投げ直す。
# 例外にならなければ、返り値は元の nut のまま。元の行は行頭のまま変えないので、後から local OX = などを置き換えられる
guard_nut() {
  cat <<'NUT'
local ami_missing = [];
function ami_desc(d, n) { if (!d.is_valid() && ami_missing.find(n) == null) ami_missing.append(n); return d; }
function ami_way(n) { return ami_desc(::way_desc_x(n), n); }
function ami_wayobj(n) { return ami_desc(::wayobj_desc_x(n), n); }
function ami_bridge(n) { return ami_desc(::bridge_desc_x(n), n); }
function ami_sign(n) { return ami_desc(::sign_desc_x(n), n); }
try {
NUT
  sed -e 's/way_desc_x(/ami_way(/g' -e 's/wayobj_desc_x(/ami_wayobj(/g' -e 's/bridge_desc_x(/ami_bridge(/g' -e 's/sign_desc_x(/ami_sign(/g'
  printf '\n'
  cat <<'NUT'
} catch (ami_error) {
if (ami_missing.len() == 0) throw ami_error;
local s = "missing\n途中の例外で止まった。引いた名前のうち pak に無い物:\n";
foreach (n in ami_missing) s += n + " desc=[missing]\n";
if (ami_error != null) s += "例外の文: " + ami_error + "\n";  // 名前と関係の無い例外のこともあるので、文があれば添える
return s;
}
NUT
}
