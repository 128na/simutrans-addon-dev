"""壁の無い地上の線路に張る、柱つきの架線の部品（共通の描画の道具 sheetlib の一部。AMI #1499）。

線路ごとに、コンクリートの丸い柱 1 本を地面（道床の外の草の上）に立て、線路の架線の線（catenary_parts のちょう架線・トロリ線・ハンガー）を吊る。
描き分けの "cell_fills" に ground_fills(側, 形) を渡す。柱の無い、線だけの版は cell_fills を空にする。線と高さは架線つきの壁と同じ部品・定数なので、
つなぐと線の高さがそろう。

形（form）と側（side。back は柱が画面の奥、front は手前）:
- arm  片持ち: 上の水平の管と斜めの支えの三角の腕（可動ブラケット）で吊る
- gate 門型: 柱から内側へ、鋼のトラスの梁を渡して吊る。隣の線の梁とつながって 1 つの門になる。side の center は柱なしで、梁を両側へ渡す

柱の立て方:
- 画面で縦向きの斜め（sw・ne）は、柱がタイルの角の側に来る向き（back は sw、front は ne）だけに立てる。柱（約 41px）が 1 マスの間隔（32px）より高く、
  毎マス立てると上下がつながって 1 本の縦線に見えた。sw と ne は 1 マスおきに並ぶので、間隔は 64px になる。同じ絵を使う直角の曲がりの sw・ne も同じ。
  分け合うタイルの複線では、back の sw と front の ne が同じタイルに入るので、門の両足がそろう。隣のタイルに並べた複線では 1 マスずれて
  門にならない（奥と手前の版は、どちらの並びでも同じセルを使うので、両方はそろえられない）。center の梁は足が無くなるので、この向きには作らない
- 分岐・十字は通り抜ける直線だけを吊る。柱の側に枝が無ければ直線と同じ。枝がある T 字は、同じ側のタイルの角（CORNER）へ柱を逃がす。
  十字は奥（手前）の角に柱を 1 本立て、2 本の直線へ腕を 1 本ずつ出す。角の柱は門型の版も片持ちの腕にする（梁を渡す相手の足が無い）

部品 1 つの中で棒どうしを重ねない（直線のセルは、形が自分と重ならない前提で切り抜かれ〔sheetlib の boolean の use_self〕、重なると部品ごと消える）。
重なる棒は別の Part に分ける。梁（Part.solid）は切り抜かないので、この決まりに当たらず、長さもここで決める
"""
import math

from mathutils import Vector

from .core import SHADOW_MASK, TILE, Part, merge
from .catenary_parts import (
    CAT_MESSENGER_Z,
    CAT_POLE_TOP,
    TRAM_CAT_BLOCK,
    _M_WIRE,
    _VIEWER,
    _anchor,
    _diag,
    _line_z,
    _mast_in_tile,
    _screen_vertical,
    _snap_x,
    _thin_post,
)

