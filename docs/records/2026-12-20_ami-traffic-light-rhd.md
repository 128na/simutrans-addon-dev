# 右側通行用の信号機（#890）

2026-12-20。`ami_sign_traffic_light_rhd`「信号機（右側通行用）」を足した記録。作りは [roadside.md の「道路の信号機の作り」](../../addons/ami/docs/objects/roadside.md#道路の信号機の作り824)、本体の絵の選び方は [way-addon.md の 13 章](../reference/way-addon.md#13-道路の信号機roadsign-の自動で切り替わる信号824)。

## 決めたこと

- 本体の信号の分岐は `image_left` を読まず、番号 0〜3 は左右の通行で同じ絵を使うので、1 つの物では両方に合わせられない。案は「別の物を足す」「本体を直す」「左側通行専用と書く」の 3 つで、ユーザーが「別の物を足す」を選んだ。
- 灯の並びは左右反対（赤が道の中心の側）。
- アイコンの右下に通行の向きの字を置く。案と比べは [icon-letters.png](2026-12-20_ami-traffic-light-rhd/icon-letters.png)。

## 確かめ

- 右側通行の地図は、`flat_1024_left_3.sve` の写しを展開して 1038 バイト目（`drive_on_left`）を `'1'` → `'0'` にし、圧縮し直して作った。`addon_check` の写しのフォルダに置き、`addon_check` には書いていない。ゲームで `settings.get_drive_on_left()` が `false` を返すのを確かめた。
- `ingame/traffic_light_sample.nut` の `SIGN` を `ami_sign_traffic_light_rhd` に変えた写しを敷き、直線 2・十字・T 字 4・角 4 の 11 の形を温暖側と降雪側で撮った: [温暖](2026-12-20_ami-traffic-light-rhd/rhd-warm.png)・[雪](2026-12-20_ami-traffic-light-rhd/rhd-snow.png)。どの形でも柱の腕は道路の内側へ出る。
- 左側通行用の絵（`ami_sign_traffic_light.png`）は、アイコンのセル以外は前と画素まで同じ。
- 確かめていないこと: 右側通行の地図で車両が信号で止まる動き（止まる決まりは通行の向きによらず本体の同じ分岐）、夜（点いた灯の色は左側通行用と同じ特殊色で、`tests/test_traffic_light_lamps.py` が 2 枚とも見る）、256 の絵をゲームで見ること。
