# sample_capture.sh と sample_parallel.sh が読む、撮る区画の一覧。SPOTS を渡すとそれだけ撮る
# 撮影の中心の y は、敷く区画の中心の y に +4 する（例: 盛土の斜め D は y 0〜5 の区画で中心 3 なので D:58:7）
# 名前:区画の原点からの x:y（sample.nut の区画）
#   H0〜H7 は分岐の自動選択の 8 通り（nse2・nse1・nsw2・nsw1・new2・new1・sew2・sew1 の順。sample.nut の AUTO）
#   S・B・C・F は基盤の版の single・back・center・front の区画（AFC・B・DE と、分岐 H0）。W1〜W3 は区画 W（y=150〜）
WALLED_SPOTS=""
for v in S:30 B:60 C:90 F:120; do
  IFS=: read n dy <<< "$v"
  WALLED_SPOTS="\
$WALLED_SPOTS \
${n}_AFC:8:$((2 + dy)) \
${n}_B:3:$((7 + dy)) \
${n}_DE:14:$((7 + dy)) \
${n}_H0:3:$((22 + dy))"
done
# 架線つきの壁（sample.nut の CATENARY）: SE・BE・CE・FE は single・back・center・front の区画（y=180〜）、WE1〜WE3 は区画 WE（y=300〜）
for v in SE:180 BE:210 CE:240 FE:270; do
  IFS=: read n dy <<< "$v"
  WALLED_SPOTS="\
$WALLED_SPOTS \
${n}_AFC:8:$((2 + dy)) \
${n}_B:3:$((7 + dy)) \
${n}_DE:14:$((7 + dy)) \
${n}_H0:3:$((22 + dy))"
done
# 高架（sample.nut の ELEVATED。地上の区画の東 80）: VS・VB・VC・VF は single・back・center・front の区画（y=0〜）、
# WV1〜WV3 は区画 WV（y=120〜）、WVE1〜WVE3 は区画 WVE（y=150〜）、VSE は架線つきの壁の single（y=180〜）、J はつなぎ目（y=210〜）
for v in VS:0 VB:30 VC:60 VF:90 VSE:180; do
  IFS=: read n dy <<< "$v"
  WALLED_SPOTS="\
$WALLED_SPOTS \
${n}_AFC:88:$((2 + dy)) \
${n}_B:83:$((7 + dy)) \
${n}_DE:94:$((7 + dy)) \
${n}_IH:85:$((18 + dy))"
done
# 門型の橋脚（sample.nut の lay_gate。地上の区画の東 160）: G_* は高架の single の区画、GWV1〜GWV3 は区画 WV の並び（y=30〜）、
# GR1〜GR3 は道路の区画 R（y=63〜）
WALLED_SPOTS="\
$WALLED_SPOTS \
G_AFC:168:2 \
G_B:163:7 \
G_DE:174:7 \
G_IH:165:18 \
GWV1:166:35 \
GWV2a:179:33 \
GWV2b:179:43 \
GWV3:162:43 \
GR1:166:68 \
GR2:177:65 \
GR3:188:65"
WALLED_SPOTS="\
$WALLED_SPOTS \
WV1:86:125 \
WV2a:99:123 \
WV2b:99:133 \
WV3:82:133 \
WVE1:86:155 \
WVE2a:99:153 \
WVE2b:99:163 \
WVE3:82:163 \
J:88:214"
# 橋とトンネル（sample.nut の lay_bt。原点は地上の区画から東 160・南 130）: BT_B1 は平地から立ち上がる橋（東西）、BT_B1ns は南北、
# BT_B2 は坂から始まる橋（東西の 1 段・2 段）、BT_B2ns は南北、BT_B4 は高架と橋のつなぎ目、
# BT_T1・BT_T1ns は壁だけのトンネル、BT_T2・BT_T2ns は架線つき、BT_T3 は複線
BT_SPOTS="\
BT_B1:167:131 \
BT_B1ns:179:137 \
BT_B2:164:151 \
BT_B2ns:186:150 \
BT_B4:168:168 \
BT_T1:164:174 \
BT_T1ns:182:172 \
BT_T2:164:180 \
BT_T2ns:187:178 \
BT_T3:164:186"
# 道路の見本（ingame/road_sample.nut。NUT に渡すと、SPOTS を渡さなければこちらを撮る）: 種類ごとに 30 ずつ南（LO 生活道路・GE 一般道路・TR 幹線道路・EX 高速道路）。
#   AFC・B・DE・G1・G2 は線路と同じ区画、HV・HH は分岐の自動選択（2 本を並べた渡り口。南北・東西）、K は pak128 標準の道路とのつなぎ目、L は隣り合う十字、
#   I0〜I4 は分岐の絵の固定（nse・new・nsw・sew・nsew の 1・2）
ROAD_SPOTS=""
for v in LO:0 GE:30 TR:60 EX:90; do
  IFS=: read n dy <<< "$v"
  ROAD_SPOTS="\
$ROAD_SPOTS \
${n}_AFC:8:$((2 + dy)) \
${n}_B:3:$((7 + dy)) \
${n}_DE:14:$((7 + dy)) \
${n}_G1:25:$((3 + dy)) \
${n}_G2:25:$((15 + dy))"
  ROAD_SPOTS="\
$ROAD_SPOTS \
${n}_HV:34:$((4 + dy)) \
${n}_HH:38:$((12 + dy)) \
${n}_K:52:$((3 + dy)) \
${n}_L:50:$((15 + dy)) \
${n}_M:61:$((14 + dy)) \
${n}_M2:61:$((22 + dy))"
  for j in 0 1 2 3 4; do ROAD_SPOTS="$ROAD_SPOTS ${n}_I$j:$((5 + 12 * j)):$((23 + dy))"; done
