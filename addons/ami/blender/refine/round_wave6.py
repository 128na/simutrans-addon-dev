"""精細化のラウンド（#373）の、第 6 弾の物（狭軌・リニア・ラウンドアバウト・盛土の建物、溜めてあったモノレールの細部）の描き分け。
blender/refine/round.py が AMI_FAMILY=wave6 のときに読む。

ラウンド 1〜4 の結果（と、判断 128〜134 で選んだ組）は本番（render.py と sheetlib の maglev_parts・marking・embankment_building・monorail_parts）に
入れた（#373）。今の本番に重ねると二重にかかるので、その鍵と apply の中身は外した。試した葉と評価は docs/records/2026-12-02_ami-wave6-refine-round1.md、
本番に入れた物と外した物は docs/records/2026-12-02_ami-wave6-refine-production.md、外す前の設定と葉は da8d27a のこのファイルにある。
#444（ラウンドアバウトの腕の縁の線・導流帯の形）の試し 3 つ（鍵 444a・444b・444c）は、判断 146〜151 で本番（sheetlib の marking.py）に入れて外した。
試した経緯は docs/records/2026-12-02_ami-roundabout-arm-444.md、外す前の試しは fa527a5e のこのファイルにある。

次のラウンドを回すときは、今の本番を土台にした鍵と apply を足す。
ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
"""

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}


def apply(cfg, n, R, render):
    assert not cfg, f"wave6 の apply が受ける鍵は無い（#373・#444 で本番に入れて外した）: {sorted(cfg)}"
