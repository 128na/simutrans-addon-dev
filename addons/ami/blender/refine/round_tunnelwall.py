"""精細化のラウンド（#933）の、トンネルの内壁の描き分け。blender/refine/round.py が AMI_FAMILY=tunnelwall のときに読む。
round_roadside.py と同じ形（ROUND_SETTINGS と apply）。

対象（round.py の FAMILIES の tunnelwall）: 開削・シールドの内壁 14 物（ami_tunnel_*）。土台は今の本番（render.py が import 時に
tunnel_walls.register で登録した描き分け）。

ラウンド 1（2026-12-19）でユーザーが選んだ組（「おすすめの組」: 1skin_1・2vis_1・3post_3・4seg_3・5lamp_1・7streak_1。4 と 5 は直線だけ）を
本番に入れた（tunnel_walls.py の OPT_DEFAULT。1skin_1 と 7streak_1 はどちらも壁の材質を書くので、まだらに筋を足した 1 つの材質
〔tunnel_walls._skin の noisy + streak〕にまとめた。直線だけは opt の straight_only、照明を 1 本おきの柱に載せるのは _posts の at）。
ラウンド 1 の鍵（観点ごとの案 1skin_1〜7streak_3、選んだ組 "1"、確かめの 1skin0・1base、作りの確かめ 0rereg）と apply の中身は、
今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した案・選んだ組と、その評価は docs/records/2026-12-19_ami-tunnel-wall-refine-round1.md（選んだ組の差分の書き方も記録にある）。
観点ごとの案の設定と apply は、件名 "ami: add refine-round cases for the tunnel inner walls and the cable-stayed dressing (#933)" の
コミットのこのファイルにある（git log --grep で探す。rebase でハッシュが変わるため）。選んだ組の鍵 "1" と確かめの鍵はコミットしていない
（中身は記録の「組み方」）。

葉を足すときの注意（2026-12-19、このラウンドの下調べ）:
- 内壁の部品は render の import 時に作られ、寸法と材質を部品の中に閉じ込める。モジュールの定数を書き換えるだけでは効かないので、
  tunnel_walls.parts の opt（キーと既定は OPT_DEFAULT）で渡し、apply で render.tunnel_walls.register(render.catalog, render._p, opt) と作り直す
- 材質は名前で bpy の材質を引き直すので、案の材質には本番と別の名前を付ける（tunnel_walls._skin が辞書から名前を作る。同じ辞書なら同じ名前）
- 新しい部品は _far（手前を向く壁は作らない）と seen_part（分岐・十字の斜めの経路を作らない）を通す。並べる物は _bent も
- 経路の形で絞る（直線だけなど）ときは、部品の外側（_far・_bent の前）で見る（tunnel_walls._by_straight。L 字のカーブは _bent が
  2 本の直線の脚に分けるので、中で見ると直線に見える）
- シールドの継ぎ目の隙間 seg_gap は、直線の _segments と分岐の _shell の両方が使う。周の向きの継ぎ目 seg_split は _segments だけ
- 照明は描画で光らせる（emit）だけで、本体の夜に光る特殊色は使っていない
"""

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}


def apply(cfg, n, R, render):
    assert not cfg, f"tunnelwall の apply が受ける鍵は無い（ラウンド 1 は本番に入れて外した。冒頭の説明）: {sorted(cfg)}"
