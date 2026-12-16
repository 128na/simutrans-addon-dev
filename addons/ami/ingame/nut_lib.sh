#!/bin/bash
# ingame/ のスクリプトが source する、見本の nut の見分け（#615）。check.sh が実際の nut で確かめる
# is_single_origin_nut <nut>: 原点が 1 つの見本か。行頭に local OX = <数>;・local OY = <数>; と、台地の高さを読む function gz(x) を持つ nut
# （sample_parallel.sh は、OX・OY の 2 行を SEASONS の原点ごとに置き換えて敷く。gz の無い nut は降雪側の台地に敷けない。#696）。
# 複数の原点を ORIGINS の一覧で持つ nut や、local OX = 20, OY = 20; のように 1 行にまとめた nut は含まない
is_single_origin_nut() {
  # 降雪側も自分で敷く nut（local SNOW_DX を持つ ex_sample.nut）は除く
  grep -qE '^[[:space:]]*local OX = [0-9]+;' "$1" && grep -qE '^[[:space:]]*local OY = [0-9]+;' "$1" && grep -qE '^[[:space:]]*function gz\(x\)' "$1" \
    && ! grep -qE '^[[:space:]]*local SNOW_DX' "$1"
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