done
# 道路のカーブの見本（ingame/curve_sample.nut。#259）: 種類ごとに 30 ずつ南（LO 生活道路・GE 一般道路）。R1 は 1 本の輪、R2 は 2 本並べた輪（4 車線の直角の曲がり）、S は坂の隣のカーブ、D は斜めとの継ぎ目、T は T字の隣のカーブ
CURVE_SPOTS=""
for v in LO:0 GE:30; do
  IFS=: read n dy <<< "$v"
  CURVE_SPOTS="\
$CURVE_SPOTS \
${n}_R1:4:$((4 + dy)) \
${n}_R2:16:$((4 + dy)) \
${n}_S:4:$((12 + dy)) \
${n}_D:14:$((15 + dy)) \
${n}_T:25:$((15 + dy))"
done
# 交差点の組み合わせ（ingame/road_junction_sample.nut）: 種類ごとに 22 ずつ南。名前は「南北の車線数x東西の車線数」（道路 1 本が 2 車線）
JUNCTION_SPOTS=""
for v in LO:0 GE:22 TR:44 EX:66; do
  IFS=: read n dy <<< "$v"
  k=0
  for cb in 2:1 1:2 3:1 1:3 2:2 2:3 3:2 3:3; do
    IFS=: read a b <<< "$cb"
    JUNCTION_SPOTS="$JUNCTION_SPOTS ${n}_$((2 * a))x$((2 * b)):$((12 * k + 3 + a / 2)):$((4 + b / 2 + dy))"
    k=$((k + 1))
  done
  # T字の組み合わせ（road_junction_sample.nut の TEES。x=96 から 12 ずつ）
  JUNCTION_SPOTS="\
$JUNCTION_SPOTS \
${n}_T4x2:100:$((4 + dy)) \
${n}_T4x4:112:$((5 + dy))"
done
# 道路の構造物の見本（ingame/road_struct_sample.nut）: 種類ごとに 30 ずつ南（LO・GE・EX）。
#   WA_* は地上の壁（AFC・B・DE・G1・G2）、WP・WP3・WP2 は地上の複線（基盤の版）、V_* は高架（AFC・B・DE と隣り合う十字 L）、VP1〜VP3 は高架の複線、
#   B1・B1ns・B2・B4 は橋、T1・T1ns・T3 はトンネル、P1〜P3 は橋脚のつながり（pak128 の道路・AMI の道路・線路）、
#   IB0〜IB4・IV0〜IV4 は分岐の絵の固定（基盤の版 single・高架 single。nse・new・nsw・sew・nsew の 1 と 2 を 1 画面に 2 つずつ）
STRUCT_SPOTS=""
for v in LO:0 GE:30 TR:60 EX:90; do
  IFS=: read n dy <<< "$v"
  STRUCT_SPOTS="\
$STRUCT_SPOTS \
${n}_WA_AFC:8:$((2 + dy)) \
${n}_WA_B:3:$((7 + dy)) \
${n}_WA_DE:14:$((7 + dy)) \
${n}_WA_G1:25:$((3 + dy)) \
${n}_WA_G2:25:$((15 + dy))"
  # 複線（WP*・VP*）と T3 は、基盤・高架が single だけの生活道路・一般道路（LO・GE。#260）では敷かない
  case $n in TR | EX) STRUCT_SPOTS="\
$STRUCT_SPOTS \
${n}_WP:38:$((5 + dy)) \
${n}_WP3:34:$((13 + dy)) \
${n}_WP2:40:$((15 + dy)) \
${n}_VP1:96:$((5 + dy)) \
${n}_VP2:109:$((3 + dy)) \
${n}_VP3:92:$((13 + dy)) \
${n}_T3:153:$((24 + dy))" ;; esac
  STRUCT_SPOTS="\
$STRUCT_SPOTS \
${n}_V_AFC:58:$((2 + dy)) \
${n}_V_B:53:$((7 + dy)) \
${n}_V_DE:64:$((7 + dy)) \
${n}_V_L:72:$((4 + dy))"
  STRUCT_SPOTS="\
$STRUCT_SPOTS \
${n}_B1:132:$((1 + dy)) \
${n}_B1ns:144:$((7 + dy)) \
${n}_B2:129:$((19 + dy))"
  STRUCT_SPOTS="\
$STRUCT_SPOTS \
${n}_B4:133:$((24 + dy)) \
${n}_T1:153:$((19 + dy)) \
${n}_T1ns:162:$((5 + dy)) \
${n}_P1:170:$((5 + dy)) \
${n}_P2:181:$((2 + dy)) \
${n}_P3:190:$((5 + dy))"
  for j in 0 1 2 3 4; do STRUCT_SPOTS="\
$STRUCT_SPOTS \
${n}_IB$j:$((53 + 12 * j)):$((20 + dy)) \
${n}_IV$j:$((53 + 12 * j)):$((25 + dy))"; done
done
# 路面軌道の見本（ingame/tram_sample.nut）: 下敷きごとに 30 ずつ南（GR 土の上・LO 生活道路・GE 一般道路・EX 高速道路・ST pak128 標準の Road_050）。
#   区画は sample.nut と同じ（AFC・B・DE・G1・G2・I・H0〜H7）。H0〜H7 は土の上と一般道路の上だけ撮る。P は橋脚とのつながり（土の上だけ）
TRAM_SPOTS="GR_P:42:0"
for v in GR:0 LO:30 GE:60 EX:90 ST:120; do
  IFS=: read n dy <<< "$v"
  TRAM_SPOTS="\
$TRAM_SPOTS \
${n}_AFC:8:$((2 + dy)) \
${n}_B:3:$((7 + dy)) \
${n}_DE:14:$((7 + dy)) \
${n}_G1:25:$((3 + dy)) \
${n}_G2:25:$((15 + dy)) \
${n}_I:5:$((14 + dy))"
  case $n in GR | GE) for j in 0 1 2 3 4 5 6 7; do TRAM_SPOTS="$TRAM_SPOTS ${n}_H$j:$((3 + 8 * j)):$((22 + dy))"; done ;; esac
