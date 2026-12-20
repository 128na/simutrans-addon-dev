"""精細化のラウンド（#998）の、車庫・操車場・路面軌道の架線・石畳の路面軌道の描き分け。blender/refine/round.py が AMI_FAMILY=depot のときに読む。
round_tunnelwall.py と同じ形（ROUND_SETTINGS と apply）。

対象（round.py の FAMILIES の depot）: 車庫 6 物（ami_<rail|tram|road|monorail|maglev|narrow>_depot。配らない船の車庫は描かない）、
操車場 ami_rail_yard、路面軌道の架線 ami_tram_catenary、石畳の路面軌道 ami_tram_stone。土台は今の本番（render.py の DEPOT_LOOK・
YARD_LOOK・TRAM_CAT_BRACE・_TRAM_STONE_BED と、tools/blender/sheetlib の depot.py・yard.py・catenary_parts.py）。

ラウンド 1（2026-12-20）でユーザーが選んだ組（「全部おすすめで」: roof=1 防水シートの継ぎ目、equip=1 越屋根、window=1 縦長の高窓、
door=2 枠を太く暗く、bar=1 柵の棒を太く、deck=1 歩み板の縁の暗い桁、pole=1 腕の斜めの吊り材、stone=2 敷石を大きく）を本番に入れた。
本番で描いたシートは、組んだ版のシートとアイコン・カーソルのセルを除いて画素まで同じだった。
その後、ゲームで見えた欠点を 3 つ直した（リニアの車庫は側壁の窓なし、雪の屋根の吹きだまり、雪の操車場の桁と下の棒の色。記録の「欠点直し」）。
ラウンド 1 の鍵（観点 × 案の LEAVES と apply の中身）は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。試した案・選んだ組の
評価は docs/records/2026-12-20_ami-depot-refine-round1.md、外す前の LEAVES と apply は、件名
"ami: add the depot refine family and draw round 1 cases (#998)" のコミットのこのファイルにある（git log --grep で探す。
rebase でハッシュが変わるため）。

屋上の設備の決まり（check_depot.py と docs/objects/depot.md）: 絵は箱 1 段の六角形の中、奥の絵の上端は y32 より下。笠木の上面が
ちょうど 2 段（BOX_H）で、その上に高架や箱積みの物が載るので、屋上の物の上端は BOX_H より下に収める。壁から出す物（枠・窓の枠）も、
壁の面からタイルの端までの 0.1（depot.py の OUTSET）より外へ出さない。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
"""

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}


def apply(cfg, n, R, render):
    assert not cfg, f"depot の apply が受ける鍵は無い（ラウンド 1 は本番に入れて外した。冒頭の説明）: {sorted(cfg)}"
