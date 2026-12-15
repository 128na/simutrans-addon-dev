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
