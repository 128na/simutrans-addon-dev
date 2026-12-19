"""精細化のラウンド（#874）の、歩道まわりの物の描き分け。blender/refine/round.py が AMI_FAMILY=sidewalk のときに読む。

対象（round.py の FAMILIES の sidewalk）: 歩道の種類・高架の歩道（ami_sidewalk_<舗装>・ami_sidewalk_elev）、生け垣（ami_sidewalk_hedge_*）、
街路樹（ami_sidewalk_tree_*）、電柱（ami_sidewalk_pole_*）、歩道の柵と柵つきの電柱（ami_wall_sidewalk_*）。ami_sidewalk 本体は入れない。
土台は今の本番（render.py と tools/blender/sheetlib の sidewalk.py・vegetation.py）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は歩道系だけなので、ここで差し替えても #874 の外の物
（道路の電柱 ami_road_pole_*、中央分離帯の植栽 ami_wall_road_*_planter、ami_sidewalk 本体）の絵は変わらない。

ラウンド 1（2026-12-19）で採った葉（街路樹の樹冠を 3 つの塊に・垂れた房の寄せ・影の縮め、電線 1px 不透明、舗装 brick・tile の濃淡の混ぜ〔1 割・色差 0.7 倍〕）を
本番に入れた（vegetation.py の _species_masses と tree_parts の crown、sidewalk.py の _tree_edge の shadow_k・sidewalk_thin_wires・
sidewalk_mix_brick_material、render.py の SIDEWALK_TREE_CROWN・SIDEWALK_TREE_SHADOW_K・SIDEWALK_POLE_THIN_WIRE・SIDEWALK_PAVING_MIX）。
採らなかった葉（植樹ます pit・生け垣の刈り込み trim・2 段目の腕金 arm2・電線の半透明）は本番に入れていない。
ラウンド 1 の鍵（1crowna〜1mixd と "1"）と apply の中身は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した葉と決めた値は docs/records/2026-12-19_ami-sidewalk-refine-round1.md、本番に入れたときの確かめは
docs/records/2026-12-19_ami-sidewalk-round1-production.md、外す前の設定と apply は 件名 "ami: add sidewalk refine round 1 (street trees, wire, paving mix) as a round family (#874)" のコミットのこのファイルにある（git log --grep で探す。rebase でハッシュが変わるため）。

葉を足すときの注意（2026-12-19、第 1 段の下調べ）:
- モジュールは sys.modules["sheetlib.sidewalk"]・sys.modules["sheetlib.vegetation"] から引く。`import sheetlib.sidewalk` などは、
  sheetlib/__init__.py が名前を写して出すので、モジュールでなく同じ名前の物を返すことがある（docs/reference/way-addon.md の 8.2.4）
- R.HEDGE_H・R.POLE_H のような R の名前を書き換えても効かない（__init__.py が import のときに写した値。描く関数は自分のモジュールの名前を引く）。
  sidewalk.py が road_parts・wall_parts から `from … import` で取った値（CURB_W・SIDEWALK_H・_M_CURB・_M_BASE など）も写しなので、
  road_parts 側を書き換えても sidewalk.py には効かない。sidewalk モジュールの名前を書き換える
- 関数の引数の既定値は定義のときに決まる（_fence_cell の rise=FENCE_RISE、sidewalk_tree_sheet の count など）。値を替えるなら呼ぶ側の関数を包む。
  街路樹の crown・shadow_k と電柱の thin_wire は render.py の SHEETS の lambda が渡すので、render.py の SIDEWALK_TREE_CROWN などを書き換える
  （SHEETS の lambda は描くときに名前を引く）
- 材質は名前で使い回される（core の material・noisy_material は同じ名前の材質があればそれを返す）。色・模様を替える材質は、
  f"r{n}_..." のような新しい名前で作る（round_wave3.py と同じ）
- 本番に入れる段では巻き添えが出る: vegetation の _leaf_mat・_clump_color・_HEDGE・_LEAF・_M_SOIL・SHADOW_RGB（影）・樹皮の材質 veg_bark は
  中央分離帯の植栽（planter_geo・planter_material。road_parts.py 297〜308 行）と共有。電柱の部品（_pole_parts・pole_shift・POLE_*・_M_SW_POLE*・
  FENCE_ALPHA・_own・_jobs・SIDEWALK_H・PAVING_TH）は道路の電柱（roadpole.py。_pole_parts は 95 行）が使う。本番に入れるときは引数・別の名前で分けるか、巻き添えを決めてから直す
- 舗装の種類の材質は render.SIDEWALK_PAVINGS（dict）の値。ami_sidewalk 本体の SIDEWALK_PAVING は替えない
"""

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}


def apply(cfg, n, R, render):
    assert not cfg, f"sidewalk の apply が受ける鍵は無い（ラウンド 1 は本番に入れて外した。冒頭の説明）: {sorted(cfg)}"
