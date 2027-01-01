# AMI v1.23 のリリースの説明の下書き（#2062）

下の枠の中を写して使う。SHA-256 は CI の下書きにある値を残す。敷き方の頁へのリンクは版のタグ（`ami-v1.23`）の時点にしてある。締めまでに入った直しがあれば、「変わったこと」と「変更履歴」に足す。正式版にするときは、枠の 1 行目の「確認中の版（プレリリース）です。」を消す。

```md
**確認中の版（プレリリース）です。**

AMI v1.23。v1.22 から上げる人に向けて書いています。
大型空港の仕上げに、町の公園・坂の町・高速道路の休憩所・車両基地・工事中の景観・雪国の町・商店街・海辺・河川敷の運動場の物を足した版です。空港の路肩の欠け、雪の日の屋根、橋の登り口の青い点も直しました。

## 先に読んでください（前の版の保存データがある人）

v1.22 と v1.21 から上げる人は、置き直しは要りません。前に入れた `compat.tab` はそのままにします。開く前に、保存データを別の名前で残してください。

**v1.20 までの版（v1.19.1 など）から上げる人は、zip の `pak128` フォルダの `compat.tab` も入れ、いくつかの物を置き直してください。** `compat.tab` が無いまま前の保存データを開いて保存すると、名所の建物が消えます。`addons/pak128/compat.tab` がすでにある人は上書きせず、zip の `compat_ami.tab` の中身をそのファイルの末尾に書き足します（前に書き足した人は要りません）。気づき方と置き直す物の表は [v1.22 の説明](https://github.com/128na/simutrans-addon-dev/releases/tag/ami-v1.22)の「先に読んでください」と「置き直しが要る物」にあります。

## 入れ替えの手順

1. 保存データを別の名前で残す
2. ゲームの `addons/pak128/` にある AMI の pak（`ami*.pak`）を全部消す
3. `ami-v1.23.zip` の中の `pak128` フォルダを、ゲームの `addons` フォルダに入れる（`compat.tab` は上の「先に読んでください」のとおり）
4. 名前に「（旧位置）」が付く線路を使う人は、`ami-v1.23-old.zip` も同じように入れる
5. 保存データを開き、直後の窓に名所の建物の名前が並んでいないかを見る。`ami_` で始まる名所の建物の名前がいくつも並んだら `compat.tab` が効いていないので、保存せずにゲームを終了し、`compat.tab` を直してから元の保存データを開き直す（`ami_temple_hall` だけなら大丈夫です）

詳しい手順は zip の `ami_readme.txt` の「前の版からの入れ替え」にあります。

## v1.23 で増えた物

### 大型空港

| 物 | 置き場所 |
|---|---|
| 大型空港の高い管制塔（屋根の頂 約 60m） | 航空機のメニュー（駅の道具。アイコンの字は「高」） |
| 中央棟の前の道に並べる「空港の車寄せ」の停留所（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#中央棟の前の車寄せ)） | 道路のメニュー（停留所の道具） |
| エプロンの地面の表示: 作業車の通路、通路の横断部、駐機位置の番号 11・12・13（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#駐機場の地面の表示)） | 航空機のメニュー（重ねる道具） |
| 空港の貨物上屋（貨物を受け付ける建物。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#空港の貨物上屋)） | 航空機のメニュー（駅の道具。アイコンの字は「荷」） |
| 貨物の積み込み車と航空コンテナの置き場（貨物は受け付けません。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#貨物の積み込み車とコンテナの置き場)） | 航空機のメニュー（駅の道具） |
| 空港の燃料タンク（2×2 の名所の建物。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#空港の燃料タンク)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |
| 斜めの誘導路の片側がエプロンのときの版と、路肩の部品 | メニューには出ません（路肩を敷くツールが自動で敷きます。ツールは「特殊ツール → スクリプトツールを読み込む」の `ami_place_taxiway_shoulder`） |
| 空港の外周の柵（直線・角・端。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#空港の外周の柵)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |
| 空港の守衛所と、上がった遮断機の門（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#空港の門と守衛所)） | 守衛所は地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」。門は道路の標識の道具 |
| 空港の吹き流し（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#空港の吹き流し)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |

### 町の公園と山道

| 物 | 置き場所 |
|---|---|
| 公園の土の園路（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#町の公園)） | 水路を引く道具（敷石の歩道と同じ） |
| 幹を円いベンチで囲む大きな木（ケヤキ・クスノキ）、公園の桜の並木、児童遊園（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#町の公園)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |
| 落石防護柵の両側の版の曲がり（円弧のカーブ・L 字のカーブ。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#ガードレールと落石防護柵)） | 道路のメニュー（重ねる道具） |
| 道路の路肩の両側に立つスノーポール（重ねる物。雪国の道向け。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#スノーポール)） | 道路のメニュー（重ねる道具。アイコンの左上が「雪」） |
| 商店街の道の両側に立つすずらん灯（重ねる物。1924 年から。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#すずらん灯)） | 道路のメニュー（重ねる道具。アイコンの左上が「灯」） |
| 商店街の通りの入口に立てる門（重ねる物。1935 年から。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#商店街の門)） | 道路のメニュー（重ねる道具。アイコンの左上が「門」） |
| 道路と線路の脇に引く防雪柵（隣の升に引く。雪の地では足元に吹きだまり。横切らせないでください。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#防雪柵)） | 水路を引く道具 |

### 坂の町

| 物 | 置き場所 |
|---|---|
| 幅の狭い石段の路地（1 段と 2 段の坂が石段。速さ 2 km/h。線路と交わる所は歩道の踏切の絵になります。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#幅の狭い石段の路地)） | 道路のメニュー |
| 急な坂の滑り止め舗装（2 段の坂の道路に重ねる。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#急な坂に滑り止めの舗装を敷く)） | 路面軌道のメニュー（重ねる道具） |
| 坂の掘り込み車庫と階段、坂の玄関階段（段々の宅地の石積みの前に建てる。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#石積みに車庫と階段を付ける)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |

### 高速道路の休憩所と駐車場

| 物 | 置き場所 |
|---|---|
| 大型車の駐車場（3 台・2 台・1 台・空き・照明灯。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#大型車の駐車場)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |
| 高速道路の休憩所の建物（売店とトイレの 1 棟。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#高速道路の休憩所の建物)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |
| 給油所の建物（2×1 と 2×2。町なかの道の脇にも。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#給油所の建物)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |
| 自走式の立体駐車場（鉄骨 2×1・コンクリート 2×2。駅前や空港の脇にも。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#立体駐車場)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |

### 車両基地

| 物 | 置き場所 |
|---|---|
| 電車区の留置線に使う、床が砕石の線路「在来線（構内用・砕石の床）」。線の間が草にならず、道床の砕石と続いた地面になります（地上だけ。踏切のマスは通常の在来線を敷きます。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#電車区車両基地の地面と設備)） | 線路のメニュー |
| 鉄道の資材置き場（車輪・レール・まくらぎ。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#鉄道の資材置き場)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |
| 鉄道の信号扱所（線路を見下ろす 2 階建て。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#鉄道の信号扱所)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |

### 町の角

| 物 | 置き場所 |
|---|---|
| 昭和の交番（2 階建て。町の角や駅前に。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#昭和の交番)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |
| 丹頂形の電話ボックス（赤い屋根の昭和の公衆電話。歩道用と、道路の奥・手前用。1954 年から。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#丹頂形の電話ボックス)） | 標識の道具（道路用は道路のメニュー、歩道用は船のメニュー） |

商店街の門の看板は桜の模様、交番の看板は白い枠です（読める字は書きません）。すずらん灯・商店街の門・電話ボックス・交番を 1 本の通りに並べた例は[商店街の作り方（例）](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#商店街の作り方例)にあります。

### 海辺

| 物 | 置き場所 |
|---|---|
| 砂浜の舗装「歩道（砂浜）」と、海岸の坂に敷く「歩道（波打ち際）」（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#砂浜と波打ち際)） | 船のメニュー（水路を引く道具） |
| 波打ち際の角の升を埋める地面の置物「海岸の角（砂浜）」（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#砂浜と波打ち際)） | 地図の編集ツールの修景物設置ツール（公共事業者のプレイヤー）。一覧のいちばん下。角の坂だけに置いてください |
| 海水浴場の区画 3 種（パラソルと人・監視台・よしず張りの休憩所。砂浜の舗装の中に置きます。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#海水浴場の区画)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |
| 海水浴場の海の家（2×2。シャワーと更衣室。1955 年から。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#海水浴場の区画)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |

### 河川敷の運動場

| 物 | 置き場所 |
|---|---|
| 土の野球グラウンド 2 種（全面が土・内野だけ土。3×3）とバックネット（1×1）。1950 年から（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#河川敷の運動場)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |
| サッカーゴール（1×1。2 つを向かい合わせに置くと草地がサッカー場に見えます）と、テントとベンチ（1×1）。1950 年から（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#河川敷の運動場)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |
| 運動場や校庭の縁に引く防球ネット（隣の升に引く。横切らせないでください。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#河川敷の運動場)） | 水路を引く道具 |

### 工事中の景観

| 物 | 置き場所 |
|---|---|
| 舗装前の路盤の道路「造成中の道路」（20 km/h。上に完成した道を引くと替わります。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#造成中の道路)） | 道路のメニュー |
| まくらぎもレールも無い砕石の路盤「造成中の線路」（20 km/h。上に完成した線路を引くと替わります。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#造成中の線路)） | 線路のメニュー |
| 床が途中で切れて鉄筋の出た「造成中の高架」（道路と線路。20 km/h。上に完成した高架を引くと替わります。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#造成中の高架)） | 道路のメニュー・線路のメニュー |
| 工事現場の鋼板の仮囲い（道路と線路に重ねる。両側・奥・手前の版。車の通る道は奥の版を使います。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#工事の仮囲い)） | 道路のメニュー・鉄道のメニュー（重ねる道具） |
| 工事現場の重機の区画（土工・クレーン・ローラーとダンプ。夜は投光器がともります。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#工事現場の重機)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |
| 工事の通行止めの柵（完成した道路と造成中の道路の境に置く。車は止まりません。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#工事の通行止めの柵)） | 道路のメニュー（標識の道具。アイコンの字は「工」） |
| 工事現場の土砂の山と現場事務所（夜は事務所の窓と投光器がともります。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#工事現場の土砂の山と現場事務所)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |
| 工事現場の区画のまわりの草を埋める土の地面「歩道（工事現場の土）」（夏と雪の絵。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#工事現場の土の地面)） | 水路を引く道具 |
| 高架の橋脚の下に敷く土の地面「歩道（工事現場の土・高架下用）」（道具のアイコンを Ctrl を押しながら押して「市道化を禁止する」と「自家用車進入禁止」にチェックを入れてから敷きます。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#工事現場の土の地面)） | 道路のメニュー（左端。アイコンの右下が「道」） |

### 雪国の町

| 物 | 置き場所 |
|---|---|
| 軒の下が通路になる町家「町家（雁木・板壁）」「町家（雁木・白壁）」（続けて並べると通路がつながります。[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#雪国の町雁木の町家)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |
| 裏庭に置く雪囲い「雪囲い（雪つり）」「雪囲い（三角の囲い）」「雪囲い（屏風）」「雪囲い（組み合わせ）」（[雪囲い](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#雪囲い)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |
| 道端に置く雪の山「雪の山（単独）」「雪の山（帯）」（帯は向きを選んで置きます。[雪の山](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#雪の山)） | 地図の編集ツール（公共事業者のプレイヤーだけ）の「ランドマーク建設ツール」 |

## できるようになったこと・変わったこと

### 運河の橋

- 歩道の道（道路の版）が、景観の運河と 30 km/h の運河（canal_030）を渡る所は、黒い舗装の跳ね橋でなく石の橋になります（新しい石段の路地も同じく石の橋で渡ります）。
- 里道と土の道が同じ運河を渡る所は、道の幅の低いコンクリートの桁橋になります。pak128 やほかのアドオンの 3〜30 km/h の道路も同じ絵になります。
- どちらも船は橋の下をくぐります。前に敷いた踏切は、開くと新しい物に替わります。

### そのほか

- スクリプトツールを選んでも何も起きない（マスの詳細の窓が開くだけ）ときの確かめ方と直し方を、zip の `ami_readme.txt` に足しました（[架線など・停留所・標識](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#架線など停留所標識)）。
- 敷き方の注意を足しました: 壁・ガードレール・道路の電柱などを pak128 の架線やトロリーバスの架線などの上に重ねると、架線が置き換わって電化が消えます（[壁と架線](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#線路道路の壁と架線)）。
- 高速道路の背の高い防音壁は AMI にありません。SIS アドオン（別の作者の物）を使う案内を足しました（[案内](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#線路道路の壁と架線)）。
- 坂の町の敷き方（段の境目を植え込みで石垣にする・崖の端の岩肌を隠す・石段を道の手前で止める）を足しました（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#坂の町の敷き方)）。
- 路肩を敷くツールが、斜めの誘導路の片側だけがエプロンの所と、滑走路の端の脇の 1 マスも埋めます。路肩の先がエプロンで斜めの路肩を敷けないマスは、座標を知らせます。
- 路肩を敷くツールで出ていた、短い斜めの角の欠け・黒や灰色のとがりと、短い誘導路の枝の付け根で舗装から離れて残る路肩を直しました。横へ 1 マスだけずれる短い斜めでは、十字・T 字の路肩の途切れと、舗装にかぶる路肩も直しました。
- 直角の曲がりの片方の脇がエプロンや建物のときに、外側の路肩の丸みに出ていた段を直しました。
- 誘導線付きのエプロンを斜めに引くと、黄色の線がまっすぐの斜めになります。斜めの線の分かれ目も斜めにつながります。
- 敷き方の説明を足しました: 高架の線路を 2 線から 4 線に広げる順番（前の順番では床に穴が出ました）、鉄道の基盤の版で 3 本の同心の輪を作るときの角の敷き分け、地形の階段の岩肌を建物で隠す置き方。
- 敷き方の説明を足しました: 駅のホームの間を歩いて渡る構内踏切の作り方。遮断機の無い木の踏み板の渡りも、土の道や里道を横切らせると作れます（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#ホームの間を歩いて渡る構内踏切)）。 <!-- v1.23-2247.1 -->

## 前の版で敷いた所を手直しすると良くなる所

そのままでも開けて遊べます。

- v1.22 までに敷いた空港の路肩: 「路肩を敷くツール」で大型の誘導路か大型の滑走路のマスを 1 回クリックすると、短い斜めの角の欠けととがり、直角の曲がりの外側の段、横へ 1 マスだけずれる短い斜めの路肩の途切れと舗装へのかぶりが直ります。つながっていない空港は、それぞれ 1 回です。長い誘導路で「残り」の知らせが出たら、知らせの座標ももう 1 回クリックします。
- 前の順番で広げた 4 線の高架で、分かれ目の床に草が見える所: 敷き直します（[順番](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#高架を-2-線から-4-線に広げる)）。

## 見た目が変わる所（置き直しは要りません）

- 料金所の札の字（「一般」「ETC」）を無くし、設備の形で見分けるようにしました。有人は係員のいる小屋と閉じた遮断棒、ETC は低い機械と白いアンテナ・車線の両脇の青い帯と開いた遮断棒です。前に建てた料金所は、版を上げるだけで新しい絵になります（[料金所](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#料金所)）。
- 田んぼ・畑・茶畑の縁に出ていた草の点線が消えます。
- 誘導線付きのエプロンの斜めの線と分かれ目の形。
- 斜めが横へ 1 マスだけずれる短い誘導路で、画面で縦に見える路肩の上下の端の小さな段と、雪の日の白い切れ目を直しました。
- 雪の日の空港の格納庫・ゲート・搭乗橋の屋根と路肩の雪の色を、地面の雪に合わせました。展望デッキの日よけの下の灰色の壁も直しました。
- 雪の日の温泉旅館・農家の母屋・ロープウェイの駅・新交通の歩道橋の屋根が、陰の側で灰色に沈まなくなりました。漁船の停留所の船にも雪が載ります。
- 雪の日の路肩の雪の縁の欠けと段（鋭い角の路肩、横へ 1 マスだけずれる誘導路、誘導路が滑走路に鈍い角でつながる角）を直しました。
- 雪の日の河原の草むらと、秋のはさ掛けの足元の刈り株を直しました。
- 線路の高架の、斜めと直線の折れる角の黒い点（雪の日に目立つ）を直しました。
- 道路と線路の橋の登り口の側面に見えた青い点を消しました。
- 新交通の T 字と十字の絵を、走行路が直角に交わる形から、鉄道の分岐のように斜めにつながる形に変えました。
- 新交通の信号機が、軌道の中央ではなく、進む向きの左の脇に立つようになりました。階段状の斜めでは側壁に沿って立ちます。
- 歩道の街灯と中央分離帯の街灯（植栽・分離帯）の柱が、1/2 の縮小で根元から離れて見えたのを直しました。灯の位置が 1px 横にずれるだけです。 <!-- v1.23-2250.1 -->

## 動作確認

- 確かめた版: Simutrans OTRP v64_3_1（pak128）。v65 は、足した物（海の家を除く）を敷けることと、前の版の保存データを開けることを確かめました。本家 125.0.1（pak128）は起動することを確かめました。OTRP v64・v64_3・v63.3 は確かめていません。
- **ヘリポートが滑走路の無い 1 マスで離着陸できるのは、OTRP v65 からです**（それより前の版と本家では、ヘリポートは見た目の違う駐機場です）。
- 導入・敷き方・道具の場所は zip の `ami_readme.txt` にあります。

## 既知の制限

- 空港の路肩は、地図を回すと崩れます。「路肩を敷くツール」で大型の誘導路と大型の滑走路のマスをもう一度 1 回ずつクリックすると直ります。
- 急な坂の滑り止め舗装は、高架の上には敷けません。
- 「海岸の角（砂浜）」は、OTRP v64_3_1 以前と本家で、名前順で後ろの地面の置物を持つアドオンも入れていると、新しい地図を作る・広げるときに生えることがあります（v65 以上では起きません）。v64_3 以前と本家では、AMI を外して保存データを読むと、置いた角が別の地面の置物に化けることがあります。外す前にブルドーザーで消してください。
- OTRP v65 で、道具の窓の「斜めの併設を許可」（はじめは入っていません）を入れたまま、曲がりの形の路面表示・滑り止め舗装・道路の上の路面軌道の上に Ctrl を押して敷くと、置き換わらず 2 枚重なります。チェックを外して敷き直してください。重なった所は、撤去の道具で重ねた物が無くなるまで撤去してから、はじめと同じように隣のマスから引いて敷きます。
- 運河の石の橋と桁橋では、長い船は通る間だけ橋の上に重なって見えます。石段の路地の橋では、歩く人が橋の脇の水面の上を通って見えます。

直していない見た目と制限は[既知の見た目と制限](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/v1-known-limitations.md)にまとめています。敷き方は[敷き方の頁](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md)にあります。敷き方の頁で「v1.23 から」と書いた所は、v1.22 までの版にはありません。

## 不具合の報告

[このリポジトリの issue](https://github.com/128na/simutrans-addon-dev/issues) に書いてください。次の 3 つがあると直しやすいです。

- 本体の版（例: OTRP v65）
- AMI の版（例: v1.23）
- 画面の画像

## 変更履歴

（締めの後に、敷き方の頁の v1.23 の行をそのまま写す。）

## SHA-256

（CI の下書きの値を残す。）
```
