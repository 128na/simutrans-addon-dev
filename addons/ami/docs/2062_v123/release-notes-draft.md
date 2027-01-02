# AMI v1.23 のリリースの説明の下書き（#2062）

下の枠の中を写して使う。SHA-256 は CI の下書きにある値を残す。敷き方の頁へのリンクは版のタグ（`ami-v1.23`）の時点にしてある。締めまでに入った直しがあれば、「変わったこと」と「変更履歴」に足す。正式版にするときは、枠の 1 行目の「確認中の版（プレリリース）です。」を消す。

```md
**確認中の版（プレリリース）です。**

AMI v1.23。v1.22 から上げる人に向けて書いています。

- **増えた物**: 大型空港の仕上げ（高い管制塔・貨物上屋・外周の柵など）、町の公園、坂の町、高速道路の休憩所と駐車場、車両基地、商店街、海辺、河川敷の運動場（サッカーゴール・テントも）、ダムの堤体、水力発電所の建屋、町の火の見やぐら・消防団の詰所・ごみの集積所、祭り（提灯の列・屋台・盆踊りのやぐら・のぼり旗）、工事現場、雪国の町の物。
- **直した所**: 空港の路肩の欠け、雪の日の屋根の色、橋の登り口の青い点など。料金所と新交通は絵が変わります。
- **保存データ**: v1.22 と v1.21 で作った保存データは、置き直し無しで続けられます。開く前に、別の名前で控えを残してください。**v1.20 までの版から上げる人は、`compat.tab` を入れないと名所の建物が消えます**（次の節）。
- **入れ替え**: 前の版の pak（`ami*.pak`）を全部消してから入れます。
- **電化した道路と線路に、スノーポール・すずらん灯・商店街の門・仮囲いなどを重ねないでください。** pak128 の架線やトロリーバスの架線が置き換わって、電化が消えます。
- **地図を回すと、空港の路肩が崩れます。** ツールで敷き直すか、元の向きに戻せば直ります（「既知の制限」）。
- **「海岸の角（砂浜）」を使う人**は、AMI を外す前やほかのアドオンと一緒に使う前に、「既知の制限」を読んでください。

## 先に読んでください（前の版の保存データがある人）

- **v1.22 と v1.21 から上げる人**: 置き直しは要りません。前に入れた `compat.tab` はそのままにします。
- **v1.20 までの版（v1.19.1 など）から上げる人**: zip の `pak128` フォルダの `compat.tab` も入れ、いくつかの物を置き直してください。`compat.tab` が無いまま前の保存データを開いて保存すると、名所の建物が消えます。置き直す物の表は [v1.22 の説明](https://github.com/128na/simutrans-addon-dev/releases/tag/ami-v1.22)の「置き直しが要る物」にあります。
- **v1.20 までの版から上げる人で、`addons/pak128/compat.tab` がすでにある人**: 上書きせず、zip の `compat_ami.tab` の中身をそのファイルの末尾に書き足します（前に書き足した人は要りません）。空の行を挟んだり、前の行とつなげたりしないでください。

## 入れ替えの手順

1. 保存データを別の名前で残す
2. ゲームの `addons/pak128/` にある AMI の pak（`ami*.pak`）を全部消す
3. `ami-v1.23.zip` の中の `pak128` フォルダを、ゲームの `addons` フォルダに入れる（`addons/pak128/compat.tab` がすでにある人は、zip の `compat.tab` だけは入れない）
4. 道具の一覧で名前に「（旧位置）」が付く線路を使っている人は、`ami-v1.23-old.zip` も同じように入れる（使っていなければ要りません）
5. 保存データを開き、直後の窓を見る。`ami_` で始まる名所の建物の名前がいくつも並んだら `compat.tab` が効いていないので、保存せずにゲームを終了し、`compat.tab` を直してから元の保存データを開き直す（よくある原因は、ファイルが `addons/pak128/` に無い、書き足したときに空の行が挟まった・前の行とつながった）。`ami_temple_hall`（前の版の本堂）1 つだけなら大丈夫です

詳しい手順は zip の `ami_readme.txt` の「前の版からの入れ替え」にあります。

## v1.23 で増えた物

表の見方:

- 置き場所が「**名所の建物**」の物は、公共事業者のプレイヤーに切り替えて、「マップ編集ツール」の「ランドマーク建設ツール」で建てます（ふつうの会社のツールバーには出ません）。「向き」は初めは「ランダム」なので、選んでから建ててください。消すときも公共事業者で消します。
- 「**重ねる道具**」は、敷いてある道路や線路の上に引く道具です（架線と同じ種類）。重ねる物は 1 マスに 1 つです。
- 「〇〇年から」と書いていない物は、1900 年から使えます。

### 大型空港

| 物 | 置き場所 | 敷き方 |
|---|---|---|
| 大型空港の高い管制塔（屋根の頂 約 60m） | 航空機のメニュー（駅の道具。アイコンの字は「高」） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#大型空港のターミナル) |
| 空港の車寄せ（中央棟の前の道に並べる停留所。1950 年から） | 道路のメニュー（停留所の道具。アイコンの字は「空」） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#中央棟の前の車寄せ) |
| エプロンの地面の表示（作業車の通路、通路の横断部、駐機位置の番号 11・12・13） | 航空機のメニュー（重ねる道具） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#駐機場の地面の表示) |
| 空港の貨物上屋（貨物を受け付ける建物） | 航空機のメニュー（駅の道具。アイコンの字は「荷」） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#空港の貨物上屋) |
| 貨物の積み込み車、航空コンテナの置き場（貨物は受け付けません） | 航空機のメニュー（駅の道具。アイコンの字は「駅」） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#貨物の積み込み車とコンテナの置き場) |
| 空港の燃料タンク（2×2） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#空港の燃料タンク) |
| 空港の外周の柵（直線・角・端） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#空港の外周の柵) |
| 空港の守衛所 | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#空港の門と守衛所) |
| 空港の門（上がった遮断機。車の動きは変わりません） | 道路のメニュー（標識の道具） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#空港の門と守衛所) |
| 空港の吹き流し | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#空港の吹き流し) |
| 片側がエプロンの斜めの誘導路と、路肩の部品 | 路肩を敷くツールが自動で敷きます | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#斜めの誘導路の注意) |

### 町の公園

| 物 | 置き場所 | 敷き方 |
|---|---|---|
| 歩道（公園の土の園路） | 船のメニュー（水路を引く道具） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#公園の土の園路) |
| 幹を円いベンチで囲む大きな木（ケヤキ・クスノキ） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#ベンチを囲む大きな木) |
| 桜の並木、児童遊園 | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#町の公園) |

### 坂の町と山道

| 物 | 置き場所 | 敷き方 |
|---|---|---|
| 石段の路地（坂が石段になる細い道。2 km/h） | 道路のメニュー | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#幅の狭い石段の路地) |
| 急坂の滑り止め舗装（2 段の坂の道路に重ねる） | 路面軌道のメニュー | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#急な坂に滑り止めの舗装を敷く) |
| 坂の掘り込み車庫と階段（1960 年から）、坂の玄関階段。どちらも段々の宅地の石積みの前に建てる | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#石積みに車庫と階段を付ける) |
| 落石防護柵（両側）の曲がり（円弧のカーブ・L 字のカーブ） | 道路のメニュー（重ねる道具） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#ガードレールと落石防護柵) |

### 高速道路の休憩所と駐車場

| 物 | 置き場所 | 敷き方 |
|---|---|---|
| 大型車の駐車場（3 台・2 台・1 台・空き・照明灯。1960 年から） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#大型車の駐車場) |
| 「休憩所（売店とトイレ）」: 3×2 | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#高速道路の休憩所の建物) |
| 給油所（2×1）、大きな給油所（2×2） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#給油所の建物) |
| 立体駐車場（鉄骨。2×1）、大型立体駐車場（コンクリート。2×2）。1960 年から | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#立体駐車場) |

### 車両基地

| 物 | 置き場所 | 敷き方 |
|---|---|---|
| 「在来線（構内用・砕石の床）」: 並べても線の間が草にならない線路。地上だけ。踏切のマスは通常の在来線を敷きます | 鉄道のメニュー | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#電車区車両基地の地面と設備) |
| 鉄道の資材置き場（車輪・レール・まくらぎ） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#鉄道の資材置き場) |
| 鉄道の信号扱所（2 階建て） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#鉄道の信号扱所) |

### 商店街と町の角

1 本の通りに並べた例は[商店街の作り方（例）](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#商店街の作り方例)にあります。

| 物 | 置き場所 | 敷き方 |
|---|---|---|
| すずらん灯（道の両側に立つ街灯。1924 年から） | 道路のメニュー（重ねる道具。アイコンの字は「灯」） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#すずらん灯) |
| 商店街の門（看板は桜の模様。1935 年から） | 道路のメニュー（重ねる道具。アイコンの字は「門」） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#商店街の門) |
| 昭和の交番（2 階建て。1950 年から） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#昭和の交番) |
| 火の見やぐら（鉄骨は 1926 年から。木造） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#火の見やぐら) |
| ごみの集積所（道ばたの青い網の袋の山。1964 年から） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#ごみの集積所) |
| 祭りの提灯の列（赤白の提灯の綱。両側・奥・手前。夜は灯る） | 船のメニュー（重ねる道具） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#祭りの提灯の列) |
| 盆踊りのやぐら（太鼓と提灯の台） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#盆踊りのやぐら) |
| 縁日の屋台（焼き物・金魚すくい・りんご飴とわたあめ。1926 年から） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#縁日の屋台) |
| 祭りののぼり旗（歩道の両側に立つ赤と白の旗） | 標識の道具（船のメニュー） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#祭りののぼり旗) |
| 消防団の詰所（妻入り・平入り。赤い扉と赤い丸灯。1947 年から） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#消防団の詰所) |
| 丹頂形の電話ボックス（赤い屋根の公衆電話。歩道用と、道路の奥・手前用。1954 年から） | 標識の道具（歩道用は船のメニュー、道路用は道路のメニュー） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#丹頂形の電話ボックス) |

### 海辺

| 物 | 置き場所 | 敷き方 |
|---|---|---|
| 「歩道（砂浜）」、「歩道（波打ち際）」: 波打ち際は海岸の坂に敷く | 船のメニュー（水路を引く道具） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#砂浜と波打ち際) |
| 「海岸の角（砂浜）」: 波打ち際の角を埋める。角の坂だけに置いてください | 公共事業者のプレイヤーの「マップ編集ツール」の「修景物設置ツール」（一覧のいちばん下） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#砂浜と波打ち際) |
| 海水浴場の区画（パラソル・監視台・休憩所。1930 年から） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#海水浴場の区画) |
| 海水浴場の海の家（2×2。1955 年から） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#海水浴場の区画) |

### 河川敷の運動場

| 物 | 置き場所 | 敷き方 |
|---|---|---|
| 土の野球グラウンド（全面が土・内野だけ土。3×3）、バックネット。1950 年から | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#河川敷の運動場) |
| サッカーゴール（2 つを向かい合わせに置くと草地がサッカー場に見えます）、テントとベンチ。1950 年から | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#河川敷の運動場) |
| 防球ネット（運動場や校庭の隣のマスに引く。道路・線路を横切らせないでください。1950 年から） | 船のメニュー（水路を引く道具） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#河川敷の運動場) |

### ダム

| 物 | 置き場所 | 敷き方 |
|---|---|---|
| ダムの堤体（面と、左右の端・放流ゲート・水圧鉄管。4 段の崖の手前に並べてコンクリートのダムに見せる） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#ダムの堤体) |
| 水力発電所の建屋（ホール・制御室と変圧器。ダムの下や川の横に並べる。1924 年から） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#水力発電所の建屋) |

### 工事現場

「造成中」の道路・線路・高架は 20 km/h です。上に完成した物を引くと替わります。

| 物 | 置き場所 | 敷き方 |
|---|---|---|
| 造成中の道路（舗装前の路盤） | 道路のメニュー | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#造成中の道路) |
| 造成中の線路（まくらぎもレールも無い路盤） | 鉄道のメニュー | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#造成中の線路) |
| 造成中の高架の道路・線路（床が途中で切れて鉄筋が出ている） | 道路のメニュー・鉄道のメニュー | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#造成中の高架) |
| 工事の仮囲い（道路用と線路用。両側・奥・手前。車の通る道は奥の版を使います。ほかの版は手前の板が車を隠します） | 道路のメニュー・鉄道のメニュー（重ねる道具） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#工事の仮囲い) |
| 工事の通行止めの柵（完成した道路の端に置く。車は止まりません） | 道路のメニュー（標識の道具。アイコンの字は「工」） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#工事の通行止めの柵) |
| 工事現場の重機（土工・クレーン・ローラーとダンプ） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#工事現場の重機) |
| 工事現場の土砂の山、現場事務所 | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#工事現場の土砂の山と現場事務所) |
| 「歩道（工事現場の土）」: 現場のまわりの草を埋める地面 | 船のメニュー（水路を引く道具） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#工事現場の土の地面) |
| 「歩道（工事現場の土・高架下用）」: 橋脚と同じマスに敷ける版。先に「市道化を禁止する」と「自家用車進入禁止」にチェックを入れます | 道路のメニュー（左端。アイコンの右下に「道」） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#工事現場の土の地面) |

### 雪国の町

| 物 | 置き場所 | 敷き方 |
|---|---|---|
| 「町家（雁木・板壁）」、「町家（雁木・白壁）」: 並べると軒の下の通路がつながる | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#雪国の町雁木の町家) |
| 雪囲い（雪つり・三角の囲い・屏風・組み合わせ） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#雪囲い) |
| 雪の山（単独・帯） | 名所の建物 | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#雪の山) |
| スノーポール（道路の両側に立つ紅白の柱） | 道路のメニュー（重ねる道具。アイコンの字は「雪」） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#スノーポール) |
| 防雪柵（道路や線路の隣のマスに引く。道路・線路を横切らせないでください） | 船のメニュー（水路を引く道具） | [敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#防雪柵) |

## できるようになったこと・変わったこと

### 運河の橋

景観の運河と 30 km/h の運河（canal_030）を渡る橋が変わりました。前に敷いた所も、保存データを開くと替わります。船は橋の下をくぐります。

- 歩道（道路用）が渡る所は、黒い舗装の跳ね橋でなく石の橋になります。新しい石段の路地も石の橋です。
- 里道と土の道が渡る所は、道の幅の低いコンクリートの桁橋になります。pak128 やほかのアドオンの 3〜30 km/h の道路も、この橋になります。

### 空港の路肩を敷くツール（`ami_place_taxiway_shoulder`。OTRP v64 以降）

「特殊ツール」の「スクリプトツールを読み込む」で選び、大型の誘導路か大型の滑走路のマスをクリックするツールです。

- 片側だけがエプロンの斜めの誘導路と、滑走路の端の脇の 1 マスも埋めます。路肩の先がエプロンで敷けない斜めのマスは、座標を知らせます（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#斜めの誘導路の注意)）。
- 次の崩れを直しました。前に敷いた空港は、クリックし直すと直ります（「前の版で敷いた所の手直し」）。
  - 短い斜めの角の欠けと、黒や灰色のとがり
  - 横へ 1 マスだけずれる短い斜めの、路肩の途切れと舗装へのかぶり
  - 短い誘導路の枝の付け根で、舗装から離れて残る路肩
  - 片方の脇がエプロンや建物の直角の曲がりで、外側の丸みに出る段

### 敷き方の説明に足したこと

- 駅のホームの間を歩いて渡る構内踏切の作り方。遮断機の無い木の踏み板の渡りも作れます（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#ホームの間を歩いて渡る構内踏切)）。 <!-- v1.23-2247.1 -->
- 坂の町の作り方（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#坂の町の敷き方)）と、地形の階段の岩肌を建物で隠す置き方（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#地形の階段の岩肌を隠す)）。
- 高架の線路を 2 線から 4 線に広げる順番を直しました（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#高架を-2-線から-4-線に広げる)）。
- 鉄道の基盤の版で、3 本の同心の輪を作るときの角の敷き分け（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#版の選び方)）。
- 高速道路の背の高い防音壁は AMI に無いので、SIS アドオン（別の作者の物）を使う案内（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#線路道路の壁と架線)）。
- スクリプトツールを選んでも何も起きない（マスの詳細の窓が開くだけ）ときの直し方（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#架線など停留所標識)。zip の `ami_readme.txt` にもあります）。

## 前の版で敷いた所の手直し

そのままでも遊べます。直したい人だけ行ってください。

- **v1.22 までに敷いた空港の路肩**: 路肩を敷くツールで、大型の誘導路か大型の滑走路のマスを 1 回クリックします。つながっていない空港は、それぞれ 1 回です。長い誘導路で「残り」の知らせが出たら、知らせの座標ももう 1 回クリックします。知らせが出なくても崩れたまま残った所があれば、そこの誘導路か滑走路をクリックします。
- **前の順番で 4 線に広げた高架で、分かれ目の床に草が見える所**: 新しい順番で敷き直します（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#高架を-2-線から-4-線に広げる)）。

## 見た目が変わる所（置き直しは要りません）

### 雪の日

- 空港の格納庫・ゲート・搭乗橋の屋根と、路肩の雪の色を、地面の雪に合わせました。展望デッキの日よけの下の灰色の壁も直しました。
- 温泉旅館・農家の母屋・ロープウェイの駅・新交通の歩道橋の屋根が、灰色に沈まなくなりました。漁船の停留所の船にも雪が載ります。
- 空港の路肩の、雪の縁の欠け・段・切れ目を直しました。
- 河原の草むらの絵を直しました。

### そのほか

- 料金所の札の字（「一般」「ETC」）を無くし、設備の形で見分けるようにしました。有人は係員のいる小屋と閉じた遮断棒、ETC は低い機械・白いアンテナ・車線の両脇の青い帯・開いた遮断棒です（[料金所](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#料金所)）。
- 新交通の T 字と十字が、鉄道の分岐のように斜めにつながる形になりました。信号機は、軌道の中央でなく、進む向きの左の脇に立ちます（[新交通](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#新交通高架の-1-マス複線)）。
- 誘導線付きのエプロンを斜めに引いた所の黄色の線が、まっすぐの斜めになりました。線の分かれ目も斜めにつながります（[斜めの誘導路](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#斜めの誘導路)）。
- 横へ 1 マスだけずれる短い斜めの誘導路で、画面で縦に見える路肩の端の小さな段を直しました。
- 道路と線路の橋の登り口の側面に見えた青い点を消しました。
- 線路の高架の、斜めと直線の折れる角の黒い点を直しました。
- 田んぼ・畑・茶畑の縁に出ていた草の点線を消しました。秋のはさ掛けの足元の刈り株は、細く淡くしました。
- 歩道の街灯と中央分離帯の街灯の柱が、縮小した画面（1/2）で根元から離れて見えたのを直しました。 <!-- v1.23-2250.1 -->

## 動作確認

- **OTRP v64_3_1 と v65**（pak128）: AMI の物をすべて敷けることを確かめました。v1.22 と v1.21 の保存データを開いて、置いた物の数が変わらないことも、v1.23 の仕上げの途中の版で確かめました。
- **本家 125.0.1**（pak128）: 起動することだけを確かめました。
- **OTRP v64・v64_3・v63.3**: 確かめていません。
- ヘリポートが滑走路の無い 1 マスで離着陸できるのは、OTRP v65 からです（それより前の版と本家では、ヘリポートは見た目の違う駐機場です）。

## 既知の制限

- **電化した道路・線路に重ねる物**: 壁・ガードレール・落石防護柵・道路の電柱・スノーポール・すずらん灯・商店街の門・仮囲いなどを、pak128 の架線やトロリーバスの架線の上に引くと、架線が置き換わって電化が消えます。引いてしまったら、重ねた物を撤去してから架線を引き直してください（[敷き方](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md#線路道路の壁と架線)）。
- **空港の路肩**: 地図を回すと崩れます。元の向きに戻すと直ります。回した向きで使うときは、路肩を敷くツール（OTRP v64 以降）で大型の誘導路と大型の滑走路のマスを 1 回ずつクリックして敷き直します。ツールが使えない版では手で敷き直します。
- **海岸の角（砂浜）**:
  - OTRP v64_3 以前と本家では、AMI を外して保存データを読むと、置いた角が別の地面の置物に化けることがあります。外す前にブルドーザーで消してください。
  - OTRP v64_3_1 以前と本家では、名前順で後ろの地面の置物を持つアドオンも入れていると、新しい地図を作る・広げるときに、角が勝手に生えることがあります。v65 からは起きません。
- **急坂の滑り止め舗装**: 高架の上には敷けません。
- **OTRP v65 の「斜めの併設を許可」**（道具の窓。はじめは入っていません）: 入れたまま、曲がりの形の路面表示・滑り止め舗装・道路の上の路面軌道の上に Ctrl を押して敷くと、置き換わらず 2 枚重なります。重なった所は、重ねた物が無くなるまで撤去の道具で撤去し、チェックを外してから、隣のマスから引いて敷き直してください。
- **運河の石の橋と桁橋**: 長い船は、通る間だけ橋の上に重なって見えます。石段の路地の橋では、歩く人が橋の脇の水面の上を通って見えます。

ほかの制限は[既知の見た目と制限](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/v1-known-limitations.md)にあります。導入と道具の場所は zip の `ami_readme.txt`、敷き方は[敷き方の頁](https://github.com/128na/simutrans-addon-dev/blob/ami-v1.23/addons/ami/docs/player-guide.md)にあります。敷き方の頁で「v1.23 から」と書いた所は、v1.22 までの版にはありません。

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