# 寸法（単位は部品の座標。画面の横 約 9.05px・縦 約 7.8px。高さは路盤から）
POLE_U = 2.9          # 柱の横位置（経路の中心から）。道床の裾は奥 1.9・手前 2.06 なので、柱の内の面との間に草が約 0.7 残る
CORNER = 3.5          # 分岐・十字で柱を逃がすタイルの角（中心から各軸）。角を回るカーブの中心線から約 2.9 離れる
POLE_D = 0.41         # 柱の太さ（約 3px。輪郭の画素は覆い切った所だけ残るので、上端でも 3px を少し超える値にする。0.36 では上半分が 1px に痩せた）
POLE_TAPER = 0.94     # 柱の上端の太さの割合
POLE_SEG = 16         # 円柱の面の数
FOOT_R, FOOT_H = 0.33, 0.14  # 根巻きのコンクリートの半径と高さ
BAND_R, BAND_H = 0.235, 0.15  # 腕と支えを柱に留める帯の半径と高さ（約 1px の濃い横線）
SHADOW_L, SHADOW_W = 1.6, 0.12  # 足元の影の長さと根元の幅（光は画面の左から。長くするとタイルの外で切れる）。太い影（0.75）は、雪の上で柱の足が横に張り出して見えた
SHADOW_H = 0.14       # 影の板の厚み（約 1.1px）。奥へ下がる坂では上の面がつぶれて見え、薄い板（0.02）は 1px を割って先が点に切れた。側面の分だけは必ず残る
SHADOW_TIP = 0.7      # 影の先の幅の割合
ARM_Z = 4.30          # 腕の水平の管の中心の高さ
ARM_T = 0.20          # 腕の管の太さ（約 2px）
ARM_OVER = 0.35       # 腕が線路の中心を越える長さ
STRUT_Z = 3.15        # 斜めの支えの、柱の側の高さ
STRUT_AT = 0.22       # 斜めの支えが腕に着く所（線路の中心から、柱までの距離に対する割合）
STRUT_T = 0.13        # 斜めの支えの太さ（約 1px）
INSULATOR_AT, INSULATOR_L, INSULATOR_T = 0.55, 0.32, 0.29  # 柱の際のがいし（柱の中心からの距離・長さ・太さ）
# 門型の梁。弦の高さは、画面で横向きに見える梁（縦向きの斜め）の弦が画素の 1 行にちょうど乗る値（画面の縦で 1 単位 7.84px）
BEAM_TOP, BEAM_BOTTOM = 39.5 / 7.84, 34.5 / 7.84  # トラスの上弦・下弦の中心の高さ（柱の上端の 1px 下と、その 5px 下）
CHORD_W, CHORD_H = 0.08, 0.12  # 弦の横幅と縦の厚み（約 1px）
CHORD_W_END_ON = 0.22  # 画面で縦に見える梁（横向きの斜め）の弦の横幅（2px。タイルの中心の線が画素の境にあり、1px 幅では両側の列とも半分に満たず消える）
WEB_T = 0.10          # 斜材の太さ
WEB_PITCH = 1.25      # 斜材の横の間隔（タイルの半分を割り切る値にして、隣の梁と形が続くようにする）
KNEE_Z, KNEE_L, KNEE_T = 3.45, 0.95, 0.13  # 方杖（柱と梁の隅の斜めの棒）の下端の高さ・柱からの長さ・太さ
DROP_Z0, DROP_Z1 = 3.85, 4.25  # 梁から線を吊る縦の棒の、がいしの下端・上端の高さ
LINE_GAP = TILE / math.sqrt(2)  # 分け合うタイルの斜めの 2 線の間隔（タイルの中心から角までの長さと同じ）

_POLE = ("cat_ground_concrete", (0.66, 0.64, 0.59), 0.9)
_FOOT = ("cat_ground_foot", (0.60, 0.59, 0.56), 0.9)
_ARM = ("cat_ground_steel", (0.47, 0.50, 0.52), 0.55, 0.2)  # 亜鉛めっきの管
# 梁は 1px の線なので、道床の灰色（ゲームで約 120）に溶けないよう、上弦を道床より明るく、下弦を暗くする。金属の照り返しは白い点になるので付けない
_BEAM_TOP = ("cat_ground_beam_top", (0.74, 0.76, 0.77), 0.9)
_BEAM_TOP_END_ON = ("cat_ground_beam_top_end", (0.52, 0.55, 0.57), 0.9)  # 画面で縦に見える梁の上弦。日の当たる上の面だけが見えるので、暗くして柱の色にそろえる
_BEAM_WEB = ("cat_ground_beam_web", (0.60, 0.63, 0.65), 0.9)
_BEAM_BOTTOM = ("cat_ground_beam_bottom", (0.34, 0.37, 0.39), 0.9)
_BAND = ("cat_ground_band", (0.20, 0.21, 0.22), 0.7)
_INSULATOR = ("cat_ground_insulator", (0.86, 0.86, 0.82), 0.4)  # 白い磁器
_SHADOW = ("cat_ground_shadow", (0.0, 0.0, 0.0), 1.0, 0.0, 0.0, SHADOW_MASK)


def _cylinder(c, r0, r1, z0, z1):
    ring = lambda r, z: [Vector((c.x + r * math.cos(2 * math.pi * i / POLE_SEG), c.y + r * math.sin(2 * math.pi * i / POLE_SEG), z)) for i in range(POLE_SEG)]
    n = POLE_SEG
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return ring(r0, z0) + ring(r1, z1), faces


def _bar(a, b, thick, high=None):
    """a から b への角棒（縦でない棒）。thick は太さ（high を渡すと横幅だけ）、high は縦の厚み"""
    axis = (b - a).normalized()
    side = axis.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(axis).normalized()
    side, up = side * (thick / 2), up * ((high or thick) / 2)
    verts = [q + sx * side + sy * up for q in (a, b) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return verts, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]


def _at(p, z):
    return Vector((p.x, p.y, z))


class _Spot:
    """1 本の線を吊る所。p: 線の上の点、d: 線の向き、n: 線から柱への向き、pole: 柱の中心（None は柱なし）、
    beam: 梁の両端の、p から n の向きへの位置（None は片持ちの腕）"""
    def __init__(self, p, d, n, pole, beam=None):
        self.p, self.d, self.n, self.pole, self.beam = p, d, n, pole, beam


