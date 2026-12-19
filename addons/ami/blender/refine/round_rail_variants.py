"""精細化のラウンド（#922）の、在来線の種類違い（弾性まくらぎ直結軌道・ラダー・木まくらぎ・FFU）の描き分け。
blender/refine/round.py が AMI_FAMILY=rail_variants のときに読む。

対象（round.py の FAMILIES の rail_variants）: 直結・ラダーの全部の版（通常・基盤・高架・橋・トンネル）、木まくらぎの全部の版、FFU と FFU のトンネル。
旧描画位置（_old）は描かない。土台は今の本番（render.py の「弾性まくらぎ直結軌道」「ラダー」「木まくらぎ」「FFU」の節と、tools/blender/sheetlib）。

ラウンド 1（2026-12-19）でユーザーが選んだ組（「おすすめの組」: 2a のり面を暗く・3b 直結の道床を暗く・4a ラダーの梁の間を暗く・6b 木まくらぎに赤み・
9b FFU のまくらぎを濃く。1・7・8 は変えない。2a は直結・ラダーの基盤・高架・橋にも「そろえる」）を本番に入れた（render.py の CONC_SLOPE_DARK・
CONC_DIRECT_DARK・_CONC_TOP_SECTION・_conc_slope_shape・_CONC_BED_FILLS・_edge_beds の conc_slope、LADDER_BEAM・LADDER_GAP_RGB、
WOOD_SLEEPER_RGB、FFU_SLEEPER_RGB）。共有の sheetlib は変えていない。
ラウンド 1 の鍵（案の bedskin_a〜ffurgb_b と選んだ組の "1"）と apply の中身は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。
試した案・選んだ組の評価・本番に入れた確かめは docs/records/2026-12-19_ami-rail-variants-refine-round1.md、外す前の設定と apply は
件名 "ami: add the picked rail_variants round 1 set as key 1 and draw the concrete and ladder structures too (#922)" のコミットの
このファイルにある（git log --grep で探す。rebase でハッシュが変わるため）。

葉を足すときの注意（ラウンド 1 で分かったこと）:
- 描き分けは import のときの写し（基盤・高架・橋の版は way の版の浅い写し、ラダー・FFU の skin は直結の skin を元にした辞書）。中身を書き換えず、
  対象の描き分けごとに skin・snow_skin・replace・parts・diag_replace を写してから入れ直す
- 線路に bed の基準面の部品を足すときは、描き分けの bed_fills にも名前を入れる（分岐の絵では bed_fills の名前の部品だけが走行面の経路で作られる）
- 新しい部品は雪の絵の材質（snow_skin）にも足す。ラダーの分岐の斜めの側（diag_replace）は在来線のまくらぎ

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
"""

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}


def apply(cfg, n, R, render):
    assert not cfg, f"rail_variants の apply が受ける鍵は無い（ラウンド 1 は本番に入れて外した。冒頭の説明）: {sorted(cfg)}"
