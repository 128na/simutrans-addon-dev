"""分岐の追加画像の「提供用」の dat と物の名前の唯一の定義（Blender を使わない。AMI #438）。

提供用の物は、makeobj の dat のキーで書けない絵（26〜35 番）を一度別の pak に作るための物で、配る pak には入らない
（AMI の ex_graft.py の冒頭）。dat を書く側・組む側・検査・アイコンがここから引く。
"""
DONOR_DAT = "ex_donors.dat"   # アドオンの src/ の中に書く、提供用の物をまとめた dat
DONOR_SUFFIX = "__ex_donor"   # 提供用の物の名前の末尾（対象の名前 + これ）