done
# 歩道の見本（ingame/sidewalk_sample.nut。区画の原点は温暖側・降雪側の原点の 4 南）: 道路の種類ごとに 14 ずつ南（LO 生活道路・GE 一般道路・
#   EX 高速道路・ST pak128 標準の Road_050）。R は交差点の四隅、Q は広場と 1 タイル、S は坂、T は急坂、D は斜めの道路、X は道路・運河の横切り
SIDEWALK_SPOTS=""
for v in LO:0 GE:14 EX:28 ST:42; do
  IFS=: read n dy <<< "$v"
  SIDEWALK_SPOTS="\
$SIDEWALK_SPOTS \
${n}_R:6:$((6 + dy)) \
${n}_Q:16:$((5 + dy)) \
${n}_S:22:$((7 + dy)) \
${n}_T:27:$((7 + dy)) \
${n}_D:34:$((7 + dy)) \
${n}_X:44:$((6 + dy))"
done
# 歩道まわりの物のラウンドの見本（#874。どれも原点が 1 つなので SEASONS の原点ごとに敷く。名前の末尾は SUFFIX で引く。区画は nut の冒頭の表のとおり）
# 街路樹（ingame/tree_sample.nut）: T<k>_NS は k 番目の種類の南北の道（道路 x = 2 + 16k・y 12〜22 の中ほど）、T<k>_EW は東西の道（道路 y = 32 + 16k・x 12〜22 の中ほど）。
#   k = 0 現状の生け垣・1 ginkgo・2 sweetgum・3 dogwood・4〜6 は同じ 3 種を生け垣の上に立てた版（_hedge）。直線だけで、L 字・T 字・坂・高架の区画は無い
TREE_SPOTS=""
for k in 0 1 2 3 4 5 6; do TREE_SPOTS="\
$TREE_SPOTS \
T${k}_NS:$((2 + 16 * k)):17 \
T${k}_EW:17:$((32 + 16 * k))"; done
# 生け垣（ingame/hedge_sample.nut）: H1 直線・H2 L 字・H4a H4b 坂（1 段・2 段）・H5 T 字・HE 高架
HEDGE_SPOTS="\
H1:2:17 \
H2:13:13 \
H4a:26:15 \
H4b:32:15 \
H5:41:13 \
HE:5:28"
# 電柱（ingame/pole_sample.nut）: A 東西・B 南北・CL L 字・CT T 字・CX 十字・D1 D2 坂（1 段・2 段）・E 高架・F 架線の柱と比べる線路の脇
POLE_SPOTS="\
A:9:2 \
B:22:6 \
CL:33:2 \
CT:41:2 \
CX:51:3 \
D1:60:4 \
D2:66:4 \
E:7:10 \
F:9:15"
# 歩道の種類・高架の歩道・柵（ingame/sidewalk_struct.nut）: P0〜P3 舗装の種類（ami_sidewalk・_asphalt・_brick・_tile）、F1 直線・F2 L 字・F3 広場・F4a F4b 坂・F5 T 字、
#   E1 高架・E2 地上の道路を横切る高架の歩道・E3 高架の L 字（橋脚つき）
SWSTRUCT_SPOTS=""
for k in 0 1 2 3; do SWSTRUCT_SPOTS="$SWSTRUCT_SPOTS P${k}:$((4 + 12 * k)):4"; done
SWSTRUCT_SPOTS="\
$SWSTRUCT_SPOTS \
F1:2:17 \
F2:13:13 \
F3:19:13 \
F4a:26:15 \
F4b:32:15 \
F5:41:13 \
E1:5:28 \
E2:16:29 \
E3:29:29"
# 歩道の 2 段の坂から高架の歩道へつなぐ所（ingame/sidewalk_slope_elev.nut。#799）: A 柵なし・B 柵つき
SWSLOPE_SPOTS="\
A:2:9 \
B:8:9"
# 空港の見本（ingame/airport_sample.nut。#689。原点が 1 つなので SEASONS の原点ごとに敷く）: 曲がり 4 向き（NE・ES・SW・WN）。区画は 12x12、曲がりの升は区画の (6,6)
AIRPORT_SPOTS="\
NE:6:6 \
ES:18:6 \
SW:30:6 \
WN:42:6"
# 空港のエプロンの見本（ingame/airport_apron_sample.nut。#829。原点が 1 つなので SEASONS の原点ごとに敷く）: AP エプロン・AL 誘導線付きのエプロン。区画は 12x12、駐機場の真ん中は区画の (6,6)
APRON_SPOTS="\
AP:6:6 \
AL:18:6"
# 空港の滑走路の見本（ingame/airport_runway_sample.nut。#830。原点が 1 つなので SEASONS の原点ごとに敷く）: EW 東西の滑走路・NS 南北の滑走路。区画は 12x12、滑走路の真ん中は東西が区画の (6,5)、南北が次の区画の (5,5) = 全体で x 17
RUNWAY_SPOTS="\
EW:6:5 \
NS:17:5"
# 空港の滑走路の端の建物の見本（ingame/airport_runway_end_sample.nut。#831。原点が 1 つなので SEASONS の原点ごとに敷く）: S・E・N・W は滑走路が南・東・北・西の向き。区画は 13x13、真ん中は区画の (6,6)
RUNWAY_END_SPOTS="\
S:6:4 \
E:17:6 \
N:32:8 \
W:47:6"
# 大型の駐機場と 3×3 の格納庫の見本（ingame/airport_large_sample.nut。#1046。原点が 1 つなので SEASONS の原点ごとに敷く）: S・E・N・W は格納庫の口と駐機場の入口の向き。
#   区画は 16x16 を 17 升おき。撮る場所は格納庫と駐機場の間（向き 0 の区画の (6,4) を回した所）
AIRPORT_LARGE_SPOTS="\
S:6:4 \
E:21:9 \
N:43:11 \
W:62:6"
# 料金所の見本（ingame/tollgate_sample.nut。#690。原点が 1 つなので SEASONS の原点ごとに敷く）: G 一般道路・E 高速道路の南北（NS）・東西（EW）の版 0〜3、W 横に 3 つ並べた組、R 逆向き（#1500）
TOLLGATE_SPOTS="\
GNS0:0:6 \
GNS1:6:6 \
GNS2:12:6 \
GNS3:18:6 \
GEW0:6:16 \
GEW1:6:22 \
GEW2:6:28 \
GEW3:6:34 \
ENS0:32:6 \
ENS1:38:6 \
ENS2:44:6 \
ENS3:50:6 \
EEW0:38:16 \
EEW1:38:22 \
EEW2:38:28 \
EEW3:38:34 \
WGNS:61:6 \
WENS:69:6 \
WGEW:66:21 \
WEEW:66:29 \
RNSs:0:46 \
RNSe:6:46 \
RPNS:12:46 \
RWNS:19:46 \
REWs:32:40 \
REWe:32:46 \
RPEW:32:52 \
RWEW:50:41"
# 盛土の見本（ingame/embankment_sample.nut。区画の原点は温暖側・降雪側の原点の 4 南）: A 線路の高架（東西）、B 線路の高架（南北）、R 道路の高架、
#   M 台の輪、P 窪みの輪、S 坂、T 急坂、D 斜め（北西-南東）、E 斜め（北東-南西）、X 橋脚と同じタイル、Y1・Y2 角を四角錐にした版の台の輪・窪みの輪（#853）
EMBANKMENT_SPOTS="\
A:8:8 \
B:20:9 \
R:8:14 \
M:28:7 \
P:36:7 \
S:45:8 \
T:51:8 \
D:58:7 \
E:66:7 \
X:37:13 \
Y1:28:47 \
Y2:36:47 \
C00:72:13 \
C01:72:21 \
C10:82:13 \
C11:82:21 \
C20:92:13 \
C21:92:21 \
C30:102:13 \
C31:102:21 \
N00:72:29 \
N01:72:37 \
N10:82:29 \
N11:82:37 \
N20:92:29 \
N21:92:37 \
N30:102:29 \
N31:102:37"
# 上の C は閉じた斜め用の版 ami_embankment_*_closed（#800）。C<k><o>: k は 0 front/front・1 back/back・2 A=front B=back・3 A=back B=front、o は 0 が西南と北東・1 が西北と東南
# 盛土を路面軌道の道路・跨座式モノレールに重ねる見本（ingame/embankment_tram_sample.nut。#565。区画の原点は原点の 4 南）: Q 直線（上が盛土つき、下が無し）、W 斜め、M 跨座式モノレール
# 盛土を段に重ねた見本（ingame/embankment_stack_sample.nut。#804。原点が 1 つなので SEASONS の原点ごとに敷く）: K3 輪の 3 段重ね（中から見る）、K3s 3 段重ねの前（南東）側の法面、K2 2 段重ね
EMBANKMENT_STACK_SPOTS="\
K3:5:5 \
K3s:5:9 \
K2:18:4"
EMBANKMENT_TRAM_SPOTS="\
Q:7:8 \
W:22:8 \
M:9:16"
# 盛土と AMI のモノレールの高架の重なり（ingame/embankment_mono_sample.nut。#617。区画の原点は原点の 4 南）: A 同じタイル（跨座式→盛土）、B 同じタイル（盛土→跨座式）、C 一直線につなぐ、D 直交、E 懸垂式、F 撤去は A・B の中
EMBANKMENT_MONO_SPOTS="\
A:5:6 \
B:5:10 \
C:7:14 \
D:5:18 \
E:5:22"
# 中央分離帯の見本（ingame/divider_sample.nut。道路 2 種を 16 ずつ南へ。TR 幹線道路・EX 高速道路。一般道路は基盤・高架が single だけなので敷かない。#260）: P2 東西の 4 車線と十字、PN 南北の坂、
#   P0 壁の無い 4 車線、P3 6 車線、PE 高架、R 4 車線の輪（カーブ）、PD 近い斜め
DIVIDER_SPOTS=""
for v in TR:0 EX:16; do
  IFS=: read n dy <<< "$v"
  DIVIDER_SPOTS="\
$DIVIDER_SPOTS \
${n}_P2:5:$((1 + dy)) \
${n}_PN:13:$((4 + dy)) \
${n}_P0:5:$((5 + dy)) \
${n}_P3:5:$((9 + dy)) \
${n}_PE:23:$((1 + dy)) \
${n}_R:22:$((7 + dy)) \
${n}_PD:35:$((3 + dy)) \
${n}_R0NE:50:$((5 + dy)) \
${n}_R0NW:44:$((6 + dy)) \
${n}_R0SW:42:$((10 + dy)) \
${n}_R0SE:50:$((10 + dy))"
done
# 路面表示の見本（ingame/marking_sample.nut。#187）: X4 4 車線どうしの十字、X4S スクランブル、X42 4 車線 × 2 車線、X2 2 車線の十字、T2 2 車線の T字路（枝が南）、T2N・T2E・T2W 枝が北・東・西の T字路（#681）、TA・TB・TC 4 車線の T字路（#687）
MARKING_SPOTS="\
X4:9:9 \
X4S:31:9 \
X42:53:8 \
X2:5:27 \
T2:19:27 \
T2N:33:27 \
T2E:47:27 \
T2W:61:27 \
TA:8:42 \
TB:29:43 \
TC:48:42"
# 左折バイパスの見本（ingame/left_turn_diag_sample.nut。#851）: A 南西が k=2・北東が k=1（北西・南東はバイパスなし）、B 4 隅とも k=1、C 4 隅とも k=2（中心）
LEFT_TURN_DIAG_SPOTS="\
A:9:9 \
B:49:9 \
C:89:9"
# 6 車線の十字の左折バイパスの見本（ingame/left_turn_diag6_sample.nut。#1090）: H1・H2 6 車線が東西の 6x4（4 隅 k=1・k=2）、V1・V2 6 車線が南北の 6x4、
#   M 6 車線が東西で南西 k=2・北東 k=1（北西・南東はバイパスなし）、W1・W2 6 車線どうし（4 隅 k=1・k=2）。どれも区画の中心
LEFT_TURN_DIAG6_SPOTS="\
H1:9:9 \
H2:33:9 \
V1:57:9 \
V2:81:9 \
M:9:33 \
W1:33:33 \
W2:57:33"
# 6 車線の路面表示の見本（ingame/marking6_sample.nut。#189）: X6 6 車線どうしの十字（中心 (9,9)）、W6 西の腕、S6 南の腕、N6 北の腕、E6 東の腕
MARKING6_SPOTS="\
X6:9:9 \
W6:5:9 \
S6:9:14 \
N6:9:4 \
E6:14:9 \
L6:2:9 \
L6N:9:2"
# 6 車線の T 字路の見本（ingame/marking6t_sample.nut。#687）: TD 6 車線どうし、TE 通りが 6 車線・枝が 4 車線、TF 通りが 4 車線・枝が 6 車線。末尾の数字は向き（90 度ずつ）
MARKING6T_SPOTS="\
TD0:9:9 \
TE0:33:9 \
TF0:57:9 \
TG0:81:9 \
TD1:9:33 \
TE1:33:33 \
TF1:57:33 \
TG1:81:33 \
TD2:9:57 \
TE2:33:57 \
TF2:57:57 \
TG2:81:57 \
TD3:9:81 \
TE3:33:81 \
TF3:57:81 \
TG3:81:81"
# 路面表示の曲がりと斜めの見本（ingame/marking_curve_sample.nut。#564）: L4 4 車線の輪、L6_NE・L6_SE・L6_SW・L6_NW 6 車線の輪の四隅、
#   P0〜P4 色の舗装・縞・黄線の輪（赤・青・緑・赤の縞・黄線）、D4 4 車線の斜め、D6 6 車線の斜め、DP 赤・縞・黄線の斜め
MARKING_CURVE_SPOTS="\
L4:2:2 \
L6_NE:19:2 \
L6_SE:19:11 \
L6_SW:9:11 \
L6_NW:9:2 \
P0:1:17 \
P1:8:17 \
P2:15:17 \
P3:22:17 \
P4:29:17 \
D4:3:25 \
D6:13:25 \
DP:27:26 \
C4SE:5:46 \
C6SE:15:46 \
CSSE:25:46 \
C4NE:5:56 \
C6NE:15:56 \
CSNE:25:56"
# 路面の色と黄色の中央線の見本（ingame/color_marking_sample.nut。#313）: PE 東西の 5 本、PN 南北の 5 本、PY・PNY 黄線の辺り（東西・南北）、PX 赤の十字、PT 青の T字
#   PI・PI2 は iss の同じ物と並べた所（#331。左が AMI、右が iss。PI は赤・青・緑、PI2 は緑・赤の縞・黄線）
COLOR_MARKING_SPOTS="\
PE:6:8 \
PN:22:7 \
PY:6:13 \
PNY:27:8 \
PX:40:5 \
PT:55:6 \
PI:70:5 \
PI2:70:12"
# 操車場の見本（ingame/yard_sample.nut）: Y1 南北の 1・3 タイル、YP 乗客の駅の隣、YE 東西の 1・3 タイル、YG 並べた留置線、
#   YW 壁つきの基盤の版、YT 列車を止めた操車場、YX 斜め・坂・高架に建てる試し
YARD_SPOTS="\
Y1:2:3 \
YP:6:4 \
YE:3:13 \
YG:11:4 \
YW:15:3 \
YT:19:5 \
YX:30:4"
# プラットホームの見本（ingame/platform_sample.nut。#691。1600x1000 の画面で撮る）: F 平地の南北（1 本・相対式・島式）、FE 平地の東西、
#   D 斜めの縦（DV）と横（DH）、DP 斜めの向かい合わせ（DVp・DHp）、DC 閉じた斜め、S1 一段の坂（南北・東西）、S2 二段の坂、T 列車を止めたホーム
#   DCH 閉じた斜めの横向き（北西の脚の線路に列車を止める）、S1I・S2I 坂の島式
PLATFORM_SPOTS="\
F:4:5 \
F5:12:4 \
FE:5:18 \
D:16:8 \
DP:27:8 \
DC:37:3 \
DCH:35:15 \
S1:46:9 \
S2:60:9 \
S1I:86:9 \
S2I:100:9 \
T:75:5"
# 駅の上屋・駅舎・跨線橋の見本（ingame/station_sample.nut。#1330。1600x1000 の画面で撮る）: 区画は nut の冒頭の表のとおり
STATION_SPOTS="\
A1:7:6 \
A2:19:4 \
B:28:8 \
C:7:10"
# 路面電車の低床ホームの見本（ingame/tram_platform_sample.nut。#1092）: 区画は nut の冒頭の表のとおり
TRAM_PLATFORM_SPOTS="\
L1:5:3 \
L2:16:3 \
L3:27:3 \
R:36:6 \
D:44:4 \
V1:55:7 \
V2:61:7 \
E:68:5 \
S1:75:6 \
S2:85:6 \
S1E:77:16 \
S2E:87:16"
# 転車台・遷車台の見本（ingame/turntable_sample.nut。#314）: TT 転車台（東西・南北の線路の行き止まりの間と単独）、VN 南北の遷車台、
#   VE 東西の遷車台、VX 十字・T 字（VX2 はカーブ）、VC 線路を横切らせた試し（踏切になる）
#   TIT・TIV は iss と並べた所（#331。転車台は北が AMI・南が iss、遷車台は西が AMI・東が iss）
TURNTABLE_SPOTS="\
TT:6:2 \
VN:17:3 \
VE:4:11 \
VX:32:4 \
VX2:46:3 \
VC:56:3 \
TIT:66:4 \
TIV:72:3"
# 景観の補助の見本（ingame/scenic_sample.nut。#372）: ラウンドアバウト・盛土の建物・坂の脇の部品（#1139）・駅前ロータリー（RT。#1181）
SCENIC_SPOTS="\
RA:6:6 \
RC:6:30 \
RC4:20:30 \
RC2:34:30 \
MB:40:8 \
EW:45:8 \
RT:47:36 \
SF:60:8 \
SE:72:8 \
SC:84:8 \
LF:60:24 \
LC:72:24 \
SI:84:24"
# 狭軌・リニア・跨座式モノレール・斜張橋の見本の一覧は、narrow.sh・maglev.sh・monorail.sh・stayed.sh の CAPTURE=1（waytype_sample.sh）も同じ物を読む
# 斜張橋に見せる way の見本（ingame/stayed.nut。#382）: 線路・道路の高架の東西と南北
STAYED_SPOTS="\
rail_ew:7:4 \
road_ew:7:14 \
rail_ns:30:7 \
road_ns:40:7"
# 狭軌の見本（ingame/narrow.nut。#370）: 30（wood）・60（ballast）の輪・斜め・坂、60 のトンネル、30・60・在来線の比べ
NARROW_SPOTS="\
wood_loop:7:5 \
wood_diag:20:5 \
wood_slope:30:4 \
ballast_loop:7:19 \
ballast_diag:20:19 \
ballast_slope:30:18 \
tunnel:42:18 \
compare:9:11"
# リニアの見本（ingame/maglev.nut。#371）: 3 種の地上（輪・斜め）、複線、center、トンネル、高架の版
MAGLEV_SPOTS="\
guideway:8:5 \
guideway_diag:21:5 \
beam:8:17 \
beam_diag:21:17 \
tube:8:29 \
tube_diag:21:29 \
pair:9:40 \
pair_elev:27:40 \
tube_pair:45:40 \
center:9:46 \
guideway_slope:31:8 \
guideway_slope_n:36:3 \
beam_slope:31:20 \
beam_slope_n:36:15 \
tube_slope:31:32 \
tube_slope_n:36:27 \
tunnel:4:51 \
elev_single:49:3 \
elev_single_r:63:3 \
elev_back:49:13 \
elev_center:49:23 \
elev_front:49:33 \
elev_front_r:63:33 \
beam_elev_front:89:3 \
beam_elev_center:89:13 \
beam_elev_back:89:23 \
beam_elev_r:103:3 \
tube_elev_single:129:3 \
tube_elev_back:129:13 \
tube_elev_center:129:23 \
tube_elev_front:129:33 \
tube_elev_r:143:3"
# 斜めの継ぎ目とカーブの隣（J・JU 区画。#428）。継ぎ目は a が始め、b が終わり
for _j in ":60" "tube_:74"; do
  _p=${_j%:*}; _y=${_j#*:}
  for _s in v1a:3:1 \
    v1b:7:3 \
    v2a:13:3 \
    v2b:15:7 \
    h1a:21:5 \
    h1b:25:4 \
    h2a:30:6 \
    h2b:33:2 \
    end_w:37:6 \
    end_e:44:6 \
    tee_a:52:4 \
    tee_b:61:4 \
    slope_ns:68:3 \
    slope_ew:77:4; do
    IFS=: read -r _n _x _dy <<< "$_s"
    MAGLEV_SPOTS="$MAGLEV_SPOTS ${_p}j_$_n:$_x:$((_y + _dy))"
  done
done
# 跨座式モノレールの見本（ingame/monorail.nut。#113）: 地上の輪と斜め、高架の 3 版、複線、トンネル
MONORAIL_SPOTS="\
ground:8:5 \
ground_diag:21:5 \
elev_front:9:16 \
elev_front_r:23:16 \
elev_center:9:26 \
elev_center_r:23:26 \
elev_back:9:36 \
elev_back_r:23:36 \
pair:8:46 \
tunnel:4:52"
# 懸垂式モノレールの見本（ingame/suspended_sample.nut。#116）: G・E は地上・高架の版（0〜2 = front・center・back）の直線・L 字と T字・斜め、
#   P 複線、S 坂、V 車両の輪、W 跨座式用の電化
SUSPENDED_SPOTS=""
for i in 0 1 2; do
  for v in G:0 E:36; do
    IFS=: read n dy <<< "$v"; y=$((12 * i + dy + 3))
    SUSPENDED_SPOTS="\
$SUSPENDED_SPOTS \
${n}${i}_ew:8:$y \
${n}${i}_LT:18:$y \
${n}${i}_diag:27:$y"
  done
done
SUSPENDED_SPOTS="\
$SUSPENDED_SPOTS \
P:6:75 \
S:4:84 \
V:8:95 \
W_ew:8:105 \
W_LT:18:105 \
W_diag:27:105 \
W_elev:8:111"
# 踏切の見本（ingame/crossing_sample.nut。#111・#492）: 線路 × 道路の組（TRACKS の数 × ROADS の数 = N 組。k = 道路 × 線路の数 + 線路）を、
#   H 線（x = 10 + 6k, y = 2）と V 線（x = 4, y = 22 + 6k）に敷く。H${k}・V${k} がその k 番目の踏切。撮れるのは開いた絵だけ（閉じた絵は ingame/crossing_sample.sh）。
#   N は nut の 1 行で書いた配列を数える（crossing_sample.sh の count と同じ）。原点は温暖側 (20,24)・降雪側 (532,24)（下の case で SEASONS の既定にする）
_cross_nut="$(dirname "${BASH_SOURCE[0]}")/crossing_sample.nut"; [ -f "$_cross_nut" ] || _cross_nut=crossing_sample.nut  # source でなく評価で読むとき（check_crossing_sample.py）は ingame/ で流す
[ -f "$_cross_nut" ] || { echo "sample_spots.sh: crossing_sample.nut が見つからない（ingame/ で流す）" >&2; exit 1; }
_cross_count() { grep "^local $1 = " "$_cross_nut" | grep -o '"[^"]*"' | wc -l; }
CROSSING_SPOTS=""
for ((k = 0; k < $(_cross_count TRACKS) * $(_cross_count ROADS); k++)); do
  CROSSING_SPOTS="\
$CROSSING_SPOTS \
H$k:$((10 + 6 * k)):2 \
V$k:4:$((22 + 6 * k))"
done
# 手前を向くトンネルの口の見本（ingame/tunnel_portal.nut。#651）: <種類>_e は東の口、<種類>_s は南の口。
#   種類と並びは nut の TUNNELS の行から読む（i 番目の区画の原点は東へ (i % 4) * 14、南へ (i / 4) * 14）
_portal_nut="$(dirname "${BASH_SOURCE[0]}")/tunnel_portal.nut"; [ -f "$_portal_nut" ] || _portal_nut=tunnel_portal.nut  # 踏切の nut と同じ理由
TUNNEL_PORTAL_SPOTS=""
_i=0
for _n in $(sed -n 's/^[[:space:]]*\["\([a-z0-9_]*\)", "ami_[a-z0-9_]*_tunnel".*/\1/p' "$_portal_nut" 2> /dev/null); do
  TUNNEL_PORTAL_SPOTS="\
$TUNNEL_PORTAL_SPOTS \
${_n}_e:$(((_i % 4) * 14 + 6)):$(((_i / 4) * 14 + 2)) \
${_n}_s:$(((_i % 4) * 14 + 11)):$(((_i / 4) * 14 + 7))"
  _i=$((_i + 1))
done
case "${NUT:-}" in
  # 読めない行があると撮る場所が区画 1 つずつずれ、一覧が空だと sample.nut の場所を撮るので、数が合わなければ止める
  *tunnel_portal.nut)
    [ "$_i" -gt 0 ] && [ "$_i" = "$(grep -c '^[[:space:]]*\["' "$_portal_nut")" ] || { echo "sample_spots.sh: tunnel_portal.nut の TUNNELS の行を読めない（$_i 個）" >&2; exit 1; }
    SPOTS=${SPOTS:-$TUNNEL_PORTAL_SPOTS}; PER_SEASON=1 ;;
  # 狭軌・リニア・モノレール・斜張橋の見本は原点が 1 つなので、sample_parallel.sh は原点ごとに敷く（PER_SEASON）。懸垂式の原点の y は 24
  *narrow.nut) SPOTS=${SPOTS:-$NARROW_SPOTS}; PER_SEASON=1 ;;
  *maglev.nut) SPOTS=${SPOTS:-$MAGLEV_SPOTS}; PER_SEASON=1 ;;
  *monorail.nut) SPOTS=${SPOTS:-$MONORAIL_SPOTS}; PER_SEASON=1 ;;
  *stayed.nut) SPOTS=${SPOTS:-$STAYED_SPOTS}; PER_SEASON=1 ;;
  *crossing_sample.nut) SPOTS=${SPOTS:-$CROSSING_SPOTS}; SEASONS=${SEASONS:-temperate:20:24 snow:532:24} ;;
  *suspended_sample.nut) SPOTS=${SPOTS:-$SUSPENDED_SPOTS}; PER_SEASON=1; SEASONS=${SEASONS:-temperate:20:24 snow:532:24} ;;
  *scenic_sample.nut) SPOTS=${SPOTS:-$SCENIC_SPOTS} ;;
  # 歩道まわりの物のラウンドの見本（#874）。pole_sample.nut は road_pole_sample.nut にも当たるので、パスの区切りか先頭で止める（road_pole_sample.nut の一覧は無い）
  tree_sample.nut | */tree_sample.nut) SPOTS=${SPOTS:-$TREE_SPOTS} ;;
  hedge_sample.nut | */hedge_sample.nut) SPOTS=${SPOTS:-$HEDGE_SPOTS} ;;
  pole_sample.nut | */pole_sample.nut) SPOTS=${SPOTS:-$POLE_SPOTS} ;;
  sidewalk_struct.nut | */sidewalk_struct.nut) SPOTS=${SPOTS:-$SWSTRUCT_SPOTS} ;;
  sidewalk_slope_elev.nut | */sidewalk_slope_elev.nut) SPOTS=${SPOTS:-$SWSLOPE_SPOTS} ;;
  *embankment_mono_sample.nut) SPOTS=${SPOTS:-$EMBANKMENT_MONO_SPOTS} ;;
  *embankment_tram_sample.nut) SPOTS=${SPOTS:-$EMBANKMENT_TRAM_SPOTS} ;;  # *tram_sample.nut より前に置く（後ろだとそちらに当たる）
  *tram_sample.nut) SPOTS=${SPOTS:-$TRAM_SPOTS} ;;
  *road_sample.nut) SPOTS=${SPOTS:-$ROAD_SPOTS} ;;
  *marking_curve_sample.nut) SPOTS=${SPOTS:-$MARKING_CURVE_SPOTS} ;;  # *curve_sample.nut より前に置く（後ろだとそちらに当たる）
  *curve_sample.nut) SPOTS=${SPOTS:-$CURVE_SPOTS} ;;
  *road_junction_sample.nut) SPOTS=${SPOTS:-$JUNCTION_SPOTS} ;;
  *road_struct_sample.nut) SPOTS=${SPOTS:-$STRUCT_SPOTS} ;;
  *airport_sample.nut) SPOTS=${SPOTS:-$AIRPORT_SPOTS} ;;
  *airport_apron_sample.nut) SPOTS=${SPOTS:-$APRON_SPOTS} ;;
  *airport_runway_sample.nut) SPOTS=${SPOTS:-$RUNWAY_SPOTS} ;;
  *airport_runway_end_sample.nut) SPOTS=${SPOTS:-$RUNWAY_END_SPOTS} ;;
  *airport_large_sample.nut) SPOTS=${SPOTS:-$AIRPORT_LARGE_SPOTS} ;;
  *tollgate_sample.nut) SPOTS=${SPOTS:-$TOLLGATE_SPOTS}; PER_SEASON=1; SEASONS=${SEASONS:-temperate:20:920 snow:532:920} ;;
  *sidewalk_sample.nut) SPOTS=${SPOTS:-$SIDEWALK_SPOTS} ;;
  *embankment_sample.nut) SPOTS=${SPOTS:-$EMBANKMENT_SPOTS} ;;
  *embankment_stack_sample.nut) SPOTS=${SPOTS:-$EMBANKMENT_STACK_SPOTS}; PER_SEASON=1; SEASONS=${SEASONS:-temperate:20:60 snow:532:60} ;;
  *divider_sample.nut|*planter_sample.nut) SPOTS=${SPOTS:-$DIVIDER_SPOTS} ;;
  *color_marking_sample.nut) SPOTS=${SPOTS:-$COLOR_MARKING_SPOTS} ;;  # *marking_sample.nut より前に置く（後ろだとそちらに当たる）
  *marking_sample.nut) SPOTS=${SPOTS:-$MARKING_SPOTS} ;;
  *marking6_sample.nut) SPOTS=${SPOTS:-$MARKING6_SPOTS} ;;
  *marking6t_sample.nut) SPOTS=${SPOTS:-$MARKING6T_SPOTS} ;;
  *left_turn_diag_sample.nut) SPOTS=${SPOTS:-$LEFT_TURN_DIAG_SPOTS} ;;  # 原点が 1 つ（local OX・OY と gz）なので、季節ごとに敷く（#615）
  *left_turn_diag6_sample.nut) SPOTS=${SPOTS:-$LEFT_TURN_DIAG6_SPOTS} ;;  # 同じく原点が 1 つ（#1090）
  *yard_sample.nut) SPOTS=${SPOTS:-$YARD_SPOTS} ;;
  *tram_platform_sample.nut) SPOTS=${SPOTS:-$TRAM_PLATFORM_SPOTS} ;;
  *station_sample.nut) SPOTS=${SPOTS:-$STATION_SPOTS} ;;
  *platform_sample.nut) SPOTS=${SPOTS:-$PLATFORM_SPOTS} ;;
  *turntable_sample.nut) SPOTS=${SPOTS:-$TURNTABLE_SPOTS} ;;
esac
SPOTS=${SPOTS:-"\
AFC:8:2 \
B:3:7 \
DE:14:7 \
G1:25:3 \
G2:25:15 \
I:5:14 \
H0:3:22 \
H1:11:22 \
H2:19:22 \
H3:27:22 \
H4:35:22 \
H5:43:22 \
H6:51:22 \
H7:59:22$WALLED_SPOTS \
W1:6:155 \
W2a:19:153 \
W2b:19:163 \
W3:2:163 \
WE1:6:305 \
WE2a:19:303 \
WE2b:19:313 \
WE3:2:313 \
$BT_SPOTS"}
