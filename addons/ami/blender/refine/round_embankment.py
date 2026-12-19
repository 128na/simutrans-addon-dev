"""精細化のラウンド（#939）の、盛土（法面）の描き分け。blender/refine/round.py が AMI_FAMILY=embankment のときに読む。
round_tunnelwall.py と同じ形（ROUND_SETTINGS と apply）。

対象（round.py の FAMILIES の embankment）: 盛土の way（ami_embankment_front・back と _closed・_pyramid）と盛土の建物
（ami_embankment_building・_corner）。どれも render.py の _emb_skin の材質（sheetlib の lattice_concrete_material）を使うので、
材質を変える案は建物にも同じにかかる。土台は今の本番（render.py の EMBANKMENT_LATTICE・EMBANKMENT_RIB・EMBANKMENT_WEATHER・
EMBANKMENT_GRAIN・EMBANKMENT_JOINT・EMBANKMENT_DIAG_PERIOD・_emb_skin）。

ラウンド 1（2026-12-20）でユーザーが選んだ組（「2 grain / それ以外はお勧めでOK」: 1_slim リブを細く・面取りを強く、2_grain 升の面に細かい粒、
4_joint 縦の面に縦目地、5_band 天端の明るい帯、9_thin 雪のリブを細く濃く。10 建物とのそろえは同じ材質なので自動）を本番に入れた
（render.py の EMBANKMENT_LATTICE・EMBANKMENT_RIB・EMBANKMENT_GRAIN・EMBANKMENT_JOINT と _emb_mat、core の lattice_concrete_material の
引数 face_grain・side_joint。既定は掛けないので、ほかの物の絵は変わらない）。組んだときに粒の Bump を 0.10 → 0.055 にした（1_slim が陰影を 1.8 倍に
するため。記録）。本番で描いたシートは、選んだ組の版（鍵 "1"）のシートとアイコン・カーソルのセルを除いて画素まで同じだった。
5_band（core の引数 cap）は、ゲームで段に重ねた盛土の段の境と内の角に明るい線が出たので、本番から外した（2026-12-20、ユーザー「帯を外してマージ」）。
ラウンド 1 の鍵（案の 1_n3〜9_white、足場の確かめの 0same、選んだ組の "1"）と apply の中身（材質の節点の木に案の葉を足す _post）は、今の本番に重ねると
二重にかかるので外した（#351 と同じ）。試した案・選んだ組の評価・本番に入れた確かめは docs/records/2026-12-20_ami-embankment-refine-round1.md、
外す前の設定と apply は、件名 "ami: add the embankment refine family and draw round 1 cases for six viewpoints (#939)" のコミットのこのファイル
にある（git log --grep で探す。rebase でハッシュが変わるため）。選んだ組の鍵 "1"（案の差分を重ねる _combine と粒の Bump の割り戻し）は、
本番に入れる作業の中で足して外したのでコミットに無い。形は記録に書いた。

葉を足すときの注意（ラウンド 1 で分かったこと）:
- 材質の後から足す葉は、lattice_concrete_material の色の出口（汚しの後）と Bump の高さの入口に割り込む。Bump の強さ（EMBANKMENT_LATTICE の bump）は
  リブの陰影と一緒に、高さに足した葉（粒・目地）の陰影も強める。陰影を変える案と高さを足す案を組むときは、足す量を割り戻す
- 1 タイルの升が奇数の案は、core の offset で枠を period/2 ずらす（タイルの辺にリブを置く）。斜めの升は TILE/√2 を偶数で割る（core の assert）

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
"""

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}


def apply(cfg, n, R, render):
    assert not cfg, f"embankment の apply が受ける鍵は無い（ラウンド 1 は本番に入れて外した。冒頭の説明）: {sorted(cfg)}"