def _reach(p, v, k):
    """線の上の点 p から向き v への梁の長さ。隣の線の梁とつながる所まで"""
    if not _diag(k):
        return TILE / 2 + 0.05
    if _screen_vertical(Vector((v.y, -v.x))):
        return LINE_GAP / 2 + 0.05  # 分け合うタイルの真ん中（2 線の梁がここで出会う）
    # 画面で横向きの斜め: 長いほうは、分け合うタイルの隣の線の柱の外の面で止める。短いほうは、隣のタイルに並べた線の梁がそこで止まる分だけ
    # タイルの角の先まで延ばす
    full = LINE_GAP + POLE_U * math.sqrt(0.5) + POLE_D / 2
    corner = LINE_GAP - p.dot(v)
    return full if corner > LINE_GAP else 2 * LINE_GAP - full + 0.05


def _spots(paths, k, side, form):
    straight = lambda q: all(abs(v.x) < 1e-6 for v in q) or all(abs(v.y) < 1e-6 for v in q)
    through = paths if len(paths) == 1 else [q for q in paths if straight(q)]
    sign = -1 if side == "front" else 1
    corner = Vector((-CORNER, CORNER)) * sign  # 奥は北西の角、手前は南東の角
    spots = []
    for path in through:
        p, d = _anchor(path)
        n = Vector((d.y, -d.x))
        toward = n.dot(_VIEWER)
        if toward > 1e-6 or (abs(toward) <= 1e-6 and n.x + n.y > 0):
            n = -n  # 奥の側（画面で縦向きの斜めは左。路面軌道の架線と同じ決め方）
        n = n * sign
        if _screen_vertical(d) and (side == "center" or p.dot(n) < 0):
            continue  # 画面で縦向きの斜めは 1 マスおき（先頭の「柱の立て方」）
        if side == "center":
            spots.append(_Spot(p, d, n, None, (-_reach(p, -n, k), _reach(p, n, k))))
        elif any((q - p).dot(n) > TRAM_CAT_BLOCK for other in paths if other is not path for q in _mast_in_tile(other)):
            pole = _snap_x(corner)
            foot = p + d * (pole - p).dot(d)
            spots.append(_Spot(foot, d, (pole - foot).normalized(), pole))
        else:
            pole = _snap_x(p + n * (POLE_U * (math.sqrt(0.5) if _diag(k) else 1.0)))
            if form == "gate":
                spots.append(_Spot(p, d, n, pole, (-_reach(p, -n, k), (pole - p).dot(n))))
            else:
                spots.append(_Spot(p, d, (pole - p).normalized(), pole))
    return spots


def _poles(spots):
    """柱ごとに 1 つの _Spot（十字は 2 本の線で 1 本の柱を分け合う）"""
    out = []
    for s in spots:
        if s.pole is not None and not any((s.pole - q.pole).length < 1e-6 for q in out):
            out.append(s)
    return out


def _pole(c):
    return _cylinder(c, POLE_D / 2, POLE_D / 2 * POLE_TAPER, 0.0, CAT_POLE_TOP)


def _foot(c):
    return _cylinder(c, FOOT_R, FOOT_R, 0.0, FOOT_H)


def _bands(s, k):
    """腕（梁）と支え（方杖）を柱に留める帯"""
    zs = (STRUT_Z, ARM_Z) if s.beam is None else (KNEE_Z, BEAM_BOTTOM)
    return merge([_cylinder(s.pole, BAND_R, BAND_R, z - BAND_H / 2, z + BAND_H / 2) for z in zs])


def _shadow(c):
    """足元から画面の右へ延びる、先の細い影"""
    e, w = Vector((1, 1)).normalized(), Vector((1, -1)).normalized() * (SHADOW_W / 2)
    a = Vector((c.x, c.y))
    b = a + e * SHADOW_L
    ring = [a - w, a + w, b + w * SHADOW_TIP, b - w * SHADOW_TIP]
    verts = [_at(q, 0.01) for q in ring] + [_at(q, 0.01 + SHADOW_H) for q in ring]
    return verts, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def _arm(s, k):
    return _bar(_at(s.pole, ARM_Z), _at(s.p - s.n * ARM_OVER, ARM_Z), ARM_T)


def _strut(s, k):
    return _bar(_at(s.pole, STRUT_Z), _at(s.p + s.n * ((s.pole - s.p).length * STRUT_AT), ARM_Z - ARM_T / 2), STRUT_T)


def _insulator(s, k):
    c = s.pole - s.n * INSULATOR_AT
    return _bar(_at(c + s.n * (INSULATOR_L / 2), ARM_Z), _at(c - s.n * (INSULATOR_L / 2), ARM_Z), INSULATOR_T)


