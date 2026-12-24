# 調査ログ: 景観の運河の護岸を石積みに描き直す

## 目的 / 発端

#1237。景観の運河 `ami_canal_scenic` の護岸の壁が、日の当たる向きで白く飛び、丸い筒を寝かせたように見えた。雪の絵では、手前の岸の笠石と雪の境に 1px の点線が出ていた。

## 分かったこと（事実）

直線の壁の画素の緑の値（上 / 中 / 下。発光だけを変えて描いた）:

| 発光 | 日の当たる向き | 陰の向き |
|---|---|---|
| 0.6（直す前） | 247 / 214 / 140 | 210 / 182 / 118 |
| 0.3 | 219 / 190 / 124 | 173 / 150 / 97 |
| 0.0 | 184 / 160 / 105 | 122 / 105 / 68 |

- 笠石の上面はどの発光でも 197。白飛びは発光が原因。
- 発光 0 でも上から下への落ち方の比はほぼ同じで、筒に見える主な原因は、高さ 1.2 の水際の染みが壁の見える 13px のうち約 9px をなだらかに覆うことだった。
- 点線は、笠石の厚み（0.03）の縦の面が、地面との境の画素に 1 つおきに混ざって出ていた。

案は 3 つ描いた（A 打ち放し、B 石積み 2 段、C 打ち放し＋3 段の染み）。B を採った。選んだ値と落とした理由は [refine-picks.md](../reference/refine-picks.md) の運河の節、今の作りは [canal.md](../../addons/ami/docs/objects/canal.md)。

## 推測・未確認事項

- 石の並びはタイルごとに同じ。1/2 の縮小や長い直線での見え方は、PR に付けたゲームの画面で見た範囲だけ。
- 256 のシートは描いていない。

## 確かめに使ったコマンド

`addons/ami/` で:

```
python -X utf8 ../../tools/blender/render_parallel.py ami_canal_scenic
python -X utf8 ../../tools/blender/render_parallel.py ami_canal ami_canal_depot ami_crossing_canal_rail ami_crossing_canal_road_local ami_crossing_canal_road_general ami_crossing_canal_road_expressway   # 変わらないことの確かめ
```

## 結果どうしたか

B を `tools/blender/sheetlib/canal.py` と `addons/ami/src/ami_canal_scenic.png` に入れた（#1237）。`ami_canal`・運河の船庫・水路の踏切のシートはバイト単位で変わらない。
