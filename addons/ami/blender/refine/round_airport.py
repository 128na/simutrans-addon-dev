"""精細化のラウンド（#934）の、空港の描き分け。blender/refine/round.py が AMI_FAMILY=airport のときに読む。

土台は今の本番（render.py と tools/blender/sheetlib）。ROUND_SETTINGS: ラウンドの鍵 → 設定。
apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
"""

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}


def apply(cfg, n, R, render):
    assert not cfg, f"airport の apply が実装されていない鍵: {sorted(cfg)}"
