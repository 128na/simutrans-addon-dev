# tools

複数のアドオンが使う道具。今は Blender でシートを描く道具と、描いた絵・ゲームの画面を測る道具が `blender/` にある（[ADR 0004](../docs/adr/0004-shared-blender-tools.md)）。精細化のラウンドで案を選ぶ画面を作る道具は、直下の [`pick_sheet.py`](#部品ごとに選ぶ画面pick_sheetpy)。

使うアドオン: AMI（[ADR 0005](../docs/adr/0005-ami-render-tool-conventions.md)）。[blender-poc](../addons/blender-poc/README.md) も使うが、凍結していて描き直さない。下の例は AMI で書く。

リポジトリの外（pak256）からも使う。外に出す口と、変えるときの決まりは [sheetlib-api.md](sheetlib-api.md)。

## 使い方

道具は、**アドオンのディレクトリで**動かす（出力と読み込みは、そのアドオンの `src/`・`work/` 以下）。`render_parallel.py` は、入口（`--entry`）が今の場所に無ければ 0 以外で止まる（#512）。

```powershell
cd addons\ami
& $env:SHEET_BLENDER -b --factory-startup --python-exit-code 1 --python blender/render.py -- ami_rail_ballast      # アドオンの入口
python -X utf8 ..\..\tools\blender\render_parallel.py --jobs 16 ami_rail_ballast ami_road_local          # 入口の対象を別プロセスで並列に
python -X utf8 ..\..\tools\blender\render_parallel.py --list                             # 入口の全対象の名前を出す（描かない）
& $env:SHEET_BLENDER -b --factory-startup --python ..\..\tools\blender\compose.py -- ami_road_local work\compose_road.png
```

## Blender の版と描画エンジンの識別子

`sheetlib.core.setup_scene()` は、描画エンジンを版に合わせて選ぶ（`core.pick_eevee`）。EEVEE の識別子は Blender の版で変わる。その版が持つ識別子の一覧（`render.bl_rna.properties["engine"]` の選択肢）から、`core.EEVEE_IDS` の先頭から順に最初に見つかったものを使う。

| 識別子 | 使われる版 | 備考 |
|---|---|---|
| `BLENDER_EEVEE_NEXT` | 4.2〜4.5 | 今の標準（4.5.16 LTS で確認）。両方あれば、こちらを優先 |
| `BLENDER_EEVEE` | 4.1 以前。5.x も見込み（未確認） | 5.x で戻ると見られるのは、外部の simutrans-blender-kit のコメントに基づく推測（記録 [2026-11-24_blender-kit-survey](../docs/records/2026-11-24_blender-kit-survey.md)） |

- 受け入れ条件の「識別子が無い版でも止まらない」は、片方が無い版で、もう片方を選んで描くこと。
- どちらも無いときは、候補と、その版にある識別子を示して止まる（黙って別のエンジン（Cycles など）で描かない）。選び方だけを変えていて、サンプル数などほかの設定は同じ。
- 4.5 では変更前と描いたシートがバイト単位で同じ（AMI 10 枚・blender-poc 10 枚で確認。#223）。4.1 以前・5.x は実機で未確認で、`BLENDER_EEVEE` に切り替わったときの絵（4.1 以前の EEVEE は別の実装）は同じとは限らない。
- 分岐の確認（リポジトリの直下から）: `& $env:SHEET_BLENDER -b --factory-startup --python tools/blender/test_engine_pick.py`。識別子の一覧を差し替えて 4 通りの分岐と、`setup_scene` が一覧を使っていることを確かめる。

## iss の元データ（`.ai`）の道具

手本の iss の `.ai`（Illustrator のファイル）を読む道具。使い方と癖は [iss-ai-source.md](../docs/reference/iss-ai-source.md)。

| 道具 | 中身 |
|---|---|
| `iss_ai_render.py` | `.ai` を PDF として PyMuPDF で開き、PNG に描く（表示のレイヤーだけ。隠しレイヤーは出ない） |
| `illustrator/export_iss_ai.ps1`・`illustrator/iss_ai_layers.jsx` | Illustrator が要る。COM で `.jsx` を流し、`.ai` のレイヤーの木（サブレイヤーまで再帰）とレイヤーごとの PNG・PDF を参照資料のフォルダの `iss_ai_layers/` に書き出す（40 個は 2026-12-02 に書き出し済み。#450。同じ物が 128na/iss の master の `src/ai_layers/` にもある）。`.ai` は保存しない |
| `iss_ai_layers.py` | 書き出した物を Illustrator なしで読む（`tree`・`find`・`render`）。隠しレイヤーも描ける |

PyMuPDF と Pillow は、リポジトリには入れない（`pip install --target <一時フォルダ>/pylib pymupdf`、`PYLIB` で指す）。

## ゲームの画面を測る道具（筋を拾う・描いたコマを数える）

撮った画面の欠陥を探して、どの絵が出しているかを確かめる道具（#428）。Python と numpy・Pillow で動き、Blender は要らない。引数の全部は `--help`。自己の確かめは `--self-test`（AMI の `check.sh` が流す）。

| 道具 | することと使い方 |
|---|---|
| `blender/screen_lines.py` | 直す前と後の画面（2 枚か、同じ名前の PNG の 2 フォルダ）から、新しく出た細い暗い縦の筋を拾う。直す前からある筋を探すときは `--all`、1 枚だけなら全部を出す。`--out` で候補の切り抜きを書く。**出るのは候補で、支柱や橋脚の縁も拾う。切り抜きを開いて目で確かめる。** `--min-height` は 128 が 12、256 が 24 を目安にする。明るめの壁の筋は `--bright 150` まで上げる |
| `blender/screen_cells.py` | シートのセルをゲームの並びに重ねて画面に合わせ、`--rect` の画素を描いたコマ（タイル・奥/手前）を数える。位置合わせの一致の割合も出す。`--tile 名前=x,y,行,列` でタイルを並べ、`--sheet` は何個でも渡せる（直す前・後）。`--front-rows` は、手前の絵を持つ way・壁が 4、持たない way が 0（持たない way に 4 を渡すと雪の絵を重ねる）。壁などを `+` で重ね、セルが違うときは `--tile` に `/行,列` を足す。256 は `--size 256` と 256 のシート。`--out` で画面・重ねた絵・コマの色分けを並べた図を書く。一致の割合が低いか次の候補と近いときは終了コード 1 |

画面は同じ位置・同じ拡大率で撮った物どうしを比べる。記録の比べの図（拡大して貼り合わせた画像）を画面の代わりにするときは、`--crop` で 1 枚分を切り出し、`--scale` で拡大を戻し、`--margin 0,0` を付ける。例（リニアの直線と斜めの継ぎ目に残る筋。#418。リポジトリの直下で）:

```powershell
python -X utf8 tools\blender\screen_lines.py addons\ami\docs\maglev418_joints_128.png --crop 528,0,1048,440 --scale 2 --margin 0,0
python -X utf8 tools\blender\screen_cells.py --screen addons\ami\docs\maglev418_joints_128.png --crop 528,0,1048,440 --scale 2 --margin 0,0 --sheet addons\ami\src\ami_maglev_guideway_single.png --front-rows 4 --tile e=15,1,0,8 --tile a=16,1,2,0 --tile b=16,2,2,2 --tile c=17,2,2,0 --tile d=17,3,2,2 --rect 146,151,147,165
```

2 つ目は、筋の 14 画素を `e` の手前の絵が描いたと出る。図は #418 の時点の画面で、シートはその後に描き直したので、一致の割合は低め（約 0.57。当時のシートなら 0.86）。

## シートのセルと雪の行（絵を自分で切り出すとき）

アドオンの `src/` のシートを読む台本を書くときは、行を決め打ちせず、dat の参照から引く。下の例の大きさと行は AMI の pak128 の物を 2026-12-31 に確かめた（[#2048](https://github.com/128na/simutrans-addon-dev/issues/2048)）。

- セルは、pak128 向けの描画が 256px、256 版（環境変数 `SHEET_PAK_SIZE=256`。シートは `src256/`）が 512px（`blender/sheetlib/core.py` の `CELL`）。
- dat の参照は `シート名.行.列,x,y`（行と列は 0 から。`x,y` は置く位置のずれで、切り出しには使わない）。
- 透明は色 (231, 255, 255)。RGBA のシートもある。
- 季節の番号は、way・橋・トンネル・踏切は 2 つ目の角括弧（`image[ns][1]`・`backimage[ns][1]`・`openimage[ns][1]`）、建物は 6 つ並ぶ角括弧の最後（`backimage[layout][y][x][高さ][コマ][季節]`）。
- 標識（`image[n]`）と車両（`emptyimage[n]`）の番号、角括弧が 1 つの `imageup[3]` などは季節ではない。

| 季節の数 | 番号の並び | 例（シートの行） |
|---|---|---|
| 1 | 季節の番号が無い。雪の絵は無い | `ami_apron_lane`・`ami_maglev_guide`（way-object）、`ami_guideway_car`（車両） |
| 2 | 0 夏、1 雪 | `ami_rail_ballast`（行 0〜3 が夏、4〜7 が雪）、`ami_airport_terminal_hall`（行 0〜3 が夏、4〜7 が雪。行は南北の升） |
| 5 | 0 夏、1 秋、2 冬、3 春、4 雪 | `ami_farmhouse_tsushi`（行がそのまま季節の番号。雪は行 4） |

建物の番号と季節の対応は、本体の `obj/gebaeude.cc` の `effective_season`（OTRP の 5826c4586）。建物の季節が 3 つなら雪は 1、4 つなら 2 で、最後の番号ではない（AMI には無い）。

- **行は季節だけで決まらない。** 手前の絵・升・向き・夜の灯・コマで行を分ける物があり、夏の行から雪の行までのずらしは種類で違う。way などの定義は [`blender/sheet_rows.py`](blender/sheet_rows.py) の `…_SNOW_ROWS`・`…_SNOW_ROW`。
- **雪のキーが夏と同じセルを指すことがある**（橋の手前の空のセルなど）。雪だけの絵を見るときは、夏のキーが指すセルを引く。

### dat を読む共通の関数

AMI の [`check_lib.py`](../addons/ami/blender/check_lib.py)（Blender を使わない）の `read_dats(src)`（物ごとの `obj`・`file`・`keys`）、`cell_of(値)`（`(シート名, 行, 列)`。参照でなければ `None`）、`CELL`（今の `SHEET_PAK_SIZE` のセルの画素数）、`SRC` を使う。セルの画素は [`zoom_preview.py`](zoom_preview.py) の `load_cell(画像, 行, 列, C.CELL)` が RGBA の配列で返す（シートの外なら止まる。numpy が要る）。雪のセルだけを取り出す例（`addons/ami` で流す。季節が 2 つと 5 つの物向け）:

```python
import re
import sys

sys.path[:0] = ["blender", "../../tools"]
import check_lib as C
from PIL import Image
from zoom_preview import load_cell


def snow_cells(name):
    """dat のファイル名（拡張子なし）の、雪の絵だけのセル (シート名, 行, 列)。雪の絵が無ければ空"""
    cells = {}  # 季節の番号 → セルの集まり
    for obj in C.read_dats(C.SRC):
        if obj["file"] != name + ".dat":
            continue
        for key, value in obj["keys"].items():
            index = re.findall(r"\[([^\]]*)\]", key)
            if len(index) == (6 if obj["obj"] == "building" else 2) and C.cell_of(value):
                cells.setdefault(int(index[-1]), set()).add(C.cell_of(value))
    last = max(cells, default=0)
    return sorted(cells[last] - cells[0]) if last else []


for sheet, row, col in snow_cells("ami_farmhouse_tsushi"):
    cell = load_cell(Image.open(f"{C.SRC}/{sheet}.png"), row, col, C.CELL)
    drawn = (cell[..., :3] != C.TRANSPARENT).any(-1)
    print(sheet, row, col, int(drawn.sum()))
```

## ゲームでの見え方の下見（`zoom_preview.py`）

シートのセルが、ゲームの画面でどう見えるかを、ゲームを起動せずに並べる（[#1218](https://github.com/128na/simutrans-addon-dev/issues/1218)）。pak256 の同じ名前の道具（128-bit-net/pak256 の b835f316）を下敷きにした。Pillow と numpy。Blender は要らない。

リポジトリの直下で流す。セルは dat と同じ「行,列」（`sheet.0.3` なら `0,3`）。

```powershell
python -X utf8 tools\zoom_preview.py addons\ami\src\ami_rail_ballast.png --back 0,3 --repeat 4x4 -o out.png
```

- 列は、元の色（PNG のまま）・昼（ゲームの色）・夜。行は既定で等倍・1/2・1/4・1/8 で、同じ大きさに拡大して並べる。`--before 前のシート.png` で、前の昼を先頭の列に足す
- `--zooms=1,3/4,5/8,1/2` のように分数でも渡せる（本体の倍率の 3/4・5/8・3/8）。3/4・5/8・3/8 は区画が元の画素を繰り返して読むので、時計の針・案内板の字のような 1〜2px の物は、等倍より広がることも消えることもある。分数の下見はゲームの画面との照合をしていない。分数の行の拡大は `--scale` に近い整数倍にするので、行の大きさが少し違う
- 別のシートの絵（建物の下の道など）は、`--under シート@行,列@x,y`（下）・`--over`（上）で重ねる。`x,y` はその絵の dat の位置合わせで、何度でも指定できる
- `--front 行,列` で手前の絵を重ねる。`--repeat 幅x高さ` は同じセルを敷き詰める（面のまだらを見る）。`--site` は敷地のタイルをシートから取る（建物）
- 既定は AMI の pak128（256px のセル、`--offset=-64,-32`、タイルの幅 128）。pak128 本家の形のシートは `--size 128 --offset=0,0`
- 再現するのは、色の段（不透明は 5 ビット、半透明は RGB343 と 31 段の濃さ）、特別な色の昼と夜、縮小（区画に特別な色か半透明があれば最初の 1 つ）。水・雪の地面と、会社ごとの色は入らない
- ゲームの画面との一致（2026-12-24、OTRP v64、pak128、16 ビットの画面、昼と夜〔段 4〕）: 線路の直線は 4 つの倍率で照合した画素が全部一致。中央分離帯の街灯（半透明の発光色）を道路に重ねた所は、等倍で全部一致、1/2・1/4・1/8 は 98.6%・94.7%・90.2%。縮小で光が隣のタイルと重なる所の違いの原因は確かめていない。並べた図（左は下見で出した道の画素をゲームの地面に重ねた合成、右がゲーム）: [zoom_preview_vs_game.png](../addons/ami/docs/zoom_preview_vs_game.png)

## ゲームの色で確かめる（`blender/game_colors.py`）

ゲームは色を R・G・B とも 8 段きざみに落とすので、元の PNG の弱い濃淡は段の中に収まって消える。描いた絵をゲームの色にした図と、横の隣と色が違う画素の割合を出す（#1375）。pak256 の `tools/game_colors.py` を写した物で、Pillow と numpy だけを使う。物差しの読み方と面の種類ごとの値は [pak-image-color.md](../docs/reference/pak-image-color.md#広い面の濃淡の物差し)。

- `render_parallel.py` は描いた後に `--brief` で自動で流し、基点（`origin/main` との分かれ目）と画素が変わったシートだけを 1 行ずつ出す（`SHEET_GAME_COLORS=0` で出さない）。濃淡がほぼ消えた絵（元の色の割合が 30% 以上で、ゲームの色が 15% 以下）には `★平ら` が付く。止める検査ではない
- 図は `work/game_colors/`。左から前の元の色・前のゲームの色・今の元の色・今のゲームの色で、上が等倍、下が 4 倍
- アイコン・カーソルのセル（シートの隣の `<名前>.icon_cells.txt`）は数えない（`--icons` で数える）
- 手で流すときは、アドオンのディレクトリで:

```powershell
python -X utf8 ../../tools/blender/game_colors.py src/ami_apron.png --base ami-v1.9
```

```powershell
python -X utf8 ../../tools/blender/game_colors.py --survey src
```

- 1 枚の中の面だけを測るときは `--spread 24`（灰色）・`--min`／`--max`（緑の明るさ）・`--near RRGGBB --tol`・`--rect x,y,幅,高さ`

## 路面に粒を入れる後処理（`blender/road_grain.py`）

道路と路面表示のシートの、路面の画素（中立の暗い灰）だけに骨材の細かい濃淡を足し、3 色を同じ 8 段に丸める（#1350）。AMI は `addons/ami/blender/render.py` の `ROAD_GRAIN_SHEETS` のシートに、描いた後に自動で掛ける。同じ絵に 2 度は掛けない（粒が重なる）。決まりは [road.md](../addons/ami/docs/objects/road.md) の「路面の色」。

## 芝を地面の草と雪にする後処理（`blender/turf_grain.py`）

ラウンドアバウトの路面表示の、輪の外の四隅と中央の島の芝の画素を、ゲームの温帯の草と雪の色と粒で塗る（#1443）。AMI は `addons/ami/blender/render.py` が、`ami_mark_roundabout`・`ami_mark_roundabout_b` を描いた後に自動で掛ける。決まりは [marking.md](../addons/ami/docs/objects/marking.md) の「ラウンドアバウトの路面表示の作り」。

## 坑口の屋根の草と雪を地面の粒にする後処理（`blender/portal_turf.py`）

トンネルの坑口の屋根の草と雪の上面の画素を、隣の地面と同じ細かさの粒で塗る（#1459）。AMI は `addons/ami/blender/render.py` の `PORTAL_SHEETS` のシートに、描いた後に自動で掛ける。描いたままの絵に掛ける（雪の上面は夏の行の草の色から決めるので、草を塗った後の絵では一部を取りこぼす）。決まりは [rail.md](../addons/ami/docs/objects/rail.md) の「坑口の見た目」。

## 空港の舗装に粒を入れる後処理（`blender/airport_grain.py`）

空港の舗装に、隣の段までの 1 画素の濃淡を入れる（#1375）。`sheetlib/airport.py` が、升の色を画素に写した後に自動で掛ける（シートではなく升の絵に掛ける。面の種類と帯の濃さが要るため）。もう 1 度掛けても変わらない。決まりは [airport.md](../addons/ami/docs/objects/airport.md) の「舗装の粒」。

## 灰色の段をそろえる後処理（`blender/level_greys.py`）

灰色の面が、ゲームの 16 ビットの色で緑・赤紫に寄るのを、描いた後に直す（[#1218](https://github.com/128na/simutrans-addon-dev/issues/1218)）。pak256 の `tools/greys.py` の `level_steps` を写した物。掛けて良くなる絵と悪くなる絵の見分けは [pak-image-color.md](../docs/reference/pak-image-color.md#灰色の面の色ずれと後処理)。

自分の絵に掛けるときは、`addons/ami/blender/render.py` の `LEVEL_GREYS` にシートの名前を 1 行足して、そのシートを描き直す（アイコンは `icons.py`。ほかのシートが読む絵なら、読む側も描き直す）。描く前に効き目を見るときは、リポジトリの直下で掛けた写しを作り、下見で前後を並べる。

```powershell
python -X utf8 tools\blender\level_greys.py addons\ami\src\ami_rail_depot.png -o work\leveled.png
```

```powershell
python -X utf8 tools\zoom_preview.py work\leveled.png --before addons\ami\src\ami_rail_depot.png --back 0,0 --offset=-64,-96 -o work\compare.png
```

- 対象は、R・G・B の差が 24 以下の画素。透過の色と、灰色に見える特殊色（灯り）は変えない。周りと 1 段だけ違う 1 画素の点は、周りの段にそろう（線は残る）
- アルファは見ない。8 段きざみを前提にしているので、半透明の画素（画面では RGB343）がある絵は、下見で確かめる
- 掛けてある絵（`LEVEL_GREYS` と、格納庫の手前の絵）に、もう一度この道具を掛けて比べない

## 部品ごとに選ぶ画面（`pick_sheet.py`）

精細化のラウンド（スキル [refine-rounds](../.claude/skills/refine-rounds/SKILL.md)）で、観点ごとの案を選ぶ人（スキルの「言葉」）に選んでもらう画面を作る（[#887](https://github.com/128na/simutrans-addon-dev/issues/887)）。AMI に限らず使える。Pillow が要る。Blender は使わない。画像は HTML に埋め込み、外の URL は読まないので、出力の 1 ファイルをブラウザで開くか `SendUserFile` で送る。

リポジトリの直下で流す（入力と出力は `addons/ami/work/` のような git 管理外に置く。直下の `work/` は無視されない）:

```powershell
python -X utf8 tools/pick_sheet.py addons\ami\work\pick.json addons\ami\work\pick.html
```

- 行 = 観点、列 = 土台と案。セルを押すと選び、もう一度押すと外れる。上の 1 行が選んだ組で、「写す」か、欄を選んで写す
- 画像は、画面の 1 画素の整数倍に最近傍で拡大する（Windows の表示の拡大率が 125% などでも歪まない）。倍率は入力の `scale`（画面の画素で何倍か。1 以上の整数。既定 4）と、画面の「拡大」で変える

### 答えの形

- 選ぶ（`mode` が `pick`、既定）: `観点の id=案の id` を `,` でつなぐ（例 `joint=2,snow=1`）。`0` は土台のまま。**選ばなかった観点は書かない。読む側は、書かれていない観点を土台（`0`）のままとする**（画面にも未選択の観点が出る）
- 対象選び（`mode` が `select`）: 印を付けた候補の id を `,` でつなぐ（例 `1,3,4`）。何も付けなければ空
- id には、空白・`,`・`=` を使えない

### 入力の JSON

画像のパスは、JSON のある場所から（絶対パスも可）。

```json
{
  "title": "住宅のラウンド 1",
  "scale": 4,
  "transparent": "#e7ffff",
  "background": "#5b7f3a",
  "axes": [
    {"id": "season", "label": "気候", "values": [
      {"id": "temperate", "label": "温暖", "background": "#5b7f3a"},
      {"id": "snow", "label": "雪", "background": "#e4e8ee"}]}
  ],
  "aspects": [
    {
      "id": "window", "label": "窓", "note": "枠とカーテン", "recommend": "1", "why": "昼でも読める",
      "base": {"temperate": {"path": "base.png", "crop": [0, 0, 128, 128]}, "snow": "base_snow.png"},
      "options": [{"id": "1", "label": "枠を明るく", "images": {"temperate": "w1.png", "snow": "w1_snow.png"}}]
    }
  ]
}
```

- `axes`: 画面で切り替える見本の種類（気候・向き・ゲームの画面とシートのセルなど）。何本でもよく、無くてもよい。値に `background`（透過の所の色）と `scale` を付けると、その値を選んでいる間だけ効く（複数の軸が指定したら、後の軸が勝つ）
- 画像（`base`・`images`）: パスか `{"path": …, "crop": [x, y, 幅, 高さ]}` を 1 つ書くと、全部の種類で同じ絵になる。種類ごとに変えるときは、軸の値の id を軸の順に `/` でつないだキー（`temperate/ns`）で並べる。欠けた組は「この種類の絵なし」と出て、件数を端末に出す
- `transparent`: この色の画素を透過にする（シートの透過色）
- `recommend`: おすすめの案の id（土台なら `0`）。画面に印が付き、「残りをおすすめで埋める」で、まだ選んでいない観点だけを選べる（対象選びでは、おすすめの候補に印が足される）
- 対象選びは `"mode": "select"` にし、`aspects` の代わりに `candidates` を書く。`tree`（意味の木）と `notes`（前置き）も付けられる。`tree` は入れ子のデータで書き、画面では線で結んで描く（罫線文字の文字列は、フォントでずれるので受け付けない）。節は文字列（葉）か `{"label": …, "note": …, "children": [ … ]}` で、一番上は節 1 つか節の一覧（ほかのキーはエラー）

```json
{"mode": "select", "title": "回す前の対象選び", "tree": {"label": "線路", "children": [{"label": "道床", "children": ["肩・のり面", "砕石"]}]},
 "candidates": [
   {"id": "1", "label": "道床の肩", "note": "肩を削って影を付ける", "recommend": true},
   {"id": "2", "label": "汚れの帯", "excluded": "前のラウンドで決着"}]}
```

`excluded` を書いた候補は「外した物」に理由つきで並び、付け直せる。`candidates` にも `images` を付けられる。

### 大きいとき（分割）

画像は縮めない（画素が変わると見比べられない）。出力が `--max-mb`（既定 8 MiB。開けなくなる大きさを測った値ではない）を超えるときは、観点（対象選びは候補）の単位で `出力-1.html`・`出力-2.html`…に分ける。各ファイルで得た行を `,` でつないで答える（空の行は飛ばす。読む側は空の要素を無視する）。1 つの観点だけで超えるときは止まるので、`crop` で小さく切り出すか `--max-mb` を上げる。分けたときは、前の回の同じ名前のファイルが残っていないかに気を付ける（書いたファイルは端末に出る）。

テストは `python -X utf8 -m unittest discover -s tools/ci -p "test_*.py"`（Pillow が無いと、この道具のテストは飛ぶ）。

## 共通とアドオンの設定の分け方

| どこ | 置くもの |
|---|---|
| `tools/blender/sheetlib/` | 描画の共通部分（パッケージ）。部品をそれが表す物ごとに分けてある（全部のモジュールはフォルダの中を見る。主なモジュールの役と import の向きは `sheetlib/__init__.py` の先頭の説明）。例: `core`（設定値・シーン・材質・形の部品・基準面 `Datum` と部品 `Part` の型）、`slab_parts`（スラブ軌道の部品。コンクリート道床・てん充層・スラブ・突起・締結装置と、スラブの上の汚れ。レールは `track_parts` のものを使う）、`tram_parts`（路面軌道の部品。コンクリートの床・縁の帯・レールの頭・溝・さびと、T字・十字のすき間埋め。レールの横位置は `track_parts` と同じ）、`track_parts`（線路: 道床・まくらぎ・レール・車止め・汚れ）、`deck_track`（桁・床の板の上に載せるまくらぎとレールの寸法・並べ方・材質の色。転車台・遷車台と水路の踏切が共通に使う。材質と物の名前は使う側が持つ。#353）、`wall_parts`（壁・基盤・橋・高架の橋脚。線路と道路で共通）、`catenary_parts`（架線: 柱・梁・吊り金具・トロリ線・ちょう架線・ハンガー）、`road_parts`（道路: 路面・縁石・歩道・白線・車線・汚れ・雪）、`road_ex`（道路の分岐の追加画像 = ex 画像の白線と轍の経路。`road_sheet` の `ex_switches`）、`assemble`（部品を経路ごとに組み立てる）、`cells`（セルの描画・特殊色・シート化）、`sheetlib`（線路・道路・トンネル・アイコンのシートと `run_targets`）、`sidewalk`（歩道の way のシート `sidewalk_sheet`。道路の隣のタイルに敷く別の way で、絵は自分のつながりだけで決まる。部品の寸法・材質は `road_parts` の歩道と同じ。引数 `paving`・`snow` で敷石と雪の絵の材質を替えられる）。シート名や、部品をどの版に使うかは持たない |
| `tools/blender/shared_parts.py`・`part_users.py` | 同じ見た目の部品の値を 1 か所に持ち、使うシートを一覧にする（#1617）。値と材質の名前は AMI の物だが、値を使う `sheetlib` から引くのでここに置く。使い方は [`addons/ami/README.md`](../addons/ami/README.md) の「共有の部品の値」 |
| `tools/blender/cell_dirs.py` | 途中のセル・マスクの置き場を対象ごとに分ける（`work/c/<対象>/`。#1631）。`render_parallel.py` と `sheetlib/core.py` が読む。Blender を使わない |
| `tools/blender/run_checks.py` | 描く対象の引数と、比べる画像の確かめ（対象 0・比べる物なしで黙って正常に終わらないようにする。#573） |
| `tools/blender/sheet_settings.py` | 設定値: 並列数（`JOBS`、環境変数 `SHEET_JOBS`）・描画の枠（`SLOTS`・`SLOT_DIR`、`SHEET_SLOTS`・`SHEET_SLOT_DIR`）・描画の優先度（`PRIORITY`、`SHEET_PRIORITY`。既定は低）・Blender の場所（`SHEET_BLENDER`）・モード（`SHEET_LAYOUT`・`SHEET_ONLY`）・pak の大きさ（`SHEET_PAK_SIZE`。タイルの幅の画素数。既定 128 = pak128、128 の整数倍だけ。`SCALE`・`PAKSET`・`SUFFIX` も出す。出力は `src256/` などに分ける。#266）。Blender を使わないので `render_parallel.py` も読む |
| `tools/blender/sheet_rows.py` | シートの行の並び（雪の絵・手前の絵の行のずらし。`WAY_SNOW_ROWS`・`WALL_FRONT_ROW`・`DEPOT_SNOW_ROW` など）、車庫・操車場の layout の数（`DEPOT_LAYOUTS`・`YARD_LAYOUTS`）、車庫・操車場・道路標識のアイコン・カーソルのセル（`DEPOT_ICON_CELL` など）、踏切の列（`CROSSING_COLS`・`NARROW_RAIL_CROSSING_COLS`）、車庫・操車場の dat の offset（`BUILDING_OFFSET`）、斜張橋に見せる way のタイルごとの土台の段（`STAYED_BASES`）とアイコン・カーソルのセル（`STAYED_ICON_CELL` など）、盛土の建物の layout の数（`EMBANKMENT_BUILDING_LAYOUT_COUNT`）と、シートの列の並び（`embankment_building_cells`。1x2 の物を含む。#1139）の唯一の定義。描く側（`sheetlib`）と dat を書く側（AMI の `ami_dat.py`）が同じ値をここから読む（片方だけ直して、dat が別の行の絵を指すのを防ぐ。#302）。Blender を使わない。種類ごとの描き方の値（全アドオン共通）だけを置き、どの物がどの並びを使うか（手前の絵を持つ way など）はアドオンの側（AMI は `catalog.py`）に置く |
| `tools/blender/donor_dat.py` | 分岐の追加画像の「提供用」の dat の名前（`DONOR_DAT`）と、物の名前の末尾（`DONOR_SUFFIX`）の唯一の定義。AMI の `ami_dat.py`・`build.py`・`icons.py` などがここから引く（使う所は `git grep donor_dat` で見る。#438）。Blender を使わない |
| `tools/blender/marking_kinds.py` | 路面表示の種類ごとの表（`KINDS`。種類の一覧・絵のあるセル・カーソルのセル・アイコンの絵と字・雪の絵を持つか）の唯一の定義。描く側（`sheetlib` の `marking.py`）と、AMI の `ami_dat.py`・`icons.py`・`catalog.py` がここから読む。Blender を使わない。種類を足すときに触る表はこれだけで、ほかは描く関数（`marking.py` の `marking_jobs`）と、材質を変える種類なら AMI の `render.py`（`MARKING_COLOR_ARGS` など）。描いたセルが表の `cells` と違えば `marking_sheet` が止める（#352） |
| `tools/blender/` のそのほか | 判定・比較・確認の道具（`profile_sheet`（描画の時間の内訳を測る）・`busy_measure`（画面のくどさの数値。物差しは `docs/reference/way-detail-measures.md` の 11 章）・`half_measure`（1/2 の画面の粒を、シートを本体と同じ 2×2 の平均で縮めて測る）・`compose`・`ingame_diff`・`seam_judge`・`slope_measure`・`sheet_diff`・`sheet_audit`（dat が参照するセルの欠陥の候補を数値で探す）・`special`・`special_preview`・`zoom`・`hcat`・`grid`（画面の同じ範囲を切り出して格子に並べる）・`shift_diff`（2 枚の画面を片方ずらして物の差を数える。高架と地上の絵が同じかを見る）・`ref_measure`・`check`）と並列描画（`render_parallel`。作業者どうしで共有する描画の枠は `render_slots`。ほかの対象のシートを読む対象を後に始める順は `render_order`（アドオンは入口の隣の `render_after.py` に書く。#539。足りない順は、描いた後に印の控えの読み書きから拾って警告する。#611）） |
| `addons/<アドオン>/blender/render.py` | アドオンのシートの入口。`sys.path` に `tools/blender` を足して `sheetlib` を import し、描き分け（`R.TRACK_PROFILES`・`R.ROAD_PROFILES` への登録）と、対象名 → 描く関数の対応（`SHEETS`）を決めて `R.run_targets(SHEETS, 既定の対象)` を呼ぶ |
| `addons/<アドオン>/blender/addon_config.py` | 判定・比較の道具が読む設定。`PREFIX`（ゲームのタイル一覧でこのアドオンの道を見分ける名前の接頭辞）・`SHEETS`（道の名前 → シート名）・`DIAG_CURVE_SHEETS`（カーブに斜めの絵を使うシート） |
| `addons/<アドオン>/blender/` のそのほか | アドオンの dat の書き出し（`track_dat.py` など）・アドオン固有の確認（`preview.py`・`icons_only.py`）。dat の中身はアドオンの値なので共通には置かない |
| `addons/<アドオン>/ingame/` | ゲームで見本を敷くスクリプト。アドオンの名前（`bpoc_*` など）を使うのでアドオンに置く |

- `sheetlib` の `TRACK_PROFILES`・`ROAD_PROFILES` は、入口が登録する。共通の描画が名前で引くのは `TRACK_PROFILES["new"]`（トンネル）と、プロファイルを渡されなかったときの `ROAD_PROFILES["street"]`・`["expressway"]`（`build_road` の `prof`・`tunnel_sheet` の `road_profile` の既定。blender-poc が登録する）。`road_sheet` は自分のプロファイルを `build_road` に渡すので、ほかの名前で登録した道路（AMI の `road_local` など）でもこの名前は要らない
- 描き分けに書けるキーは `sheetlib/core.py` の `TRACK_PROFILE_KEYS`・`ROAD_PROFILE_KEYS` だけで、ほかのキーがあれば `check_profile_keys` が止める（綴りの違うキーが黙って既定値になるのを防ぐ）。入口が登録の後に呼び、`track_sheet`・`road_sheet`・`tunnel_sheet` も描く前に呼ぶ。読むキーを足すときは一覧にも足す
- 道路の描き分けのキー（AMI の道路。#21）。どれも無くてよく、無ければ blender-poc の道路と同じ絵になる:
  - `center`: 中央線の種類。`"solid"`（実線。既定）・`"dash"`（破線）・`"dash_wide"`（広い破線。直線 2・斜め 1 で線の割合 0.4。`road_parts.CENTER_DASHES_WIDE`・`CENTER_DASH_FRAC_WIDE`。白線の種類は `"cdash_wide"`。高速道路。#257）・`None`（中央線なし）。破線は白線の種類 `"cdash"` で、タイルの中の長さ（直線 10・斜め 10/√2）を `road_parts.CENTER_DASHES` 本に割り、タイルの辺がすき間の中ほどに来るように置く（`core.tile_dashes`）。直線・斜め・坂の継ぎ目で区切りがそろう。分岐の口の路側線の点線（`"dash"`）は今までどおり
  - `switches`: 真なら分岐の絵（OTRP の switch 画像）のセルを行 2・3 の列 10〜14 に描き、シートを 15 列にする（`expressway` の道路だけ。中身は `road_sheet` の `switch_lines`）
  - `ex_switches`: 分岐の追加画像（ex 画像。Y字分岐を行 0、三方分岐を行 1 の列 10〜13。#210）の白線と轍を描く。経路は元の T字・十字と同じ。腕の形は `curve`（`"arc"` は円弧、`"ell"` は T字・十字の白線、無ければ斜めの直線）に合わせる（`road_ex.py`）。分岐の絵だけが変わったかを dat のキーで確かめると、この追加画像のセル（行 0・1、列 10〜13）を見逃す（提供用の dat がそのセルを指す）。セルの行と列で見る（#1273）
  - `switch_ruts`: T字の分岐の絵の 1・2 を、どちらも枝の無い側を実線でふさいだ T字の白線にし、轍（走行跡）を直進と枝へのカーブ 1 本だけにする（カーブの向きは `road_parts.SWITCH_RUT_ARCS`）
  - `priority_cross`: 十字の分岐の絵（`nsew1`・`nsew2`）を、優先道路のある十字にする（`nsew1` は南北、`nsew2` は東西が優先。従道路に停止線。`road_sheet` の `priority_lines`）
  - `drive_left`: `priority_cross` の停止線の通行の側。真（既定）は左側通行、偽は右側通行
  - `open_cross`: 通常の十字を、交差点の中に白線を通さない開いた十字にする。無ければ、東西の中央線と両側の点線（blender-poc の高速道路の十字）
  - `strip`（AMI #802）: 片側 1 車線の帯の道路。`{side: "front"|"back", half, edge}`。経路を帯の中心へ寄せ、帯の外の路面と雪の板を削る。走行跡・分岐の絵・近い斜めは描かない（`sheetlib.py`。直線・坂・行き止まりは `strip_jobs`・`_cut_to_strip`、カーブ・T 字・十字・斜めは `strip_shape_jobs`・`strip_diag_paths`・`_keep_strips`。#1088）
  - `open_tee`: 通常の T字を、開いた十字と同じ見た目にする（全部の腕の中央線・車線の線を口で切り、角の路側線と枝の無い側の実線だけ。#525）。`expressway` で `open_cross` の描き分けだけで、ほかは止まる。壁のある版の T 字の白線にも効く（見た目は未確認）。分岐の絵（1・2）と追加画像は変わらないので、分岐の絵を dat に入れる道路では、本体が自動で選ぶ「1」の T 字は開いた見た目にならない
  - `corner_arcs`: 分岐の絵（T字・十字・1・2・優先道路の十字）で、隣り合う腕の路側線を角で円弧（`road_parts.EDGE_CORNER_R`）でつなぐ
  - 壁を way-object に分ける版（AMI の道路の壁・基盤の版・高架・橋。#22）のキー。意味は線路の同じ名前のキーと同じ（下の「壁を way-object に分けるためのキー」「高架と橋脚」）: `wall_sheet`・`write_walls`・`wall_only`・`curve_cells`・`elev_body`（躯体の深さ `body_d`、壁の外の面から内へ止める幅 `body_inset`、材質 `body_mat`。既定は高架の `ELEV_BODY_D`・`ELEV_BODY_INSET`・`_M_ELEV_BODY`。橋の桁は `body_inset=0` と桁の材質）・`pier_box`（橋の柱。無ければ POC の橋の柱）。`wall_sheet` の坂のセルは、`build_road` の `tall_pad` で壁をタイルの外へ `SLOPE_WALL_PAD` だけ残す（線路と同じ）
  - `switches` 以外のこの 5 つは、AMI の道路の分岐の絵の作り（記録 [2026-11-20_ami-road-switch-design](../docs/records/2026-11-20_ami-road-switch-design.md)）。AMI はこの絵を dat にも入れる（#46）
  - 路面の色を替えるときは `skin` に `road_parts.asphalt_skin(tag, 暗い色, 明るい色, spec, ramp)` を渡す。アスファルト・走行跡・路肩のまだらの雪を同じ 2 色から作る（blender-poc と AMI の高速道路は `EXPWY_ASPHALT`）。`ramp` は路面のまだらの色の段の位置で、既定は前と同じ絵
  - `snow_skin`: 雪の絵の材質の差し替え（部品の名前 → 材質）。`ROAD_SNOW_SKIN` に重ねる。道路の坑口（`tunnel_sheet`）も使う
  - `mat_skin`: 材質の名前（`material()` に渡す名前）→ 材質を返す関数。壁・基盤・躯体など、部品の名前の `skin` で届かない材質を、描くあいだだけ替える（`core.named_materials`）。`road_sheet` と道路の坑口が使う。橋脚は `pier_sheet`・`pier_gate_sheet` の引数 `mat_skin` で渡す
- 線路の描き分けのうち、軌道の種類を増やすためのキー（#20 の前準備）。どれも無くてよく、無ければ今の線路と同じ絵になる。`replace`・`skin`・`groups` は今までどおり一緒に使える:
  - `track_parts`: 本体の部品（既定 `TRACK_PARTS`）を丸ごと置き換える。`track_sheet`・`tunnel_sheet`・線路のアイコンは `track_body_parts(prof)` で本体の部品を引く（アイコンには `replace` を当てない）
  - `parts`: 追加の部品。シートに描く部品は `track_sheet_parts(prof)` が決める（本体 + `parts` + `TRACK_EXTRAS` に `replace` を当てたもの）。アドオンの `R.TRACK_EXTRAS += ...` は `R` の名前を付け替えるだけで効かないので、このキーで渡す。足した部品の色は `sheetlib/layout_colors.py` に足す
  - `bed_fills`: 分岐（`diag_curves` の T字・十字）の直線と斜めの間のすき間を埋める層。`{部品の名前: (上面の半幅, 板の下面の高さ, 板の上面の高さ)}` で、書いた順に埋める（複数の層を埋められる）。斜めの部分の横幅の倍率は、その部品の `width` で決まる。無ければ `BED_FILLS`（`ballast` だけ。`ballast` が無い部品の組では何も埋めない）。指定した名前の部品が無いときは止まる。分岐の絵 1・2 と ex 画像のセルでは、この層の部品（`group` が `body` のもの）は走行面の経路だけで作り、すき間は埋めない（線路の無い向きに道床を敷かない。高架（`elev_body` のある物のうち、道床の層がある物）だけは、その所に道床と同じ色の薄い板 `FLAT_FILL_H` を敷く。#676）
  - `cell_fills`: セルの経路全部から形を作る部品。`(部品, make)` の組の並びで、`make(経路の並び)` が形（None なら描かない）を返す。その部品と同じ基準面の部品がセルにあるときだけ描く（路面軌道の `TRAM_CELL_FILLS`）
  - `snow_skin`: 雪の絵だけの材質の差し替え（部品の名前 → 材質）。`track_skin` の雪の結果に重ねる（`track_profile_skin`。夏の絵の `skin` と対）。`track_sheet` とトンネルの坑口の両方に効く
  - `snow_groups`: 雪の絵だけで足す部品のまとまり（`Part` の `group` の名前。AMI の懸垂式の梁の雪の板 `susp_snow`。#1258）
  - `fill_open: true`: `bed_fills` の埋めの板を上の面だけにする（手前の側面が陰になって 1px の暗い線に見えるとき。AMI の狭軌。#1248）
  - `anchor`・`cy`: 絵の基準位置（タイルの中心をセルの何行目に映すか）と、持ち分の菱形の中心の行。無ければ線路と同じ `128 + BALLAST_DY`・`GROUND_CY`。道路の上に重ねる路面軌道（AMI の `ami_tram`。#23）は道路と同じ `ROAD_CY` にし、`spill` を 0 にする
  - `slope_spill`: 坂のタイルだけの `spill`（無ければ `spill`）。`spill` 0 の線路は、拡大・縮小の表示で坂の下の端に地面の線が出るので 1 行にする（AMI の旧描画位置。#1961）
  - `floor_skirt`: トンネルの坑口（`tunnel_sheet`）だけが読む基準面（`Datum`）。指定すると、坑内の床の下に、この基準面まで下げた床をもう 1 枚足す。基準面を動かさない（`datums` が `FLAT` の）床は手前の辺の下の 1 行に届かず地面が見えるので、そこを埋める（AMI の旧描画位置の線路・モノレール・常電導リニア（`ami_maglev_beam`）の坑口。#649）
  - `fill_back_band`: 真なら、256 で平らなタイルのつながる奥の辺の上の帯も塗る（`track_own_exits` が持ち分に `exits` を空で渡す）。路面軌道は道路と同じタイルに重なり、道路がつながらない辺で塗った道路の端をレールで覆うために付ける（#365）
- 路面軌道の部品（`tram_parts`。AMI の `ami_tram`）: `TRAM_TRACK_PARTS`（`track_parts` に渡す。縁の帯の板・コンクリートの床・溝・レールの頭。どれも路面の高さ 0 のすぐ上の薄い板。画面で横向きの斜めでは頭と溝を太くする）、`TRAM_CELL_FILLS`（`cell_fills` に渡す。T字・十字の床のすき間を埋める）、`TRAM_WEAR_REPLACE`（`replace` に渡す。線路の汚れ `rust0`・`rust1`・`oil` を床の上の帯に差し替え、まくらぎのさびを消す）、`TRAM_SNOW_SKIN`（`snow_skin` に渡す。雪の絵でも汚れを夏の材質のままにする）。床と縁の帯は基準面 `tram_bed`（`FLAT` にある。スラブ軌道の `slab_bed` と同じく、分岐の絵で作り直さない）に乗る。縁の帯は床の全幅の明るい板を床の下に敷いて作るので、T字・十字ではつないだ床の外周にだけ出る
- 線路の描き分けのうち、壁を way-object に分けるためのキー（AMI の基盤の版。#16）:
  - `wall_sheet`: 壁を way の絵に描かず、このシート名の壁の way-object のシートに描く。上 4 行が奥、下 4 行（`WALL_FRONT_ROW` から）が手前の絵。`diag_curves` と一緒に使える（斜めの部品は `assemble` の `path_opts` で、直線と斜めの部品を 1 回でまとめて切り分ける）
  - `diag_curve_cells`: カーブのセルだけを斜めの直線の形にする（`diag_curves` と違い、T字・十字・分岐の絵のカーブは弧のまま。カーブのセルは描く。AMI のリニアの超電導・チューブ式。#418）
  - `curve_bend`: カーブのセルを、辺からこの長さだけ直線で入ってから 45 度に折れる形（`edge_bend`）にする。基準面の下げで、画面で縦向きの斜めと隣の直線が辺の上で左右にずれる段を無くす（AMI のリニア。#1882）
  - `curve_end_stubs`: `curve_sw` のセルに、西の隣の直線の壁を指定の長さだけ延ばして足し、隣の端の切り口を覆う（手前の壁は手前の絵、奥の壁は奥の絵。延長の先の面は消し、裏面を描かない。`cull_diag_wall_ends` と一緒に使う。AMI のリニア。#418）
  - `cull_diag_wall_ends`（`curve_end_stubs` の延長にも当てる）: 壁の way-object のシートと、壁を way の絵に焼き込むシート（`track_sheet` はどちらの枝でも `render_layers` に渡す。焼き込む側で真の描き分けはこの時点で無い）で、画面で縦向きの斜め（北東⇔南西）のタイルの側壁（`wallL`・`wallR` のうち横幅の倍率が 1 より小さいもの）を、裏面を描かずに描く（`render_layers` の `cull_diag_wall_ends`）。タイルの境で切り口の面を取った（`open_ends`）壁の口から、壁の中（影で暗い）が見えなくなり、口は透明になる。斜めのタイルの手前の絵が、隣の行き止まりのタイルの奥の壁の絵より後に描かれ、角に暗い縦線が出た（AMI #63）。ほかの部品には当てない（行き止まりの端の壁は、基準面の分だけタイルの外へ動いて外の面ごと切り口として取られ、口から見える壁の中が外の面の代わりになっている。画面で横向きの斜めの側壁は、口が長い面の端より画面で約 2px 先へ出ていて、消すと隣の壁との間に草が出た）。既定は偽（blender-poc のシートは変えない）
  - `curve_cells`: `diag_curves` でも、カーブのセルを斜めの形で別に描く（斜めのタイルの切り抜き `_diag_open_cut` をかけない）
  - `wall_stubs_min`: 分岐・十字のセルで、x・y 方向の幅がどちらもこの値より小さい側壁（`wallL`・`wallR`）の切れを、壁のシートを書く前に消す（基盤の切り抜きは変えない。AMI の線路の壁。旧描画位置 0.5、新描画位置 0.75。#1006・#1259）
  - `wall_corners_drop`: 真なら、片側の壁の版（`walls` が `back`・`front`）の分岐・十字のセルで、画面で縦向きの経路（北と東・南と西をつなぐ）の側壁を、壁のシートを書く前に消す（基盤の切り抜きは変えない。両側の壁の版の角は残す。AMI の線路の壁。#1297）
  - `wall_stubs_keep_side`: `wall_stubs_min` で切れを消した側壁を、消す前の範囲の中心で手前と奥に分ける（印 `near_centre`。消すと中心がずれて入れ替わることがある。AMI の新描画位置の線路の壁。#1259）
  - `tall_pad`: 高さのある部品を辺より長く残す余白（既定 `TALL_PAD`）。手前の絵の行（`front_row`）が無い物の高さのある部品は、手前と奥に分けず奥の絵に描く（跨座式モノレールの桁。#375）
  - `diag_widths`: 斜めの部分の横幅の倍率を替える（部品の `width` の名前 `gauge`・`bed` → 倍率）。指定の無い名前は `DIAG_WIDTHS`（`gauge` は 2/√10、`bed` は 1/√2）のまま（#532）
  - `wall_sheet` の坂のセルは、壁をタイルの外へ `SLOPE_WALL_PAD` だけ残し、壁の持ち分を左右へ 1 列広げる（坂の上の平らなタイルの壁との 1px のすき間を埋める）。`path_opts` の組み立てでは、ほかの経路の通り道で壁を削るのは、その経路が壁の側にあるときだけにし、斜めの部分の壁はタイルの辺で切る
- 架線（AMI の架線つきの壁。#17）: 部品は `sheetlib/catenary_parts.py`（柱・梁・吊り金具・トロリ線・ちょう架線・ハンガー。名前は `cat_` で始まる）。`groups` に `catenary`（線）と `catenary_support`（柱・梁・吊り金具）を足した版が作る
  - `select_walls` は架線の部品を壁に数えない。柱は壁と同じ決め方で残すか消し（`center` は無し）、梁・トロリ線はいつも残す。`catenary_support` は経路が 1 本のセルだけに作る
  - 梁は `trim_catenary` で、残した側壁の外側を削る（壁の無い側はタイルの端まで延びて、隣の線の梁とつながる）
  - `Part.front` の部品（梁・吊り金具・トロリ線）は、位置に関わらず手前の絵（`frontimage`）に描く（`render_layers`）
  - 細い部品（`Part.thin`。架線のトロリ線・ちょう架線）: 1px ほどの線は、全部の画素が半透明になり、高さのある部品の層で半透明の画素を捨てる処理（不透明度 250 未満）で消える。`render_layers` は細い部品だけをもう 1 回描き、捨てた画素のうち不透明度 `THIN_ALPHA`（128）以上の所を不透明にして足す（細い部品のある層だけ、1 回多く描く）
  - 広げる部品（`Part.widen`。架線の梁）: 斜めのタイルの梁は、タイルの角を通って隣の斜めのタイルの梁とつながる。角でちょうど切ると梁の幅が楔形に細り、菱形の角の列はどちらのタイルの持ち分にも入らないので、隙間が見えた。斜めのタイルでは角の先まで切り残し（`WIDEN_PAD`）、`render_layers` で梁だけをもう 1 回描いて、持ち分を左右へ 1 列広げた範囲で足す（2026-11-18）。斜めの梁の長さは `CAT_BEAM_REACH_DIAG`（反対の角まで）。近い斜めの分け合うタイル用のシートは、`beam_part(CAT_BEAM_REACH_TWIN)`（タイルの中心の先まで）を `"replace"` で差し替えて描く
  - 吊り金具・ハンガーのような 1px の縦線は、画面の横の位置を画素の中心に乗せる（`catenary_parts._snap_x`。セルの中心は画素の境）
  - それでも、線の中心が画素の境に来ると半透明の 2 列（2 行）に分かれて、太く見えるか消える。斜めの線は半画素ずらして画素の中心に乗せる（`CAT_DIAG_SHIFT`・`CAT_DIAG_SHIFT_Z`）。直線は傾き 2:1 なので、太さ（`CAT_WIRE_W`・`CAT_WIRE_H`）で 1 行に 2px ずつの階段になるようにした。上下 2 本の線は、間をちょうど 4px（`H / 4`）にして、画素への乗り方をそろえる（2026-11-18）
  - 高さのある部品の層は、架線を足した版と壁だけの版で、壁の画素が減らないことを確かめた（レイアウト検証用モードのシートで、壁だけの版の不透明な画素が透明になった所は 0。変わった画素は架線と重なる所か、架線と壁の境の混ざった色。2026-11-18）
  - 描き分けのキー: `rise`（高さのある部品の持ち分を上へ広げる行数。既定は壁の `WALL_RISE`。架線は `CAT_RISE`）、`wall_only`（way のシートを書かず、壁の way-object のシートだけを書く。`sheet` は作業ファイルの名前にだけ使うので、同じ way の別の対象と違う名前にする）、`wall_label`（壁の way-object のアイコンの文字。既定は `W`）、`wall_icon_keep`（壁の way-object の仮のアイコンを、`skip_placeholder_icons` の後も描く。どの dat も指さないセル向け。#753）
- 高架と橋脚（AMI の高架の版。#18）:
  - 描き分けのキー: `elev_body`（基盤の下に躯体を足す。`build_base` を `z0=-BASE_H`・`depth=ELEV_BODY_D`・`wu=WALL_U - ELEV_BODY_INSET` で呼び、基盤と同じ決め方で削る。斜めの壁の無い側は `_diag_open_cut(..., inset=ELEV_BODY_DIAG_INSET)` で、基盤と同じ下ほど中心線へ寄る切り口で切る。縦に切ると、奥の線の躯体の切り口が手前の線の床の上に出た）、`write_walls`（False で壁の way-object のシートを書かない。壁を選ぶ処理は基盤の版と同じなので、基盤・躯体の削り方は壁の way-object と合う）。持ち分を下へ広げる行数は `ELEV_BODY_LOWER`（`lower`）
  - `build_base` の `z0`・`depth`・`name`、`_diag_open_cut` の `inset` は、既定の値で前と同じ形になる（既存のシートは画素単位で変わらないことを、blender-poc の描画対象 29 個（`src/` で追跡しているシート 28 枚と、`work/` に書くアイコンの一覧）と AMI の既存の対象で確かめた。2026-11-18、#36 の時点）
  - 道路の `bake_walls` の分岐の切り替わった絵（nse1〜sew2）は、`wall_sheet` の版と同じく枝の経路つきで壁・基盤・躯体を作る（`_road_sheet`。経路を足す条件が `wall_sheet` だけだと、枝の口に壁が立った。#1832。`tools/ci/test_bake_walls_road.py`）。高架の雪の縁の直し（`_heal_deck_edge`。#1314）は、重ねた絵 `_full.png` でも本体の持ち分マスクを読む（前は無い `_full_own.png` を読んで落ちた）
  - 欄干（壁を way の絵に焼き込む版。#532）: `wall_sheet` のある描き分けに `bake_walls: true`（真偽値の描き分けのキー。寸法の設定ではない。`dict(元, …)` で派生を作ると引き継がれるので、`wall_only` の派生には足さない）を足すと、`track_sheet`・`road_sheet` は `wall_sheet`・`write_walls`・`wall_only` を外して `walls="both"` にし、`groups` に `wall` が無ければ足す。高架で手前の壁を車両の前に描くときは `front_row`（`sheet_rows.WAY_FRONT_ROW`）を足し、dat は `ami_dat.dat_text(..., front=True)` で書く。`front_row` が無ければ、線路も道路も高さのある部品を奥の絵に重ねる。橋には `front_row` を足さない（橋の dat は手前の絵を持たず、雪の行が 4 行下に固定なので、雪の絵がずれる。橋の手前の欄干はまだ描けない。#525）。AMI の橋の柱の太さは、既定では `bridge_parts` の固定値で、寸法の `bridge.box_across`・`box_along`（線路）、`pier.road_across`・`bridge.road_box_along`（道路）のどれかを書くと、橋が前の作りに替わって寸法に従う（下の寸法のキーの表の `bridge.box_across` の行）
  - `ELEV_BODY_D` を 1.0 から 0.25 に浅くした変更（2 階建てバスを高架の下に通すため。PR #37、2026-11-18）では、AMI の高架の 4 版（`ami_rail_ballast_elev_<版>`）と橋脚の 2 種（`ami_pier_rail`・`ami_pier_rail_gate`）のシートだけが変わる。blender-poc と AMI のほかのシートは画素単位で変わらないことを、描き直して確かめた
  - `pier_sheet(sheet, datums, label, across, anchor, cy, top_drop, diag_k, style)`: 橋脚の way のシート（線路と同じセルの並び、4 × 10）。経路の中ほどに柱を 1 本（近い斜めは 2 本。寸法の `pier.end_inset` を書くと直線と坂は両端に 2 本）立て、上端を高架の躯体の下面に `PIER_TOP_OVERLAP` 重ね、下端は地面の下 `PIER_FOOT` まで。坂は `apply_slope` で地面の坂を当てる。持ち分は地面の菱形を `PIER_RISE` 行上へ広げたもので、不透明度 250 未満を捨てる。道路用の橋脚（AMI の `ami_pier_road`。#22）のために次の引数を足した。`anchor`・`cy`（絵の基準位置と持ち分の菱形の中心。既定は線路の way と同じで、道路は `ROAD_CY`）、`top_drop`（上端を下げる量。道路の高架は基盤を路面の板の下へ `ROAD_BASE_DROP` 下げてある）、`diag_k`（斜めの柱の横切る向きの長さの倍率。道路は 1/√2）、`style`（アイコンの背景）、`mat_skin`（描くあいだだけの材質の名前による差し替え。道路の描き分けの `mat_skin` と同じ）、`body`（柱の形と材質を作る関数。`concrete_parts.pier_body`。渡すと `mat_skin` と寸法の `pier.cap_across` は効かない。#1220）。既定の値で前と同じ形になる
  - `pier_gate_sheet(sheet, datums, label, mat_skin)`: 門型の橋脚の way のシート（8 × 10。行 0〜3 が奥の絵、行 `PIER_GATE_FRONT_ROW`〜 が手前の絵）。部品は `_gate_parts` が経路ごとに決める（経路が出る手前の辺（南・東）に門、行き止まりは閉じた側の辺にも門、斜めは中心の柱と外の角への片持ちの梁）。柱と梁の上端は躯体の下面に `PIER_GATE_BEAM_EMBED` 食い込ませ、梁は躯体の下面より `PIER_GATE_BEAM_SHOW` 下まで。寸法は `PIER_GATE_POST`・`PIER_GATE_CLEAR`（`wall_parts.py`）。手前の絵は北西の角の柱と経路より奥の中心の柱を除く（`_GATE_CENTER_FRONT`）。高さ・坂・持ち分は `pier_sheet` と同じ。`mat_skin` は `pier_sheet` と同じ材質の名前による差し替え（#83）。柱と梁の材質の名前は角・辺ごとに `pier_post_<角>`・`pier_beam_<辺>` なので、差し替えの表にはその名前で入れる
- 橋とトンネル（AMI の在来線。#19）:
  - 橋は `track_sheet` の橋の作り（`starts`・`piers`。blender-poc の橋）に、次の描き分けのキーを足した。`pier_box`（橋脚の柱の `(横切る向きの長さ, 沿う向きの長さ, 材質)`。無ければ POC の橋の柱）、`badge`（アイコンの印。無ければ `walls` から引く）、`bridge_dress`（躯体を鋼の桁と、桁の端が乗る台に差し替える関数。線路・道路の橋の台は欠きを作らず、桁は台の面で止まる〔#2125・#2130〕。`road_sheet` も同じ。`bridge_parts` の `rail_bridge`・`road_bridge` が、柱の太さと `lower` を合わせて返す。無ければ前と同じ絵。#1220）。床・端の坂の躯体（`rampbody`）・坂から始まる端の躯体（`build_start_body`）の横幅は、どれも既定の壁の外の面まで（`WALL_U + WALL_W`）。`solid` の描き分けでは、端の坂と坂から始まる端のセルで `lower`（持ち分を下へ広げる行数）を使わない。広げると、坂の低い側で地面より下の基盤・躯体まで描かれ、隣の地上の線路の上に帯が出た（2026-11-18）。`solid` と `lower` を両方持つのは AMI の橋だけなので、ほかのシートは変わらない（blender-poc の `track_bridge` と AMI の `ami_rail_ballast_elev_single`・`ami_pier_rail` を描き直して確かめた）
  - `tunnel_sheet(kind, profile, sheet, label, road_profile, mat_skin)`: `profile` で道床・レールの描き分け（`kind="track"` のときだけ。`TRACK_PROFILES` の名前。`replace`・夏の `skin` も使う）、`sheet` でシート・アイコンの名前、`label` でアイコンの数字を選ぶ。既定は前と同じ（`TRACK_PROFILES["new"]`・`track_tunnel`・`100`）。`kind="expressway"` では `profile` を引かず、`road_profile`（`ROAD_PROFILES` の名前かその値の辞書）の `groups`・`skin`・`label`・`style` で路面を描き、`sheet` を渡したときは中央線を `center` に合わせる（無ければ blender-poc の `expressway_tunnel` と同じ白線）。`sheet` を渡すと道路の種類ごとの坑口のシートを作れる（AMI の `ami_road_*_tunnel`。#22）。`mat_skin` は `kind="track"` のときの材質の名前による差し替え（AMI の坑口は使わない。躯体は `dress` が差し替える。#1215）。道路の坑口は `road_profile` の `mat_skin` を使い、この引数は見ない
  - どれも既定の値で前と同じ形になる。blender-poc の `track_bridge`・`track_tunnel`・`expressway_tunnel` と、AMI の既存の対象の一部（`ami_rail_ballast_elev_center`・`ami_rail_ballast_base_single`・`ami_pier_rail`）を描き直し、`src/` のシートが変わらないことを確かめた（2026-11-18）
  - `tunnel_sheet` の `clearance`・`slope_cut`（#546）: `clearance` は車両の通る空間の `(半幅, 高さ)`（描く道具の単位。m は `sheet_dims.UNIT_M` で割る）。渡すと、奥の絵（`backimage`）に坑口の全体を描き、手前の絵（`frontimage`）からは、車両の空間より奥に見える躯体（穴の奥の壁・口の奥の側の柱）を抜く。車両が無いときの見た目は変わらない。AMI は車庫の入口の寸法（`DEPOT_SHAPES`。道路の半幅だけ 7.5 m）を渡す。`slope_cut=True` は躯体を坂の面で切る（AMI は使わない）。渡さなければ、手前の絵は躯体の全部。中の way の高さを描き分けの `anchor` に合わせる直し（跨座式モノレール・常電導リニア）は、引数に関係なく効く
  - `tunnel_sheet` の `dress`（#1215）: 坑口の躯体 `hood` に部品を足す関数 `dress(d, 口が手前を向くか, 雪か, 穴の半幅, 穴の高さ, 躯体の高さ, sides)`。隣の升の側に置いた物の一覧を返す。`sheetlib/concrete_parts.py` の `portal_dress(portal_look())` で笠石・上面の草・口の縁を足す。渡さなければ今までと同じ絵（AMI は全部の坑口で使う）
  - `tunnel_sheet` の `broad`（#1102）: 隣どうしに並べた坑口を 1 つの広い坑口につなげる絵（dat の `l`・`r`・`m` のキー）を足す辞書。渡すとシートは 16 行（無印・`l`・`r`・`m` の順に 4 行ずつ）で、最初の 4 行は渡さないときと同じ。渡さなければ今までどおり 4 行。`clearance` が要る。キーはどれも無くてよい（`{}` でも 16 行になる）。`dark_floor` は線路の口の中の床の暗さ（(床の RGB, 夏, 雪) の組で、夏と雪はそれぞれ (いちばん奥の明るさの倍率, そこまでの奥行き)）、`middle` は道路の `m` の口の中に物を足す関数（高い側の向きと、雪かどうかを受け取る。(物, 横の位置) を返すと、その物の、道に沿った線より奥の側の画素を手前の絵にも描き、奥の側の車線の車両を隠す）。道路の `l`・`r`・`m` の雪の絵は、隣のある側の路肩の雪を描かない。口が手前を向く向き（`n`・`w`）の奥の絵は、先に描かれる隣の列の地面の画素を透明にする（隣になりうる絵の全部が奥の絵だけで塗り、色がそのどれか 1 つに近い画素。描くと、隣の列の車両がマスの境で縦に切れる。[way 系アドオンのリファレンス](../docs/reference/way-addon.md)の「坑口の絵の重なり順」）。256 の絵では確かめていない
- アドオンのディレクトリは、道具が `os.getcwd()` で決める。アドオンの外では動かさない
- 入口が `tools/blender` を探す相対パスは、`addons/<アドオン>/blender/` から見た `../../../tools/blender`

## 寸法の設定

道路・線路・壁・高架・トンネルなどの寸法を、コードを直さずに替える口（#496。`tools/blender/sheet_dims.py`）。環境変数 `SHEET_DIMS` に JSON のファイル（絶対パス）を渡す。

```json
{"rail.in": 0.70, "rail.out": 0.80, "road.edge_line": 6.75}
```

- 値は m（1 タイル = 26.4m、描く道具の 1 単位 = 2.64m）。横の位置は、断りが無ければ経路の中心からの距離。高さは地面から。
- 無いキーは今の値のまま。環境変数が無ければ、絵は今までと同じ。
- どの定数も読まないキー（綴りの違い）と、数でない値は止める。
- 負の値と 0 は、読み込みで止める。負にできるのは `canal.water_z`・`canal.wall_bottom` だけで、0 にできるのは `tools/blender/sheet_dims.py` の `ZERO_OK_KEYS` にあるキー（「無し」「ぴったり」になる物）と、負にできるキーだけ。値どうしの大小（護岸の下端が水面より下か、など）は見ない。
- 定数は `sheetlib` の import で決まるので、環境変数は import より前に入れる（`render.py` を Python から読み込む道具は `os.environ["SHEET_DIMS"]` を先に書く）。効くのは Blender のプロセス全体で、対象ごとには替えられない。踏切のようにほかのシートの画素を読む絵は、同じ設定で描く。
- `render_parallel.py` で描くときも環境変数はそのまま渡る。出力先は設定の有無で変わらないので、設定を入れて描くと同じ `src/`・`src256/` を上書きする。
- 値を替えるだけで、形（車線の数、舗装の端など）は変わらない。互いに合わせる必要のある値は自動で比例しないので、一緒に指定する（例: 軌間を替えたら、まくらぎ・道床・踏切の柱も）。持ち分の行数が広がるのは架線柱の高さ（`catenary.pole_top`）・壁の高さ（`wall.h`・`expressway.wall_h`）・坑口の躯体の高さ（`tunnel.hood_h`）だけで、ほかは今より高くすると上が切れることがある。リニア専用の寸法のキーは車庫の入口（`depot.maglev.*`）のほかに無い（ただし `wall.*`・`tunnel.*` は、線路の壁や坑口を使うリニア・モノレールの絵も一部動かし、`monorail.post`・`post_u`・`arm_d` は常電導リニアの高架の柱も動かす）。運河・モノレール・車庫の注意は表の下。路面表示・転車台・水路の踏切・歩道の柵などは、これらのキーに一部だけ追従する（例: 転車台と水路の踏切はレールが動き、まくらぎは固定。歩道の柵は高さだけ）ので、キーを替えたら一緒に描き直す。

| キー | 意味（括弧は今の値を m にしたもの。AMI が上書きする値は後ろ） |
|---|---|
| `rail.in`・`rail.out` | レールの内側・外側（1.10・1.36。AMI 1.08・1.45） |
| `rail.foot`・`rail.top` | レールの下面・上面の高さ（0.50・0.79）。スラブ軌道の締結装置の上面は `rail.foot` に追従する（レールの下面の 0.03 上。`foot` を 0.37 より下げると締結装置は厚み 0.003 の板のままになる） |
| `rail.sleeper_len`・`sleeper_w`・`sleeper_h`・`sleeper_z` | まくらぎの長さ（5.28）・幅（0.63）・厚み（0.21）・中心の高さ（0.40）。`sleeper_len` 以外も頭に `rail.` を付ける |
| `rail.sleeper_pitch`・`rail.sleeper_first` | まくらぎの間隔（1.64。AMI 1.65）・最初の位置（0.82。AMI は間隔から計算し、`first` は効かない） |
| `rail.ballast_h` | 道床の上面の高さ（0.32。AMI は指定が無ければまくらぎの上面の少し下 = 0.47）。AMI はまくらぎの間の砕石・汚れもこの高さに合わせる。まくらぎ（`sleeper_z`）とレールは動かないので、まくらぎの上面より高くすると埋まる（ラダー軌道の継材は、約 0.49 以上で描かない） |
| `rail.ballast_top_half`・`rail.ballast_bottom_half` | 道床の上面・底の半幅（4.09・5.02。AMI の上面 3.83） |
| `rail.ladder_beam_in`・`rail.ladder_beam_out` | ラダーまくらぎの縦梁の内側・外側（AMI だけ） |
| `rail.stop_post_u`・`rail.buffer_beam_w`・`buffer_leg_u0`・`buffer_leg_u1`・`buffer_head_w`・`buffer_plate_w` | 車止めの部品の横の位置・幅（軌間を替えるときに合わせる。`buffer_*` は頭に `rail.`） |
| `slab.bed_half`・`slab.bed_top_half`・`slab.half` | スラブ軌道のコンクリート道床の半幅（下・上）とスラブの半幅 |
| `road.half`・`road.curb_w`・`road.sidewalk_h` | 車道の半幅（9.50）・縁石の幅・歩道の高さ |
| `road.edge_line`・`road.line_w` | 路側の白線の位置（8.90）・白線の幅 |
| `road.center_gap`・`road.lane_line` | 中央の実線 2 本（`center` が `double`）の中心からの距離（0.15）・車線の境の破線（`lane_line`）の位置（3.25） |
| `road.paved_half` | 舗装の端（`paved_edge`）の、中心からの距離（8.8）。縁石（`road_curb`）があれば縁石の外の端まで |
| `road.edge_curb_w`・`road.edge_curb_h` | 舗装の端の縁石（`road_curb`）の幅（0.2）・高さ（0.15）。歩道の縁石（`road.curb_w`・`road.sidewalk_h`）とは別 |
| `road.edge_curb_corner_r` | 舗装の端の縁石（`road_curb`）の、T 字・十字の角の丸みの半径（縁石の外の面。0 = 直角） |
| `road.wear_in`・`road.wear_out`・`road.oil` | 走行跡の帯の中心（内の車輪 2.57・外の車輪 5.87）・油の帯の中心（4.22）。`road.edge_line` を替えるときに合わせる |
| `road.stop_line_w`・`road.stop_line_d`・`road.corner_r` | 停止線の幅・中心からの距離、分岐の角の丸みの半径 |
| `tram.bed_half`・`tram.edge_in` | 路面軌道の床の半幅（2.77）・縁の帯の内側（2.30） |
| `tram.rail_in`・`tram.rail_out`・`tram.groove_w` | 路面軌道のレールの内側・外側（1.06・1.43）、溝の幅 |
| `catenary.pole_u`・`pole_top`・`pole_w` | 架線柱の位置（線路）・上端の高さ・太さ（`pole_u` 以外も頭に `catenary.`。高さと太さは路面軌道の架線にも効く）。梁は壁の位置で切るので、柱だけ内へ寄せると梁が柱の先へ出る |
| `catenary.wire_z`・`catenary.messenger_z` | トロリ線・ちょう架線の高さ（路面軌道の架線も同じ）。`messenger_z` が無ければ `wire_z` の上へ今の間隔 |
| `catenary.beam_h`・`catenary.beam_t` | 梁の高さ・厚み（路面軌道の架線にも効く） |
| `catenary.pole_base`・`catenary.arm_over` | 片側の柱（描き分けのキー `cat_mast` のときだけ効く。下の「壁の無い線路の架線の片側の柱」）の下端の高さ・腕の張り出し |
| `tram_catenary.pole_u`・`arm_over`・`block` | 路面軌道の架線柱の位置・腕の張り出し・柱の側に枝があるとみなす横の距離（`block`。基礎の大きさではない）（頭に `tram_catenary.`） |
| `crossing.post_side`・`crossing.post_track` | 踏切の柱の、道路の中心から・線路の中心からの距離（11.09・6.34） |
| `crossing.post_h`・`gate_in`・`arm_len` | 柱の高さ・遮断桿の付け根の位置・長さ（`arm_len` が無ければ `post_side` と `gate_in` から計算。頭に `crossing.`） |
| `crossing.panel_half`・`crossing.flange_w` | 踏切の敷板の半幅・レールの内側の溝の幅 |
| `crossing.stop_d`・`crossing.stop_w` | 踏切の停止線の距離・幅 |
| `crossing.sign_z`・`crossing.lamp_z` | X 字の標識（7.26）・赤い灯（5.68）の中心の高さ。無ければ `post_h` の増減に追従する。`post_h` を大きく下げると灯・標識が遮断機の箱や地面に重なるので、この 2 つも指定する |
| `crossing.center_erase_half` | 停止線のあいだの中央線を消す帯の半幅（0.79）。無ければ `road.line_w` の半分の増減に追従する。白線のしきい値を取る帯も同じだけ外へ動く。線の半幅より小さくすると消せない。二重の中央線の `road.center_gap` には追従しない |
| `wall.u`・`wall.w`・`wall.h` | 線路の側壁の内側の位置（5.68）・厚み（0.58）・高さ（3.17）。基盤・高架・橋の床・架線の柱（`catenary.pole_u` の指定が無いとき）も一緒に動く。`wall.w` は、行き止まりのモノレールと常電導の桁の端・柱・車止めの位置も動かす。分岐と行き止まりで壁を削る型の高さは固定なので、`wall.h`・`expressway.wall_h` は 5m までにする |
| `expressway.wall_u`・`wall_w`・`wall_h` | 高速道路の側壁の内側の位置（12.01）・厚み（1.06）・高さ（2.90）。中央分離帯・橋脚の長さも一緒に動く（頭に `expressway.`） |
| `ledge.u`・`ledge.w`・`ledge.h` | 地下の道路の点検用の縁石の位置（11.48）・幅（1.58）・高さ（0.58） |
| `elevated.base_h`・`elevated.body_d` | 床（基盤）の厚み（0.92）・その下の躯体の深さ（0.66）。持ち分の下の行数は自動で合う。橋脚の上端も合う。AMI の橋の鋼の桁の下端も、この 2 つの和に合う（和が 2.62 を超えると、2 段の橋の下を通る架線のトロリ線に当たる） |
| `elevated.body_inset`・`elevated.body_diag_inset` | 躯体を壁の外の面から内へ下げる幅（1.19）・斜めの壁の無い側の下げる幅（0.79）。AMI の橋の鋼の桁には効かない（床の縁とそろえる）。AMI の高架の版の way は、`elevated.body_inset` を書かなければ 0（床の縁とそろえる。#1328） |
| `pier.along`・`pier.across` | 高架の単柱の橋脚の、線に沿う向き（4.22）・横切る向き（10.14。無ければ `along` の 2.4 倍）の長さ。AMI の橋の柱は、下の `bridge.box_across` の行のとおり、橋の寸法のキーを書いたときだけこれに従う |
| `pier.cap_across`・`cap_d`・`cap_end_d`・`end_inset` | 高架の単柱の橋脚の頭の梁と両端への寄せ（無ければ梁も寄せも無し。下の「高架の単柱の橋脚の頭の梁と両端への寄せ」） |
| `pier_gate.post`・`beam_embed`・`beam_show` | 門型の橋脚の柱の太さ（2.64）・梁が躯体へ食い込む高さ（0.53）・下に見える厚み（0.40）（頭に `pier_gate.`） |
| `bridge.pier_along`・`bridge.pier_across` | 描き分けに `pier_box` が無い橋の柱の、沿う向き（4.22。線路と道路）・横切る向き（8.45。線路だけ。道路は高速道路の側壁の位置の 2 倍）。AMI の橋は `pier_box` を持つので効かず、作りも切り替わらない |
| `bridge.box_across`・`box_along`・`road_box_along` | AMI の橋の箱の柱の、線路の橋の横切る向き（10.14）・沿う向き（4.22）、道路の橋の沿う向き（4.22）（AMI だけ）。この行の 3 つ・`bridge.road_girder_d`・`pier.road_across` の 5 つが、橋の作りの切り替えを兼ねる（#1220。`render.py` の `BRIDGE_DRESS`）。5 つのどれも無ければ、`bridge_dress`（鋼の桁と台）で描き、柱は `bridge_parts` の `RAIL_PIER`（横切る 10.14 × 沿う 3.17）・`ROAD_PIER`（24.02 × 4.22）に固定で、`pier.along`・`pier.across`・`expressway.wall_u` を変えても動かない。どれか 1 つでも書くと、線路・道路の橋とも前の箱の柱と躯体で描き、書いていない柱の長さは `pier.along`・`pier.across`（道路の橋の横切る向きは `pier.road_across`）に従う |
| `bridge.road_girder_d` | 道路の橋の、一色の桁の深さ（0.40。AMI だけ。書くと鋼の桁を使わない。上の行）。深くしても持ち分の下の行数は広がらないので、下が切れることがある |
| `pier.road_across` | 道路の橋の柱と道路用の橋脚の way の、道を横切る向きの長さ（24.02。無ければ高速道路の側壁の位置の 2 倍。AMI だけ。書くと橋は鋼の桁を使わない。上の `bridge.box_across` の行） |
| `tunnel.bore_half`・`bore_h` | 坑口の穴の半幅（8.98。線路）と高さ（9.19。高速道路も同じ。`hood_h` を替えても追従しない）（頭に `tunnel.`） |
| `tunnel.expressway_bore_half` | 高速道路の坑口の穴の半幅（無ければ側壁の位置から計算） |
| `tunnel.hood_half`・`hood_h` | 坑口の躯体の半幅（13.2 = タイルの半分）と高さ（10.78）。屋根は丘の上面（2 段）に合わせてあるので、`hood_h` を替えると合わなくなる（頭に `tunnel.`） |
| `canal.water_half` | 水面の半幅（無ければタイルの辺の 1.32 内 = 11.88）。水路の踏切の桁の軸も一緒に動く |
| `canal.coping_w`・`coping_t` | 笠石の幅（0.92）・地面より上に出す厚み（0.08）（頭に `canal.`） |
| `canal.water_z`・`wall_bottom` | 水面の高さ（−1.19）・護岸の下端（−1.85。水面より下にする）（頭に `canal.`） |
| `monorail.beam_w`・`beam_top` | 跨座式の桁の幅（2.24）・上面の高さ（1.85）。懸垂式の桁の幅は I 形の断面の固定値（`monorail_parts.py` の `SUSP_FLANGE_*`・`SUSP_WEB_W`。#568）で、このキーに従わない |
| `monorail.elev_beam_d` | 跨座式の高架の桁の深さ（4.22） |
| `monorail.post`・`post_u`・`arm_d` | 高架と懸垂式の柱の太さ（1.85。腕の沿う向きの幅も同じ）・柱の中心の横位置（無ければ柱の面をタイルの辺に合わせる = 12.28）・跨座式と常電導リニアの腕の深さ（1.58。懸垂式の梁は固定）（頭に `monorail.`） |
| `monorail.gate_inner`・`gate_inner_diag`・`gate_post`・`gate_beam_bottom` | 門型の柱（描き分けのキー `mono_gate` のときだけ効く）の、脚の内の面の経路の中心からの距離（12.0。斜めの門は `gate_inner_diag`、8.0）・脚の太さ（0.9）・梁の下面の高さ（地面から 7.6）（頭に `monorail.`） |
| `monorail.susp_beam_bottom`・`susp_beam_top` | 懸垂式の桁の下面（7.39）・上面（10.82）の高さ |
| `depot.<種類>.door_w` | 車庫の入口の幅（半幅でなく全幅）。種類は `rail` 8.98・`tram` 8.45・`road` 12.14・`monorail` 8.98・`maglev` 8.98・`canal` 18.48・`narrow` 7.92 |
| `depot.<種類>.door_h` | 車庫の入口の高さ（8.76。種類ごとに指定する） |

運河・モノレール・車庫のキーの注意:

- 車庫の形は `sheetlib/depot_model.py`・`depot_kinds.py`（#1231）で、壁の厚みと外の面の位置は固定。`depot.<種類>.door_w`・`door_h` は車庫の形にも効く。

- 運河のキーは実用の運河（`road` の見せ方）の寸法。景観の運河は `canal.coping_t` だけが一緒に動く。
- 水路の踏切の桁の深さと道路の床の幅は固定なので、`canal.water_z` を上げると桁が水面に入る。床の幅は笠石に追従しない。
- 笠石の厚み、跨座式・懸垂式の桁の高さを上げても持ち分の行数は広がらないので、大きく上げると上が切れる。電化の給電レールの高さ（跨座式の桁の側面）も追従しない。
- `canal.water_half` + `coping_w` と `monorail.post_u` + `post` の半分は、13.2（タイルの辺）以下にする。
- 車庫の床の抜き形と運河の車庫（`ami_canal_depot`）の水の色は、AMI では 256 でも pak128 の `src/` の下の way の絵から取る（跨座式の車庫の床の抜き形だけは、描く大きさで桁だけの行き止まりを作業用に描いて取る。AMI の `render.py` の `_monorail_depot_sheet`、#1356）。運河やモノレールの寸法を替えて 256 の車庫を描くときは、先に下の way を pak128 でも同じ設定で描く。
- `depot_model_sheet` に渡す下の way の絵は `(シートのパス, 行, 列, offset の x, y)` で、pak128 のシートとして読む。描く大きさの way のシートを持つアドオンは、6 つ目にセルの画素数を足すと（256px の pak なら 512。offset はそのシートの dat の値）、縮めた写しを作らずに渡せる。この場合は拡大した形を 1px 縮める処理（AMI #535）をしない。
- 常電導リニアの高架の桁の深さは `monorail.elev_beam_d` に追従しない。
- 岸の道のような今の道具に無い形は、キーでは作れない。跨座式の高架の門型の柱は、描き分けのキー `mono_gate`（下の「跨座式の高架の門型の柱」）で選ぶ。

キーにしていない直書きの寸法と、その理由:

- 踏切の装置そのものの大きさ（柱の太さと縞、X 字の板、灯と背板、遮断機の箱、遮断かんの太さと縞）: 装置の形で、道路や線路の寸法に合わせる値ではない。
- スラブ軌道の各層の厚み・突起・欠き込み・締結装置の大きさと間隔: スラブの形の中で決まる値。外から合わせるのは横幅（`slab.*`）とレール（`rail.*`）。
- 車止めの高さ（受けの箱・標識灯・柱・脚の上端）: 車止めの装置の高さ。台座と下端はレール（`rail.top`・`rail.foot`）に追従する。
- 車止めの横木・白い印の幅: 同じく車止めの装置の寸法で、軌間のキーには追従しない。
- 路面表示・転車台・水路の踏切・歩道の柵・常電導リニアの高架の桁・給電レールの直書き: 上の注意のとおり一部だけ追従する。要る物ができたら、その物のキーを足す。

寸法の定数を足すときは、定義の所で `dim("分類.名前", 今の式)` にして、この表に足す。

### 片側 2 車線の道路の形（描き分けのキー。#525）

形は値でなく、道路の描き分け（`ROAD_PROFILES`）のキーで選ぶ。どれも書かなければ今の絵のまま。値は上の表の寸法で替える（路側の白線は `road.edge_line`、走行跡は `road.wear_in`・`wear_out`・`oil`。2 車線の外の車線に合わせて指定する）。

- `center: "double"`: 中央線を実線 2 本にする。2 本の中心の距離の既定は ±0.15m（線の幅は `road.line_w`。pak256 の規格は 0.15m で、既定の幅はそれより太い）。規格の値（±0.15m・幅 0.15m）では間が 1 画素に満たず、256 でも 1 本の太い線に見える（2026-12-04 に描いて確かめた）。
- `lane_line: true`: 中央線の両側に、車線の境の破線を引く（周期は中央線の破線と同じ、1 タイルに 4 本）。
- `paved_edge: true`: `road.paved_half` より外を描かない（透明。地面や歩道の地面が見える）。分岐と分岐の絵の路面は、枝の経路まで作る。
- `road_curb: true`: 舗装の端に縁石を立てる（`paved_edge` が要る）。雪の絵の材質は、`skin`・`snow_skin` の `curb` と同じ。
  - T 字・十字・単独のタイルと分岐の絵の角は、寸法 `road.edge_curb_corner_r`（縁石の外の面の半径、m）で丸める。無ければ直角。上限はタイルの半幅 13.2 − `road.paved_half`（超えると止まる。上限のとき、扇形の中心はタイルの角）（#552）。
- `edge_line: false`: 路側線を引かない。直線・曲がり・斜め・坂、分岐の口の点線と角の円弧、坑口、アイコン・カーソルの全部が対象で、中央線・車線の境の破線・停止線は残る（#552）。この 1 つは、下の段落の制限が掛からず、歩道・壁のある道路と坑口でも効く。
  - 角を丸めても路側線は直角のまま追従しない。丸める道路で路側線を縁石の下に隠す指定（`road.edge_line`）にしていると、丸めた角の内側に線が出るので、`edge_line: false` を一緒に指定する。

壁の無い地上の道路（`expressway: true` の描き分け）で使う。`paved_edge`・`road_curb` は壁のある版と `expressway` でない描き分けでは止まる。`paved_edge` を使うときは、路側の白線（`road.edge_line`）と走行跡を舗装の内側に指定する（既定の値のままだと白線が舗装の端で削れる）。トンネルの坑口（`tunnel_sheet`）は `center: "double"`・`lane_line`・`paved_edge`・`road_curb` の形を描かない（中央線は実線 1 本）。曲がり・分かれ道の形は pak256 の規格で未定で、次の組み合わせは止まる: `double`・`lane_line`・`paved_edge` と `switch_diag`・`ex_switches`、`lane_line` と `curve`（手本は `curve` の無い `ami_road_trunk` で、`switch_diag`・`ex_switches` は `false` にする）。残りの形は [#525](https://github.com/128na/simutrans-addon-dev/issues/525)。

### 跨座式の高架の門型の柱（描き分けのキー。#525）

跨座式の高架の版の描き分け（`TRACK_PROFILES`。AMI の `ami_monorail_straddle_elev_<版>` の写し）に `mono_gate: true` を足すと、柱の側の版（front・center・back）の脚と腕の代わりに、桁の両側の脚と梁の門型を描く。どの版を写しても way の絵は同じになる（アイコンの印は版ごと）。書かなければ今の絵のまま。値は上の表の `monorail.gate_*`（既定は pak256 の規格の値）で替える。梁の上面は桁の下面に少し食い込むので、`monorail.elev_beam_d` を替えると脚と梁の上端も追従する。雪の絵は、桁の上面に加えて門の梁の上面（上を向いた面）を雪にする（#560。門の部品の名前は `mono_gate_pier` で、`snow_skin` の `MONO_SNOW_SKIN` が差し替える）。

- 直線・坂・行き止まり・単独のタイルは、中央に 1 つ。
- `mono_gate_ends: true` を足すと、直線と坂の門を中央でなく、桁の向きの両端（タイルの境から脚の太さの半分だけ内）に 1 つずつ置く（#550）。隣も直線か坂なら、境で隣のタイルの門と背中合わせになり、太い 1 つの門に見える（行き止まりや斜めの隣では細い門が 1 つ）。行き止まり・単独のタイル・曲がり・斜め・T字・十字は変わらない。`mono_gate` の無い描き分けでは止まる。
- 曲がり（斜めの絵）は、毎タイル、2 つの辺の中点を結ぶ線の中央（斜めの桁の真下）に、桁に直交する向きで置く。斜めに続く線路では毎タイルで、向きがそろう。脚が縦につながって柵のように見える。脚の内は `gate_inner_diag`（8.0。規格の 12.0 は 1 タイルのセルに収まらず、片脚が切れる。タイルの中央から角まで約 9.3m なので、`gate_inner_diag` + `gate_post` は 9.3 以下にする）。単独の 90 度の曲がりの角にも短い門が立つ。
- T字・十字は 1 タイルに 1 つで、出る辺の 1 つ（北・西・東・南の順に選ぶ）に置く。T字が東西に隣り合う並びでは、同じ継ぎ目に門が 2 つ並ぶことがある。pak256 の規格は直線しか決めていない。
- 跨座式の高架でない描き分け（高架でない物、懸垂式・リニア・線路の高架）では止まる。
- `gate_beam_bottom` は門の梁の上面（桁の下面への食い込みを含む高さ。既定の寸法で地面から約 8.7m。桁の上面ではない）より下に、`gate_inner` + `gate_post` は 13.2（タイルの辺）以下にする（道具は確かめない）。

### 高架の単柱の橋脚の頭の梁と両端への寄せ（寸法のキー。#525）

橋脚の way（`pier_sheet`）は、次の寸法のキーを書くと形が変わる。書かなければ中央の箱 1 本のまま。値は m。

| キー | 意味 |
|---|---|
| `pier.cap_across` | 頭の梁の、線を横切る向きの全長。これを書くと梁を描く（柱より長くする） |
| `pier.cap_d` | 梁の、高架の躯体の下面から下の厚み（既定 1.2） |
| `pier.cap_end_d` | 梁の端の厚み。`cap_d` より小さくすると、下面を端へ向けて斜めに絞る。書かなければ角い梁 |
| `pier.end_inset` | 直線と坂の柱を、線の向きの両端の 2 本にする。値はタイルの境から柱の面までの距離（0 で境に合わせる）。斜め・分岐・行き止まり・単独のタイルは今の位置のまま |

- 次は止まらずに効かないか崩れる（道具は確かめない）: `cap_across` が無いと `cap_d`・`cap_end_d` は効かない。`cap_across` は柱の横切る向きの長さより長く、`cap_end_d` は `cap_d` より小さくする。`end_inset` は 13.2 − 柱の沿う向きの長さの半分（m）より小さくする（超えると 2 本が入れ替わる）。
- AMI は線路と道路の橋脚が同じキーを読むので、片方に合わせた `cap_across` はもう片方に合わないことがある。
- 梁の沿う向きの長さは柱と同じ。道路の橋脚の斜めは、梁も柱と同じ倍率で縮む。
- 梁は高架の床より内側だと、床の下にほぼ隠れて見えない（床の無い所と、区間の手前の端で見える）。
- pak256 の今の値は、pak256 のリポジトリ（`128-bit-net/pak256`）の設定のファイルを読む。線路は `infra/rail/dims.json`、道路は `infra/road/dims.json`（ここには写さない。道路は `infra/road/<版>/way.json` にも同じキーがある）。
- アイコンは中央の 1 本に梁が付く。橋の柱と門型の橋脚には効かない。

### 壁の無い線路の架線の片側の柱（描き分けのキー。#525）

線路の描き分け（`TRACK_PROFILES`）に `cat_mast: true` を足すと、画面の奥の側（東西の直線は北、南北は西、画面で縦向きの斜めは左）に、地面に立つ柱 1 本と軌道の中心を少し越える腕を描く。線と吊り金具は線路の架線の部品。way-object にするので、手本の線路の描き分け（AMI の `ami_rail_ballast` など）を写して、次も指定する。持ち分の上の行数（`rise`）は自動で合う。

- `groups`: 手本の値に `catenary` を足す。`catenary_support`・`wall` が入っていると止まる。
- `wall_sheet`（way-object のシートの名前）、`wall_only: true`（way のシートを書かない）、`sheet`（作業ファイルの名前。way と別の名前）。`wall_sheet` が無いか、`walls` を指定した版は止まる。
- `snow: false`（架線は雪の絵を作らないとき）。手本の `snow`・`close` は写すと残るので、使わないなら切る。
- `end_from_edge` の無い手本を使うと、行き止まりの柱が手前の絵に入ることがある（座標の手計算で、描いて確かめていない）。AMI の線路の描き分けにはある。
- way が近い斜めの絵（`close`）を持つと、分け合うタイルは十字の絵になるので、柱が立たない。

置き方:

- 直線・坂・斜め・曲がり・行き止まりは毎タイル。
- T 字は通り抜ける直線に立てる。奥の側に枝がある T 字と十字には立てず、線だけ。

寸法（頭に `catenary.`）:

- `pole_u`: 経路の中心から柱まで。**指定が無いと壁の上の架線と同じ 5.97m**。斜めは 1/√2。
- `pole_base`: 柱の下端の高さ（0）。レールの頭を地面に描く版は、レールの上面の高さ（`rail.top`）を指定し、`pole_top`・`wire_z`・`messenger_z` にも同じ高さを足す。
- `arm_over`: 腕が軌道の中心を越える長さ（描く単位の 0.4 = 1.06m）。
- `pole_w`・`beam_t`: 柱の太さ・腕の厚み。`cat_mast` の既定は 0.4・0.3（壁の上の架線と路面軌道の架線は 0.92・0.66 のまま。指定するとどれにも効く）。
- `pole_top`・`beam_h`・`wire_z`・`messenger_z`: 上の「寸法の設定」の表と同じ。
- `tram_catenary.block`: 分岐で柱の側が塞がっているとみなす横の距離は、路面軌道の架線と同じこのキー。

## 描画が遅いとき

時間のほとんどは Boolean（Exact ソルバー）とタイルの切り抜き（`clip_to_tile`）の演算。測った値と内訳は記録（[2026-11-17](../docs/records/2026-11-17_sheet-render-speed.md)・[2026-11-27](../docs/records/2026-11-27_sheet-render-long-targets.md)）。

- Boolean は `sheetlib/core.py` の `boolean()`・`clip_to_tile()`（中で `_apply_modifier`）を通す。`bpy.ops.object.modifier_apply` を直接呼ぶと、呼ぶたびにシーン全体の更新が走って 2 倍近く遅くなる
- `boolean()` の `use_self`（既定 True）は、削る形が自分自身と重なるときに要る。外すだけだと、分岐・十字で重なり合う帯が正しく抜けず絵が壊れる（2026-11-17 に確認）。重ならない形（帯 1 本）を 1 つずつ削るなら `use_self=False` でよく、同じ絵で速い（`assemble._place` の通り道の切り抜き）。道路の車道の型（`assemble._carve`）と壁の外側の切り抜き（`sheetlib.road_sheet` の `roadcut`）も 1 つずつ削る（絵は路面のざらつきが最大 5 ほど変わるだけ）。基盤の切り抜き（`build_base`）は `use_self` が要る（外すと絵が変わる）。新しく Boolean を足すときは、削る形が自己交差しないよう 1 つずつに分けられないかを先に考える
- 形の切り抜き・削り（Boolean）は、同じプロセスの中で入力（削られる形・削る形・位置・設定）が前と同じなら、前の結果のメッシュを使い回す（`sheetlib/core.py` の `_apply_modifier`。#557）。親・拘束・見慣れない属性（坂の高さ `SLOPE_DZ` など）・ほかのモディファイアのある形は使い回さない。環境変数 `SHEET_BOOL_CACHE=0` で切れる（前後の比べで「前」を描くときなど）。確認（リポジトリの直下から）: `& $env:SHEET_BLENDER -b --factory-startup --python-exit-code 1 --python tools/blender/test_bool_cache.py`。使い回しの有無で結果（頂点・面ごとの材質の番号・材質名・辺の鋭さ・頂点グループの重み・シェイプキー・show_viewport（モディファイアと物））が同じこと（#594。使い回しが指紋や使わない条件でこれらを取りこぼすと失敗する。指紋や条件から 1 つずつ外して失敗することを確かめた）、入力を変えると外れること、`SLOPE_DZ` の形を使わないこと、`setup_scene` の呼び直しで壊れないことを確かめる。
- 時間は、削る側の形の面数で決まる。新しい分岐の形（通り道）を足して遅くなったら、`profile_sheet.py` で測る（アドオンのディレクトリで `SHEET_ONLY=ns,diag_nw,up12 blender -b --factory-startup --python ../../tools/blender/profile_sheet.py -- 対象名`。内訳は `work/profile_<対象>.txt`）
- 並列数は 16 が最速だった（12・24・28 は遅い。2026-11-27 の 32 対象では 20 が約 6% 速かったが、1 回の測りなので既定は 16 のまま）。PC を替えたときだけ `SHEET_JOBS` を測り直す
- 複数の作業者（別の worktree・セッション）が同時に描いても、マシン全体で動く Blender の数は描画の枠の合計（`SHEET_SLOTS`。既定は論理コア数 − 4、このマシンで 20）を超えない（#74）。`render_parallel.py` は Blender を 1 本起こす前に共有の場所（既定は `%LOCALAPPDATA%\simutrans-addon-dev\render-slots`、`SHEET_SLOT_DIR`）の枠を 1 つ取り、終わったら返す。空きが無ければ待ち、待っている本数を `[render] 枠待ち` で出す。`--jobs` はその回だけの上限として今までどおり効く
- 同じ対象は、2 つの回が同時に描けない（`tools/blender/render_busy.py`。#949）。渡した対象のどれかをほかの回が描画中なら、何も描かずに対象の名前と相手の PID を出して 1 で終わる。印は `work/render_busy/` のロックで、止めるのは同じ作業ツリー・pak の大きさ・出力先（入口、`round.py` の系統と鍵、`surface_calib.py` の段）の回だけ。試し描き（`SHEET_LAYOUT`・`SHEET_ONLY`）と通常の回は、セルごとの途中の絵が同じ名前なので、同じ出力先として止める。回が終わるまで持ち（描き終えた対象も）、回が落ちても OS が外すので、手で消す物は無い
  - 止めたり落ちたりした回の枠は OS が返す（ロックファイルのロックで数えるので、プロセスが消えれば外れる）。Windows では、強制終了した回の Blender も道連れに止まる（Job Object）
  - `SHEET_SLOTS` を変えるときは、同時に描く全員で同じ値にする（値が違うと、大きいほうが実効の上限になる）。今どれだけ使われているかは `python -X utf8 tools/blender/render_slots.py`
  - 論理コアが 20 より少ない PC では、既定の枠が `SHEET_JOBS` の 16 を下回り、1 本だけでも枠で抑えられる。PC を替えたら `SHEET_JOBS` と合わせて決め直す
  - 枠を取るのはこの仕組みが入った後の `render_parallel.py` と、単独で流す AMI の `icons.py`（下の #604 の項）だけ。古いブランチの worktree で描くと枠を数えない
- いつもより遅いときは、`render_parallel.py` の出力で分ける。対象ごとの行の `待ち` は、`--jobs` の上限では動かせたのに枠が無くて始められなかった秒、`描画` は Blender を起こしてから終わるまでの秒、`CPU` はその Blender が使った CPU の秒（Windows だけ。アイコンを書く子の Blender は含まない）。`待ち` が長ければほかの `render_parallel.py` との順番待ち。`待ち` が 0 で `描画` が長ければ Blender が遅くなっている。そのうち `CPU` がふだんと同じで `描画` だけ長ければ、ほかのプロセスに CPU を取られている見込み、`CPU` も一緒に伸びていれば、同じ処理に時間がかかっている（遅いコアに回された・クロックが落ちたなど）見込み（どちらも実際の失速では未確認）。比べる目安は、128 の全対象で、357 対象が 22 分 53 秒（ほかの描画の有無は記録に無い。[2026-12-19 の記録](../docs/records/2026-12-19_ami-crossing-refine-round1.md)）、351 対象がほかの作業者の描画と枠を分けた回で 1888 秒＝約 31 分（[2026-12-19 の記録](../docs/records/2026-12-19_ami-sidewalk-round1-production.md)）。1 対象ごとの値は対象が 258 だった 2026-11-27 の測りで、中央値 75 秒・最大 141 秒、`CPU` ÷ `描画` の中央は、100 秒以上の対象で 1.11、30 秒未満の対象で 0.61（比べるときは同じ対象どうしで）。最後に、開始と終わりの時刻・待ちと描画の合計・描画の長い対象が出る。比べるために、出力はファイルに残す
- 止まった回の続きは、同じコマンドに `--skip-existing`（別名 `--resume`）を付けて流す（#571）。描き終えた対象を飛ばし、`[render] 描き終えているので飛ばす: N 対象` と出す。最後の `[render] done in …` の行の形は変わらない
  - 印の鍵に入れる `tools/blender/` のファイルは、`sheetlib/` と、描く処理（アドオンの `blender/`・直下の `.py`・入口のフォルダ）が import でたどり着く物だけ（`render_done.tool_files`。#603）。`render_snapshot.py`・`render_slots.py`・比べと検査の道具・`compare_flaky.txt` など、絵を描かない物を直しても全対象の「済み」は失効しない。描く処理が新しく別の道具を import すると、その道具は自動で鍵に入る（import 文と、文字列を直に渡した `import_module`・`__import__` を `ast` で読む。変数で渡す `import_module`・`exec` は読めないので、使うときはその行き先を鍵に入れる）。`render_parallel.py` が Blender に渡す引数や環境変数の渡し方を変えたときは、鍵に入らないので、`SHEET_` 系の環境変数を 1 つ変えて流し直す
  - 単独で流した AMI の `icons.py` は、描画の枠を 1 つ取ってから動く。空きが無ければ待ち（30 秒おきに表示。上限は環境変数 `ICONS_SLOT_WAIT` の秒数、既定 1800）、超えたら止まる（#604）。`render.py` の子（`--own`）・`SHEET_SLOT_HELD=1` を渡したとき・`ICONS_CONFIG` を渡したとき（pak256 の `ami_way.py` は自分で枠を取って起動する）は取らない
  - 引数なし（全部）の `icons.py` は、子の Blender を並べる（#960。分け方は [AMI の「アイコン・カーソル」](../addons/ami/docs/objects/icons.md#アイコンカーソル25)）。上の枠に加えて、空いている枠を取って増やす（合わせて `SHEET_JOBS`・`SHEET_SLOTS` まで）
  - 環境変数で出力先が変わる入口（AMI の `round.py`・`surface_calib.py`）は、別の鍵の回が同じ対象を同時に描けるので、印は `work/render_done/<大きさ>/<出力先>/`、ログは `work/render_logs/<出力先>/` に分ける（`render_busy.output_folder`。`render.py` の回は変わらない。#886）
  - 「描き終えた」の印は `work/render_done/<pak の大きさ>/<対象>.json`（`render_done.py`）。付けない回でも書き、描き始める前にその対象の印を消す
  - 飛ばすのは、描くコードと設定（`tools/blender/`、アドオンの `blender/`・直下の `.py`、`src/`・`src256/` の dat、`SHEET_`・`AMI_` で始まる環境変数（並べ方の指定は除く）、Blender の実行ファイル）が同じで、その対象が書いた PNG が描き終えたときのままで、読んだ PNG が読んだときのまま（無くて飛ばした物は、無いまま）のときだけ。先に描く対象（`render_after.py`）を描き直すときも描き直す。時刻は見ない
  - 描き終えた後に `icons.py`（全部）を流すと、そこで初めてアイコン・カーソルを書き換えられたシート（基盤の対象が一緒に書く壁など）の対象は、次の `--skip-existing` で描き直す（描き直したら `icons.py` をもう一度流す）
  - ほかのリポジトリの道具から分けて流すときは、対象を何個かずつに分けて `render_parallel.py --skip-existing <対象>...` を順に呼び、全部が済んでから `icons.py` を流す。作業ツリー（`work/`・`src256/`）は消さずに残す
- 分けて流すときは `--shard i/n`（#571）。渡した対象のうち、先に描く対象（`render_after.py`。踏切・車庫など）を持つ物を後ろに回し、連続で n 組に割った i 番目（i は 1 から n。`i/n` が範囲外なら 2 で止まる）だけを描く。同じ対象の並びなら同じ組になるので、組は 1 から順に流す（先に描く対象は同じ組か前の組。後の組にあると、古いシートを読むので失敗にする）。組が空（対象より n が大きい）でも、そう表示して 0 で終わる。256 の全部の後は `icons.py`（全部）を流す
  - `--list --shard i/n` の組の名前を渡して、同じ `--shard i/n` をもう一度付けると、描く前に終了コード 2 で止まる（1/n² しか描かない。#953）。`--shard` と対象を渡したときは、確かめに全対象の名前を取る Blender を 1 回起こす（AMI の 357 対象で約 1 秒。2026-12-20）。違う `i/n` で分けた組の名前を渡したときは止めない
- 描き比べ（直す前と後で全対象の出力が同じか）の組ごとの控えと比べは `tools/blender/render_snapshot.py`（#571。Blender は使わない）。組を描き終えるたびに `render_snapshot.py snapshot before <対象>...`（直した後は `after`）で、その対象が書いた PNG の sha256 を `work/compare/<名前>/`（256 は `work256/compare/`）に控え、`render_snapshot.py compare before after [<対象>...]` で対象ごとに比べる。比べた結果は `work/compare/before_vs_after/` に残り、前後の控えが前の比べと同じ対象は比べ直さない（止まった回の続き）。違う対象・控えの無い対象（対象を省くと、前後どちらかにしか控えが無い対象。組の流し忘れ）があれば 1 で終わり、比べる対象が 0 でも 1 で終わる。控えるのは描き終えた印（`work/render_done/<大きさ>/<対象>.json`）がある対象だけ。控えの名前は実験ごとに変える。アイコン・カーソルは `render_parallel.py` が描く PNG に入らないので、前と後のどちらも全部を描いた後に `icons.py`（全部）を流してから `snapshot --icons` で控える（流さないと、アイコンの欄だけの偽の差が出る。`--icons` が無い控えを含む比べで違いが出ると、`compare` が「アイコン前の控えが混ざる」と印を付ける）。描くたびに絵が変わる既知の対象（`tools/blender/compare_flaky.txt`。#590）は、違っても失敗にせず「揺れ（既知）」と数える（直したら行を消す）。控えは PNG の写しでなく sha256 だけで、バイトが同じなら同じ絵。違った対象だけ、前後どちらかの絵を残して `sheet_diff.py` で画素を見る
  - AMI の全対象に入る運河の物は、下地の `ami_canal` と水路の踏切の 4 枚だけ（#1056）。景観の運河・船の車庫と pak256 の運河は見ないので、`sheetlib/` の共通の部分を直したら、[運河の絵の描き比べ](sheetlib-api.md#運河の絵の描き比べ)も流す
  - `snapshot --icons` は、対象が書いたシートが `icons.py` を流した後の物でなければ、控えを書かずに止め、対象の名前と流すコマンドを出す（#951。アドオンの `checks/check_icons.py --fresh` が、`icons.py` の控えと中身を比べる。無いアドオンは確かめない）
  - 前を描かずに済ませる（#558）。128 は `snapshot-git before <コミット> <対象>...`（直した後を描いた後に、コミット済みの同じ PNG を読んで前の控えにする。コミットに無い PNG は「後だけ」。直しで書かなくなった PNG は見えないので、書く物を変える直しは前を描く）。256 は、基点のコミットの版で前を描いた作業ツリーで `snapshot before <対象>... --icons --base <基点>` し（描くコード・設定が基点の版と違えば拒む）、`cache-save before --base <基点>` で共有の置き場（環境変数 `SHEET_COMPARE_CACHE`、既定は `~/.cache/simutrans-addon-dev-compare`）へ入れる。次の回は `cache-load before --base <基点>` で作業ツリーへ写す。鍵（基点の SHA・pak の大きさ・出力を変える環境変数・Blender の実行ファイル）が合わない物は使わず、最後の行「描き直す: …」に出す。鍵は既定の Blender（`sheet_settings.BLENDER`）と入口（`blender/render.py`）で作るので、`render_parallel.py` に `--blender`・`--entry` を渡して描いた控えには使わない。`cache-load` は、指定した対象（省くと置き場にある全部）の写しを先に消してから、使える物だけ写す（1 つでも使えれば 0 で終わるので、最後の行を読む）。
- シートの PNG は、隣の一時ファイル（`<名前>.png.<PID>.tmp`）に書いてから置き換えるので、途中で止めても書きかけの PNG は残らない。強制終了すると `.tmp` が残ることがある（組み立て・検査は読まない。消してよい）
- `render_parallel.py` は Blender を優先度「低」で起動する（`--priority`、環境変数 `SHEET_PRIORITY`。`low`・`below_normal`・`normal`）。描画が CPU を使い切っても、ほかの作業が重くならないようにするため（ほかの作業が CPU を使う間は、描画のほうが遅くなる）。Blender を直接 `blender -b` で動かすときは、優先度は下がらない（PowerShell なら `Start-Process -Priority` は無いので、起動後に `(Get-Process blender).PriorityClass = 'Idle'`）
- 絵を変えない改善は、描き直したシートが前と全画素同じ（`git status` の `src/` の差分なし）であることで確かめる。形（透明の範囲）が同じで色の差が数程度のノイズなら、差分図（`sheet_diff.py`）で見て許す

## レイアウト検証用モード

塗り（材質・汚れ・雪）を見る前に、部品の配置・組み合わせ・タイルどうしの接合を確かめるためのモード（[ADR 0005](../docs/adr/0005-ami-render-tool-conventions.md)）。

```powershell
cd addons\ami
$env:SHEET_LAYOUT = "1"; & $env:SHEET_BLENDER -b --factory-startup --python-exit-code 1 --python blender/render.py -- ami_rail_ballast_base_single
```

- 部品ごとに単色で、光の当たり方に関わらず一様に塗る。色の割り当ては `sheetlib/layout_colors.py`。部品を足したらそこにも足す（無いと `[layout] 色が未登録の部品` と出て、名前から決めた色で描く）
- シートと dat は `work/layout/` に書く。`src/` は変えない
- 通常の出力は変わらない（モードを付けたときだけ働く）

## CI の道具（`ci/`）

アドオンごとのワークフロー（`.github/workflows/addon-<アドオン>.yml`）は、アドオンの `check.sh` を呼ぶだけ。AMI の配る zip を組んで下書きの Release を作る `addon-ami-release.yml` は別（[AMI の README](../addons/ami/README.md#ビルド) の「版の配り方」）。同じ `check.sh` を手元（Windows は Git Bash）で回せば、CI と同じ検査になる（GitHub Actions を使えないときの代わり）。道具の版はアドオンの `ci.env` に書く（[#50](https://github.com/128na/simutrans-addon-dev/issues/50)）。

```bash
bash addons/ami/check.sh                 # ruff・dat の書き忘れ・dat_linter・pak のビルド・画面を出さない本体での pak の読み込み（Windows の手元は要 HEADLESS_SIM_BIN と HEADLESS_PAKSET）
SKIP_BUILD=1 bash addons/ami/check.sh    # pak のビルドを飛ばす
CHECK_PART=checks bash addons/ami/check.sh   # AMI の一部だけ（checks・tests・pak・lint。CI は 4 つのジョブで並べる。#1278・#1878）
bash addons/blender-poc/check.sh         # ruff だけ
```

- 手元で要るもの: Python、gh（サインイン済み。makeobj を取るとき）、curl（dat_linter を取るとき）、uvx か pipx（ruff）。makeobj と dat_linter は `~/.cache/simutrans-addon-dev/ci-tools` に取ってくる（`TOOLS_DIR` で変えられる）。`MAKEOBJ_FROM_PATH=1` で `PATH` の makeobj を使う
- クラウドの Claude Code（Claude Code on the web）では、`gh release download` が GraphQL の拒否で通らない。dat_linter はリリースの配布物の URL から curl で取り、makeobj は gh で取れないとき `ci.env` の `MAKEOBJ_FALLBACK_URL`（同じ版の Linux 版。SourceForge）から取る。道具を前もって入れるのは `addons/ami/setup-cloud.sh`（環境のセットアップスクリプトから呼ぶ。`addons/ami/README.md` の「クラウドの Claude Code での検査」）
- AMI の pak には本家の makeobj が要る（CI は本家 125.0 の配布物の 60.12。2026-12-20 の CI のログ。OTRP の fork の makeobj は近い斜めの画像のキー `diagonal[close1]`・`[close2]` を知らない。2026-11-20。標識の斜めの絵 `diagonal[n]` も知らず、`ignored (check spelling)` の警告だけで終了コード 0 のまま絵が pak に入らない。`pack/build.py` は警告で止まるが、makeobj を手で流すときは警告を読む。2026-12-26、fork の c0e87f6 の 60.5 で確かめた）
- `ci/check_md_links.py`: すべての md（`.claude/worktrees/` を除く）の相対リンクとアンカーを検査する（`.github/workflows/md-links.yml`。#315・#319）。docs-lint がリンクを見るのは直下と `docs/` の md だけで、アンカーは見ない（そこのリンク切れは両方が挙げる）。手元では `python -X utf8 tools/ci/check_md_links.py`、道具のテストは `python -X utf8 -m unittest discover -s tools/ci -p "test_*.py"`
- `ci/test_doc_lists.py`: 手で写した一覧 2 つ（`sheetlib/__init__.py` の先頭の説明のモジュール、AMI の `docs/objects/icons.md` の表の左上の字）が、元の物と同じかを見る。上の道具のテストと一緒に `md-links.yml` で走る（#1030）
- `ci/run_tests.py [--jobs N] <テストのフォルダ>`: フォルダ直下の `test_*.py` を 1 本ずつ別のプロセスの `unittest` で、並べて流す（`addons/ami/check.sh` が `addons/ami/tests` に使う。#1278）。ほかのテストの `sys.path` や読み込んだモジュールは残らないので、テストは 1 本だけで読み込めるように書く。起こす子の環境から `PYTHONDONTWRITEBYTECODE` を外し、翻訳の結果（`__pycache__/`。git の管理外）を残す。`ci/pick_tests.py` も同じ。Claude のデスクトップアプリがセッションにこの変数を付けるので、残すと Python を起こすたびに道具を翻訳し直す（[#2144](https://github.com/128na/simutrans-addon-dev/issues/2144)）
- `ci/setup-makeobj.sh <指定> <置き場所>`: makeobj を用意する。`upstream:<tag>` は本家のリリースの配布物（Linux 版か Windows 版。gh で取れないときは、Linux に限り環境変数 `MAKEOBJ_FALLBACK_URL` の zip を curl で取る）、`otrp:<ref>` は OTRP の fork を `<ref>` で取り出して makeobj だけをビルドする（Linux だけ）。キャッシュのキーに指定を使うので、`<ref>` はタグかコミットにする
- `ci/touch-skipped.sh`: sparse-checkout で取らなかった画像の場所に空のファイルを置く（`docs-lint.yml`・`md-links.yml` が、画像を取らずに、リンク先の有無や画像の有無を見るため。#1278）。`check_md_links.py` は、取っていないファイルも git の一覧にあれば在ると数える
- CI（`.github/workflows/addon-ami.yml`）は、pak の側のジョブで、makeobj と画面を出さない本体を `actions/cache` に載せる。キーは版の指定・runner のイメージ・`ci/setup-*.sh` の中身のハッシュで、どれかが変わると作り直す（#743）。`dat_linter` は lint の側のジョブが毎回取る（数秒。#1878）
- `ci/setup-headless-sim.sh otrp:<ref> <置き場所>`: 画面を出さない OTRP 本体（Makefile の `BACKEND=posix`）を Linux でビルドして `sim` と pakset（本体の `tests/simutrans-test-base.zip`）を置く（CI 用。#236）。Windows の手元は MinGW で作った本体を `HEADLESS_SIM_BIN` に、本体の `tests/simutrans-test-base.zip` を `HEADLESS_PAKSET` に渡す（`addons/ami/README.md`）
- `ci/check_pak_load.py --sim <sim> --pakset <zip> <pak>...`: その本体に pak を読ませ、出力の文字列（FATAL・ERROR・重複・使用状況の送信など）と、渡した pak ごとの「読んだ」行で判定する。`--self-test <pak>` で判定の自己確認（疑似の本体と壊した pak）。`--makeobj <makeobj>` を渡すと、scenario（`ci/pak_names_scenario/`）で、`makeobj list` の way・way-object・tunnel・bridge・roadsign・building・vehicle の名前を 1 つずつ本体に引く（引けなければ失敗。crossing は比べない）。引けるのに道具の一覧に出ない物は `--hidden <一覧>`（種類・名前・理由のタブ区切り）に無ければ失敗、一覧が古くなっても失敗（`--hidden-complete` は、pak に無くなった行も失敗にする）。pak に無いのに道具の一覧に出る名前も失敗（#245・#1843）。`pak_names_scenario/empty-16x16.sve` は、`128na/simutrans` の `0ef69091f` の `tests/automated-tests/empty-16x16.sve` の写し（Simutrans 本体と同じ Artistic License）。毎回 `settings.xml` を消す
- `ci/check_pak_refs.py --external <一覧> <pak>...`: ゲームも本体も使わずに pak のノードの木を読み、末尾の欠け・余りと、参照（XREF）の相手が一緒に置く pak にも `--external` の一覧（種類・名前・理由のタブ区切り。pakset にある物）にも無いときに失敗する。`--external-complete` は、一覧の行がどこからも参照されなければ失敗する。`--self-test <pak>` は壊した pak で失敗することの確かめ（#1843）
- `ci/bpy_blender.py`: PyPI の bpy を `blender` の実行ファイルのふりをして動かす（クラウドの Claude Code 用。[#1243](https://github.com/128na/simutrans-addon-dev/issues/1243)）。呼び口の `/usr/local/bin/blender` は `addons/ami/setup-cloud-render.sh` が作る。描画の道具の Blender の引数を足したら、ここにも足す（知らない引数は止まる）
- `ci/setup-dat-linter.sh <版> <置き場所>`: dat_linter（Linux 版か Windows 版）を、リリースの配布物の URL から curl で用意する（gh は使わない）。`fmt`（整形）は使わない（dat は生成するので、整形しても次の生成で戻る）。無い画像の指摘（`missing-image-file`）は、キーと obj の種類で抜けがある。v0.3.1 の way は `image[-][0]` が無いときの `image[-]` しか見ず、vehicle は絵を見ない（画像の無いフォルダに AMI の dat を 1 本ずつ写して検査し、way だけの dat 287 本と vehicle 3 本は終了コード 0。2026-12-30、#1904）。AMI で無い画像を落とすのは、`addons/ami/checks/check_cells.py`（icon・cursor 以外）、`addons/ami/checks/check_icons.py`（icon・cursor）と makeobj
- `dat_lint_extra/dat_lint_extra.py <dat かフォルダ>`: `dat_linter` と makeobj が見ない dat の静かな誤り（行末の `# 注記`・数値でない値・行頭の空白・知らないキー・知らない obj・way の絵の綴りと坂の欠け。一覧は `dat_lint_extra.py` の先頭の説明）を見る。`check.sh` から呼ぶ（`--self-test` で検査自身も確かめる）。キー表 `dat_schema.json` は kit の `core/dat_schema.json`（コミット `0bc64b7`）の写しで、直すときは kit の写し直しにする。キー表は simutrans-blender-kit（MIT）から借りたもの（`LICENSE.simutrans-blender-kit`）。差の表は `docs/records/2026-11-24_dat-linter-vs-kit-lint.md`
- `blender/check_ground_mask.py`: 256 の持ち分マスク（`sheetlib/cells.py` の `_ground_mask`）が、pak256 の地面の形（`objects/ground` の `draw_ground.py` の `column_span` と同じ決まりを書き写した物）と、平らと坂の 65 形で画素で一致するか、格子に並べて隙間・重なりが無いか、`side` の分け方、広げたマスクの列に途中の穴が無いか、1 段の台の上の十字と四方の坂の道路を並べて台の地面に穴が無いか、平らな道路がつながる奥の辺の上を空け、つながらない辺の上を塗るか、線路の版の `fill_back_band` が持ち分に届くか（`track_own_exits`）を見る（Blender なし。bpy を差し替えて読む。#321・#333・#354・#365）。AMI の `check.sh` から呼ぶ。numpy の版は AMI の `ci.env`
- ruff は、動かすと止まる誤りだけを見る（各アドオンと `tools/` の `ruff.toml`）
