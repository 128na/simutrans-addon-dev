# 空港の滑走路と路肩 4 種の見本（2026-12-18、#830）

## 目的 / 発端

#689 の続き（段 2）。pak256 の `pak256_runway_large` と、滑走路の路肩 4 種（`_ew_n`・`_ew_s`・`_ns_w`・`_ns_e`）を、景観アドオンとして AMI に入れる（ADR 0025 の範囲）。

## 分かったこと（事実）

- 元は pak256 の `objects/airport/draw_airport_large.py`（`runway_colour`・`number_colour`・`shoulder_colour` の `rwsh`。MIT、同じ著作者）。値は滑走路が `cost` 175000・`maintenance` 3000・`topspeed` 100・`system_type` 1、路肩が `cost` 20000・`maintenance` 300・`topspeed` 20・`system_type` 0、どちらも `max_weight` 20・`intro_year` 1900。
- 番号の字は AMI の作りで足せた。pak256 の 3×5 の字の表（`DIGITS`）は「升の中の点 (u, v) → 色」の関数なので、`sheetlib/airport.py` の色関数と同じ形に写せる。128 のシートでも 09・27・18・36 が読める（`panel_runway_zoom.png`）。
- 向きで絵を変える要否: 路肩は、舗装を寄せる辺が物ごとに決まる（東西の滑走路の北・南、南北の滑走路の西・東）ので、4 つの別の way にした（pak256 と同じ）。滑走路は向きなしで、端の升の番号は開いた辺で決まり、1 つの絵が東西・南北の両方に使える。
- `ingame/airport_runway_sample.nut` で、東西の滑走路（x 1〜10・y 5）と南北の滑走路（x 5・y 1〜10）に路肩を両脇に敷き、way の名前とつながりが期待どおりだった（温暖・雪）。
- 既存の空港の 7 対象（誘導路・誘導路の路肩 2・曲がりの外側の路肩の端 2・エプロン 2）は、描き直して前（231e188d）と比べ、全部同じ絵だった。
- ユーザーが見本を承認した（2026-12-18「このまま本番へ」。路肩の形・番号の字・雪の色はそのまま）。

![温暖と雪、東西・南北の滑走路](2026-12-18_airport-runway-screens/panel_games.png)

![滑走路のシート（温暖と雪。左から ns・ew・s・w・n・e の端・十字・単独）](2026-12-18_airport-runway-screens/panel_runway_sheet.png)

![端の升の番号の拡大（最近傍 5 倍。左上から 18・27・36・09）](2026-12-18_airport-runway-screens/panel_runway_zoom.png)

![路肩 4 種（上から温暖の ew_n・ew_s・ns_w・ns_e、雪の同じ順。左から ew・ns・端 4 向き・カーブ 4）](2026-12-18_airport-runway-screens/panel_shoulders.png)

## 推測・未確認事項

- 滑走路の色関数（番号の字・端の升・路肩の内の隅の幅）の退行を見る自動の検査は無い。
- 滑走路から誘導路へ出る所（路肩の区切りと誘導路の路肩の内の隅）は、敷いて確かめていない。
- 飛行機を走らせる確かめ、夜の絵は確かめていない。
- 256 は dat だけ（`src256/`）。256 の絵は作らない（ADR 0015）。

## 結果どうしたか

`sheetlib/airport.py` に滑走路と路肩の色関数を足し、`ami_runway_large`・`ami_runway_shoulder_<ew_n|ew_s|ns_w|ns_e>` を登録した。#830 の PR を参照。