def _hanger(s, k):
    return _thin_post(s.p, s.d, _line_z([s.p - s.d, s.p + s.d], k, CAT_MESSENGER_Z), ARM_Z)


def _drop(z0, z1):
    """梁から線を吊る縦の棒（z0 が None なら、ちょう架線から）"""
    return lambda s, k: _thin_post(s.p, s.d, _line_z([s.p - s.d, s.p + s.d], k, CAT_MESSENGER_Z) if z0 is None else z0, z1)


def _on_beam(s, t, z):
    return _at(s.p + s.n * t, z)


def _end_on(s):
    """梁が画面で縦に見えるか（線が画面で横向きの斜め）"""
    return abs(s.d.x - s.d.y) < 1e-6


def _chord(z):
    return lambda s, k: _bar(_on_beam(s, s.beam[0], z), _on_beam(s, s.beam[1], z), CHORD_W_END_ON if _end_on(s) else CHORD_W, CHORD_H)


def _web(s, k):
    """トラスの斜材（W 字）。位置はタイルの真ん中から数え、隣の線の梁と続ける"""
    o = s.p.dot(s.n) if _diag(k) else 0.0
    q = lambda i: _on_beam(s, i * WEB_PITCH - o, BEAM_TOP if i % 2 else BEAM_BOTTOM)
    lo, hi = math.ceil((s.beam[0] + o) / WEB_PITCH - 0.1), math.floor((s.beam[1] + o) / WEB_PITCH + 0.1)
    return merge([_bar(q(i), q(i + 1), WEB_T) for i in range(lo, hi)])


def _knee(s, k):
    return _bar(_at(s.pole, KNEE_Z), _at(s.pole - s.n * KNEE_L, BEAM_BOTTOM), KNEE_T)


def ground_fills(side, form="arm"):
    """柱と、腕か梁の cell_fills。side は back・front（gate は center も）、form は arm（片持ち）・gate（門型）"""
    def make(build, pick):
        """build を、pick が選んだ所（柱か線）ごとに作って 1 つにまとめる。経路の倍率 k は形を作るときに分かるので、有無は k=1 で見る"""
        def of(paths):
            if not pick(_spots(paths, 1.0, side, form)):
                return None
            return lambda path, k: merge([build(q, k) for q in pick(_spots(paths, k, side, form))])
        return of

    poles = lambda build: make(lambda s, k: build(s.pole), _poles)
    lines = lambda build: make(build, lambda spots: [s for s in spots if s.beam is None])
    beams = lambda build, only=lambda s: True: make(build, lambda spots: [s for s in spots if s.beam is not None and only(s)])
    knees = lambda build: make(build, lambda spots: [s for s in spots if s.beam is not None and s.pole is not None])
    beam = dict(front=True, thin=True, widen=True, solid=True)
    rows = (
        ("cat_shadow_ground", _SHADOW, poles(_shadow), dict(thin=True)),
        ("cat_pole_ground", _POLE, poles(_pole), {}),
        ("cat_foot_ground", _FOOT, poles(_foot), {}),
        ("cat_band_ground", _BAND, make(_bands, _poles), {}),
        ("cat_arm_ground", _ARM, lines(_arm), dict(front=True)),
        ("cat_strut_ground", _ARM, lines(_strut), dict(front=True, thin=True)),
        ("cat_insulator_ground", _INSULATOR, lines(_insulator), dict(front=True)),
        ("cat_hanger", _M_WIRE, lines(_hanger), dict(front=True, thin=True)),
    )
    if form == "gate":
        rows += (
            ("cat_beam_top", _BEAM_TOP, beams(_chord(BEAM_TOP), lambda s: not _end_on(s)), beam),
            ("cat_beam_top_end", _BEAM_TOP_END_ON, beams(_chord(BEAM_TOP), _end_on), beam),
            ("cat_beam_bottom", _BEAM_BOTTOM, beams(_chord(BEAM_BOTTOM)), beam),
            ("cat_beam_web", _BEAM_WEB, beams(_web), beam),
            ("cat_beam_knee", _BEAM_WEB, knees(_knee), dict(front=True, thin=True)),
            ("cat_beam_hanger", _M_WIRE, beams(_drop(None, DROP_Z0)), dict(front=True, thin=True)),
            ("cat_beam_insulator", _INSULATOR, beams(_drop(DROP_Z0, DROP_Z1)), dict(front=True, thin=True)),
            ("cat_beam_drop", _M_WIRE, beams(_drop(DROP_Z1, BEAM_BOTTOM)), dict(front=True, thin=True)),
        )
    return tuple((Part(name, "bed", "bed", mat, None, "catenary", tall=True, **flags), of) for name, mat, of, flags in rows)
