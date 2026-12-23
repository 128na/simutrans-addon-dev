"""コンクリートの構造物（坑口・橋脚・高架・橋・壁）の材質と部品（#1215）。共通の描画の道具 sheetlib の一部。

「打ち放しと縁の笠石」の 1 組: 型枠の跡の出たコンクリートの面に、明るい笠石（上の縁の帯）とその下の影を付ける。
この読み込みだけでは何も変わらない（材質も部品も、呼んだ側が named_materials や tunnel_sheet の dress に渡したときだけ使われる）。

寸法は描く単位（タイルの 1 辺が 10。1 単位 = 画面の横 6.4px・高さ 7.84px = 2.64m）で、色はリニアの RGB。px の値は pak128 のもの（pak256 では 2 倍）。
画面の 1px は横 PX_U・高さ PX_Z。128px で読める大きさの物だけで作る（部品は 2px 以上、線は 1px でも明暗の差を付ける）。
面に 1px の粒は入れない（本体が色を 8 段きざみに落とすと虫食いになる）。
座標は部品の座標（タイルの中心が原点）。横の模様はどれも 10 の約数の周期で、隣の升と必ずつながる。
高さは坂を当てる前の値（core.SLOPE_DZ）で見る。

使い方: 面の色（plain・formwork・ribbed・soil・snow・above と、部位ごとの値を入れた *_color）を surface で材質にして渡す。
  坑口        tunnel_sheet(..., dress=portal_dress(look))。look は portal_look()。躯体と屋根の材質は dress が差し替える
              （道路の坑口は mat_skin を見ず、road_profile の mat_skin を使う）
  橋脚        pier_sheet(..., body=pier_body(名前))。色は pier_color、形は pier_mesh（門型の橋脚は色だけ）
  橋の柱      pillar_color（1 段の絵を積むので、形は箱のまま）
  壁          wall_color
  高架の床と躯体  deck_color・beam_color
  橋の桁・台・柱の頭  bridge_parts（この部品の色で作る。girder_color は使っていない）
"""
from dataclasses import dataclass
import math

import bpy

from .core import H, SLOPE_DZ, TILE, Vector, box, make_material, merge, mesh_object

PX_U, PX_Z = 0.157, 0.128  # 画面の 1px に当たる長さ（横・高さ）

# 色（リニアの RGB）
CONCRETE = (0.44, 0.43, 0.395)       # 躯体・橋の柱・壁
CONCRETE_PIER = (0.55, 0.545, 0.52)  # 高架の橋脚（画面で高架の床の縁の面とそろう明るさ。#1220）
CONCRETE_DECK = (0.54, 0.53, 0.49)   # 床の上の面
CONCRETE_FRAME = (0.60, 0.59, 0.55)  # 坑口の口の縁
CONCRETE_COPING = (0.62, 0.61, 0.57)  # 笠石
STEEL_BLUE = (0.22, 0.40, 0.62)      # 道路の橋の桁
SNOW = (0.90, 0.885, 0.99)           # 雪の上面（pak128 の雪の地面と同じ明るさに写る）
SNOW_SHADE = (0.40, 0.44, 0.55)      # 雪の影（笠石の線）


class _Nodes:
    """材質のノードを式の形で足す道具。値は数かノードの出力"""

    def __init__(self, tree):
        self.tree = tree
        new = tree.nodes.new
        pos, nor, dz = new("ShaderNodeSeparateXYZ"), new("ShaderNodeSeparateXYZ"), new("ShaderNodeAttribute")
        tree.links.new(new("ShaderNodeTexCoord").outputs["Object"], pos.inputs[0])
        tree.links.new(new("ShaderNodeNewGeometry").outputs["Normal"], nor.inputs[0])
        dz.attribute_name = SLOPE_DZ
        self.x, self.y = pos.outputs[0], pos.outputs[1]
        self.z = self.op("SUBTRACT", pos.outputs[2], dz.outputs["Fac"])
        self.up = self.op("GREATER_THAN", nor.outputs[2], 0.5)
        self.faces_x = self.op("GREATER_THAN", self.op("ABSOLUTE", nor.outputs[0]), 0.72)
        self.u = self.mix(self.x, self.y, self.faces_x)    # 縦の面に沿う横の座標

    def op(self, kind, *args, clamp=False):
        n = self.tree.nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp = kind, clamp
        for i, v in enumerate(args):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                self.tree.links.new(v, n.inputs[i])
        return n.outputs[0]

    def mix(self, a, b, f):
        return self.op("ADD", self.op("MULTIPLY", a, self.op("SUBTRACT", 1.0, f)), self.op("MULTIPLY", b, f))

    def mul(self, *vs):
        out = vs[0]
        for v in vs[1:]:
            out = self.op("MULTIPLY", out, v)
        return out

    def dark(self, amount, mask):
        """mask（0〜1）の所を amount だけ暗くする倍率"""
        return self.op("SUBTRACT", 1.0, self.op("MULTIPLY", mask, amount))

    def step(self, v, lo, hi):
        """v が lo で 0、hi で 1（lo > hi なら逆向き）"""
        return self.op("MULTIPLY", self.op("SUBTRACT", v, lo), 1 / (hi - lo), clamp=True)

    def cell(self, v, size, shift=0.0):
        """幅 size の升目の (番号, 近いほうの端までの距離)。番号はタイルの 1 辺で一周する"""
        t = self.op("DIVIDE", self.op("ADD", v, shift + 4 * TILE), size)
        f = self.op("FRACT", t)
        n = self.op("MODULO", self.op("FLOOR", t), round(TILE / size))
        return n, self.op("MULTIPLY", self.op("MINIMUM", f, self.op("SUBTRACT", 1.0, f)), size)

    def hash(self, a, b=0.0):
        n = self.tree.nodes.new("ShaderNodeTexWhiteNoise")
        n.noise_dimensions = "2D"
        c = self.tree.nodes.new("ShaderNodeCombineXYZ")
        for i, v in enumerate((a, b)):
            # 番号は整数なので、丸めの揺れで隣の番号の値を引かないよう 0.5 足す
            self.tree.links.new(self.op("ADD", self.op("ROUND", v), 0.5), c.inputs[i])
        self.tree.links.new(c.outputs[0], n.inputs["Vector"])
        return n.outputs["Value"]

    def _ring(self, v, rad):
        """v（タイルの 1 辺で一周する）を半径 rad の円に巻いた (cos, sin)。円の上の長さは v の 2π rad / TILE 倍になる"""
        t = self.mul(v, 2 * math.pi / TILE)
        return [self.mul(self.op(kind, t), rad) for kind in ("COSINE", "SINE")]

    def _noise4(self, a, b, scale, shift):
        n, c = self.tree.nodes.new("ShaderNodeTexNoise"), self.tree.nodes.new("ShaderNodeCombineXYZ")
        n.noise_dimensions = "4D"
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, 0.0
        for i, v in enumerate((*a, b[0])):
            self.tree.links.new(v, c.inputs[i])
        self.tree.links.new(c.outputs[0], n.inputs["Vector"])
        self.tree.links.new(self.op("ADD", b[1], shift), n.inputs["W"])
        return n.outputs["Fac"]

    def noise(self, scale, z=0.0):
        """縦の面のむら。タイルの 1 辺を周期にしたノイズ（tiled_concrete_material と同じやり方）。z は高さで変わる速さ"""
        rad = TILE / (2 * math.pi)
        return self._noise4(self._ring(self.x, rad), self._ring(self.y, rad), scale, self.mul(self.z, z))

    def top_noise(self, scale, shift=0.0):
        """上を向いた面のむら。画面で丸いかたまりになる（かたまりは約 6.4 / scale px）。
        地面は画面で縦が半分に縮むので、画面の横（x + y）と縦（x − y）を軸に取り、縦を半分の細かさにする。どちらの軸も隣の升とつながる"""
        rad = TILE / (2 * math.pi)
        return self._noise4(self._ring(self.op("ADD", self.x, self.y), rad), self._ring(self.op("SUBTRACT", self.x, self.y), rad / 2), scale, shift)

    def scaled(self, rgb, *ks):
        k = self.mul(*ks) if ks else 1.0
        return [self.op("MULTIPLY", k, c) for c in rgb]

    def pick(self, a, b, f):
        return [self.mix(p, q, f) for p, q in zip(a, b)]


# ---------------------------------------------------------------- 面の色（surface の side・top に渡す）
def plain(rgb, cloud=0.0):
    """無地。cloud はゆるいむらの幅（0.03 なら ±3%）"""
    def color(N):
        return N.scaled(rgb, N.op("ADD", 1 - cloud, N.mul(N.step(N.noise(0.7), 0.35, 0.65), 2 * cloud)))
    return color


def snow(rgb=SNOW):
    """雪の上面。±4% のむらを 2px ほどの細かさで入れる（大きいと、ゲームの 8 段きざみの色で迷彩のような縁が出る）"""
    def color(N):
        return N.scaled(rgb, N.op("ADD", 0.96, N.mul(N.step(N.top_noise(3.2), 0.35, 0.65), 0.08)))
    return color


def soil(rgb=(0.36, 0.275, 0.165), grass=(0.25, 0.235, 0.105), stone=(0.52, 0.46, 0.35)):
    """土の上面（坑口の屋根）。3px ほどの丸いかたまりの 3 段の明るさ（0.80・1.00・1.22 倍）に、枯れ草と小石を少し置く。
    rgb・grass・stone は土・枯れ草・小石の色。草は少なく、緑を弱くしてある（多いと砂漠・岩の地面で浮く）"""
    def color(N):
        big = N.op("ADD", 0.92, N.mul(N.step(N.top_noise(0.6), 0.35, 0.65), 0.16))
        n = N.top_noise(2.0, 3.1)
        tone = N.op("ADD", 0.80, N.op("ADD", N.mul(N.step(n, 0.44, 0.46), 0.20), N.mul(N.step(n, 0.54, 0.56), 0.22)))
        out = N.pick(N.scaled(rgb, big, tone), N.scaled(grass, big, tone), N.step(N.top_noise(1.6, 11.7), 0.655, 0.685))
        return N.pick(out, N.scaled(stone, 1.0), N.step(N.top_noise(2.4, 23.9), 0.715, 0.735))
    return color


def formwork(rgb, panel=None, lift=None, tone=0.07, line=0.22, cloud=0.04, streak=None, foot=None, cap=None, shade=None):
    """打ち放しのコンクリート。引数はどれも、None ならその模様を付けない
    panel: 型枠の幅（TILE の約数。2.5 = 16px）。境に 1px の縦の継ぎ目
    lift: 型枠の高さ（H の約数。H/2 = 8px）。境に 1px の横の継ぎ目（打ち継ぎの線）
    tone: 型枠 1 枚ごとの明るさの幅（0.07 なら ±7%）。line: 継ぎ目の暗さ（横は 0.8 倍）。cloud: ゆるいむらの幅
    streak: 雨だれ (垂れ始める高さ, いちばん長い垂れ, 暗さ, 筋のある割合)。筋は 2px 幅
    foot: 地際の汚れ (下端の高さ, そこから薄れて消えるまでの高さ, 下端の暗さ)
    cap: 上の縁の帯 (帯の下端の高さ, 帯の明るさの倍率)
    shade: 帯の下の影 (影の上端の高さ, 影の厚み, 暗さ)"""
    def color(N):
        ks = [N.op("ADD", 1 - cloud, N.mul(N.step(N.noise(0.7, z=0.8), 0.35, 0.65), 2 * cloud))]
        row = 0.0
        if lift:
            row = N.op("FLOOR", N.op("DIVIDE", N.op("ADD", N.z, 1e-3), lift))
            f = N.op("FRACT", N.op("DIVIDE", N.op("ADD", N.z, 4 * lift), lift))
            ks.append(N.dark(line * 0.8, N.op("LESS_THAN", N.mul(f, lift), PX_Z)))
        if panel:
            i, near = N.cell(N.u, panel, panel / 2)
            ks.append(N.dark(line, N.op("LESS_THAN", near, PX_U / 2)))
            seed = N.op("ADD", N.mul(N.op("ADD", row, 20.0), 5.0), N.faces_x)
            ks.append(N.op("ADD", 1 - tone, N.mul(N.hash(i, seed), 2 * tone)))
        if streak:
            top, length, dark, cover = streak
            col, _ = N.cell(N.u, TILE / 32)
            h = N.hash(col, N.op("ADD", N.faces_x, 7.0))
            run = N.op("ADD", 0.3 * length, N.mul(h, 0.7 * length / cover))
            down = N.op("DIVIDE", N.op("SUBTRACT", top, N.z), run)
            ks.append(N.dark(dark, N.mul(N.op("LESS_THAN", h, cover), N.step(down, 1.0, 0.5), N.op("GREATER_THAN", down, 0.0))))
        if foot:
            z0, reach, dark = foot
            ks.append(N.dark(dark, N.step(N.z, z0 + reach, z0)))
        if cap:
            ks.append(N.op("ADD", 1.0, N.mul(N.op("GREATER_THAN", N.z, cap[0]), cap[1] - 1)))
        if shade:
            z1, thick, dark = shade
            ks.append(N.dark(dark, N.mul(N.op("LESS_THAN", N.z, z1), N.op("GREATER_THAN", N.z, z1 - thick))))
        return N.scaled(rgb, *ks)
    return color


def ribbed(rgb, every=1.25, wide=0.17, light=1.30, dark=0.35):
    """補剛材の並ぶ鋼の面。every（1.25 = 8px）ごとに、幅 wide（0.17 = 1px）の light 倍の縦の帯と、その脇 1px の dark の暗さの影"""
    def color(N):
        f = N.mul(N.op("FRACT", N.op("DIVIDE", N.op("ADD", N.u, 4 * TILE + wide / 2), every)), every)
        return N.scaled(rgb, N.op("ADD", 1.0, N.mul(N.op("LESS_THAN", f, wide), light - 1)),
                        N.dark(dark, N.mul(N.op("GREATER_THAN", f, wide), N.op("LESS_THAN", f, wide + PX_U))))
    return color


def above(z, low, high):
    """高さ z より下を low、上を high の色で塗る（どちらも面の色）"""
    return lambda N: N.pick(low(N), high(N), N.op("GREATER_THAN", N.z, z))


def _times(rgb, k):
    return tuple(c * k for c in rgb)


# 部位ごとの値を入れた色
def pier_color(top, head=1.06, ground=True):
    """高架の橋脚（pier_mesh と組む）。top は見える上端の高さ = 桁の下面（単位）。頭の帯 head（1.06 = 8px）を 1.08 倍に明るく、下に 1px の影と雨だれ、
    地際 0.9（7px）に汚れ（ground が偽なら付けない。下の段の橋脚の上に立つ柱）。橋脚は隣の升と半分ずつ描くので、升の境に来る継ぎ目は付けない"""
    return formwork(CONCRETE_PIER, streak=(top - head - 0.19, 1.8, 0.18, 0.3), foot=(0.0, 0.9, 0.22) if ground else None,
                    cap=(top - head, 1.08), shade=(top - head, 0.14, 0.30))


def pillar_color():
    """橋の柱（1 段 H = 16px の絵を積み重ねる）。段の境に 1px の打ち継ぎの横線（暗さ 0.14）だけを引く。
    縦の継ぎ目と、板ごとの明るさの差は付けない（升目になり、タイル張りに見える）"""
    return formwork(CONCRETE, lift=H, line=0.18)


def wall_color(top, bottom=0.0):
    """壁（側壁・高欄）。top・bottom は壁の上端と下端の高さ（単位）。上の 0.27（2px）を 1.40 倍の明るい笠木にして、下に 1px の影。
    型枠の幅 2.5（16px）ごとに縦の継ぎ目、下端の 0.35（3px）に汚れ。壁の高さは 0.9 ほど（7px）を想定"""
    return formwork(CONCRETE, panel=2.5, tone=0.06, streak=(top - 0.3, 0.9, 0.16, 0.2), foot=(bottom, 0.35, 0.14),
                    cap=(top - 0.27, 1.40), shade=(top - 0.27, 0.14, 0.32))


def deck_color(top):
    """床（基盤の板）。top は板の上面の高さ（単位）。上の 0.15（1px）を CONCRETE_DECK、その下の縁の面を CONCRETE の 0.92 倍で塗り、継ぎ目は 5（32px）ごと"""
    return above(top - 0.15, formwork(_times(CONCRETE, 0.92), panel=5.0, tone=0.03), formwork(CONCRETE_DECK, panel=5.0, tone=0.03))


def beam_color():
    """高架の床の下の躯体（コンクリートの桁）。CONCRETE の 0.8 倍の無地"""
    return formwork(_times(CONCRETE, 0.8))


def girder_color(top=None):
    """道路の橋の青い鋼の桁（色はユーザーの決定、2026-11-19）。補剛材は 1.25（8px）ごと。
    top（床の上面の高さ）を渡すと、上の 0.15（1px）をコンクリートの床の縁の色にする（床の板と桁を 1 つの材質で塗る道路の橋の "base" 用）"""
    steel = ribbed(STEEL_BLUE)
    return steel if top is None else above(top - 0.15, steel, formwork(CONCRETE_DECK))


def surface(name, side, top=None, rough=0.92):
    """材質を返す関数を作る（named_materials の表や PortalLook にそのまま入る）
    name: 材質の名前（場面の中で 1 つ。同じ名前なら作り直さずに使い回すので、値が違う物には別の名前を付ける）
    side・top: 縦の面と、上を向いた面（法線の z が 0.5 より大きい）の色。top が無ければ全部 side。rough: 粗さ"""
    def make():
        found = bpy.data.materials.get(name)
        if found:
            return found
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m[SLOPE_DZ] = True
        N = _Nodes(m.node_tree)
        rgb = side(N) if top is None else N.pick(side(N), top(N), N.up)
        c = m.node_tree.nodes.new("ShaderNodeCombineColor")
        for i, v in enumerate(rgb):
            m.node_tree.links.new(v, c.inputs[i])
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Specular IOR Level"].default_value = 0.1  # 空の青の映り込みを抑える（日陰の面と床が青灰になる）
        m.node_tree.links.new(c.outputs[0], bsdf.inputs["Base Color"])
        return m
    return make


# ---------------------------------------------------------------- 坑口
@dataclass
class PortalLook:
    """坑口の見た目。材質は「材質を返す関数」（surface の戻り値）、長さは描く単位"""
    body: object        # 躯体（壁）
    stone: object       # 笠石
    top: object         # 上面（土）
    snow_top: object    # 雪の絵の上面
    snow_stone: object  # 雪の絵の笠石（上を向いた面だけ雪。縦の面はコンクリートのまま）
    snow_line: object   # 雪の絵の、笠石の内側の線（雪の影）
    frame_mat: object   # 口の縁
    coping: tuple = (0.26, 0.10, 0.40)  # 正面の笠石 (垂れる高さ = 2px, 上への高さ = 1px, 奥行き = 画面で 2.5px)
    rim: float = 0.34     # 屋根の左右の縁の笠石の幅（2px）
    frame: float = 0.32   # 口の両脇の縁の幅（2px）。柱が狭ければ柱の 0.6 倍まで（道路の坑口は柱 0.55 で 2px）
    lintel: float = 0.19  # 口の上の縁の高さ（1.5px）
    line: tuple = (0.22, 0.12)  # 雪の線の奥行き (口が手前を向くとき, 奥を向くとき)。奥を向くときは笠石の内側の面も見えて線に加わるので、細くする


def portal_look(name="portal"):
    """決めた見た目の PortalLook（線路・道路で共通）。name は材質の名前の頭。
    躯体は 2.5 × H/2（16 × 8px）の型枠に、笠石の下の 1px の影・長さ 2.2 までの雨だれ・地際 0.8 の汚れ"""
    under = 2 * H - 0.26  # 笠石の下端
    stone = plain(CONCRETE_COPING, 0.03)
    return PortalLook(
        body=surface(f"{name}_body", formwork(CONCRETE, panel=2.5, lift=H / 2, line=0.32, streak=(under, 2.2, 0.20, 0.25), foot=(0.0, 0.8, 0.22),
                                              shade=(under, 0.14, 0.42))),
        stone=surface(f"{name}_stone", stone), top=surface(f"{name}_soil", soil()), snow_top=surface(f"{name}_snow", snow()),
        snow_stone=surface(f"{name}_stone_snow", stone, snow()), snow_line=surface(f"{name}_snow_line", plain(SNOW_SHADE)),
        frame_mat=surface(f"{name}_frame", formwork(CONCRETE_FRAME, cloud=0.0, foot=(0.0, 0.8, 0.2))))


END = 0.4  # 口が奥を向く坑口で、上面と縁を丘の側の辺から外へ延ばす長さ。辺で止めると、躯体の端の面が丘との境に暗い線で出る
#            （口が手前を向くときは 0.1 だけ。END だと丘のタイルの上に 2px はみ出し、0 だと境に点線が残る）
OUT = 0.004  # 面から外への出。重なった面のちらつきを避けるだけの厚み（0.03 だと、口の開きが 1px 狭まり、隣の升との境の画素が抜けた）


def portal_dress(look):
    """look を tunnel_sheet の引数 dress に渡す形にする"""
    return lambda *args: dress_portal(look, *args)


def dress_portal(look, d, seen, snow, bore_w, bore_h, height, opened=()):
    """場面の躯体 "hood" の材質を替え、笠石・上面・口の縁を足す。返すのは隣の升の側の続き（tunnel_sheet の copies に足す物）
    look: PortalLook。d: 高い側の向き（単位ベクトル）。seen: 口の面が手前を向くか。snow: 雪の絵か
    bore_w・bore_h: 穴の半幅と高さ。height: 躯体の高さ。opened: 隣に坑口のある側（TUNNEL_BROAD の ±1）
    部品は躯体の面に沿うか上に載り、穴の中（車両の通る空間）へは入らない"""
    half, n = TILE / 2, Vector((d.y, -d.x))
    drop, rise, deep = look.coping
    back = TILE + (0.1 if seen else END)
    copies = []

    def shape(s, t, z):
        """s: 口の面からの奥行き、t: 横（中心から）、z: 高さの、それぞれ (小, 大)"""
        a = [d * (s[0] - half) + n * t[0], d * (s[1] - half) + n * t[1]]
        (x0, x1), (y0, y1) = (sorted((a[0][i], a[1][i])) for i in (0, 1))
        return box((x0 + x1) / 2, (y0 + y1) / 2, (z[0] + z[1]) / 2, x1 - x0, y1 - y0, z[1] - z[0])

    def part(name, mat, s, t, z):
        mesh_object(f"portal_{name}", *shape(s, t, z), mat())

    def wide(name, mat, s, z, out=0.0, t=half):
        """横に渡る部品。隣のある側は、升の境から先を隣の物として別に置く"""
        part(name, mat, s, tuple(u * (half if u in opened else t + out) for u in (-1, 1)), z)
        for u in opened:
            copies.append(mesh_object("portal_beside", *shape(s, sorted((u * half, u * (half + TILE))), z), mat()))

    closed = [u for u in (-1, 1) if u not in opened]
    bpy.data.objects["hood"].data.materials[0] = look.body()
    for o in bpy.context.scene.objects:  # 隣の升の屋根（_neighbour_roofs）も同じ材質
        if o.type == "MESH" and o.name.startswith("roof"):
            o.data.materials[0] = look.body()

    stone = look.snow_stone if snow else look.stone
    wide("top", look.snow_top if snow else look.top, (deep, back), (height - 0.01, height + 0.02))
    wide("coping", stone, (-OUT, deep), (height - drop, height + rise), out=OUT)
    for u in closed:
        part("rim", stone, (deep, back), sorted((u * (half - look.rim), u * (half + OUT))), (height - drop, height + 0.04))
    if snow:  # 笠石の線。口が奥を向くと正面が見えず、これが無いと口の位置が雪原に消える
        wide("snow_line", look.snow_line, (deep - 0.01, deep + look.line[0 if seen else 1]), (height, height + 0.05))
    if seen:
        post = half - bore_w
        f = min(look.frame, post * 0.6)
        wide("lintel", look.frame_mat, (-OUT, 0.05), (bore_h, bore_h + look.lintel), t=bore_w + f)
        for u in closed:
            part("jamb", look.frame_mat, (-OUT, 0.05), sorted((u * bore_w, u * (bore_w + f))), (0.0, bore_h))
    return copies


# ---------------------------------------------------------------- 橋脚
PIER_CORE = 0.74  # 柱の幅（頭の幅に対する割合。頭の広い橋脚は PIER_OVERHANG で決まり、これより広い）
PIER_OVERHANG = 0.5  # 頭が柱から片側へ張り出す長さの上限（画面で横 3px）


def pier_mesh(c, d, along, across, z0, z1, edge=None, foot=True, core=PIER_CORE):
    """高架の橋脚の形（頂点, 面）。張り出した頭と、柱と、基礎。外形は along × across × (z0〜z1) の箱に収まる（今の箱の橋脚と置き換えられる）
    c: 中心（タイルの座標）。d: 線の向き（単位ベクトル）。along・across: 線に沿う長さと横切る長さ。z0・z1: 下端と上端の高さ
    edge: 隣の升の半分と合わせる側（d の向きなら 1、反対なら −1、無ければ None）。その側の面は引っ込めない
    頭: 高さ 1.25（10px）で、下の 0.4 は斜めに広がる（これより薄いと床の縁に隠れ、下端だけが点々とのぞく）。柱: 幅は across の core 倍、線に沿う向きに 0.16（1px）引っ込む。
    基礎: 地面から 0.32（2.5px）、柱より左右に 0.3（2px）広い。foot が偽なら付けない（下の段の橋脚の上に立つ柱）。
    橋の柱には使わない（1 段の絵を積み重ねるので、段差を付けると段の境に点が出る）"""
    d = Vector((d.x, d.y)).normalized()
    n, rot = Vector((-d.y, d.x)), math.atan2(d.y, d.x)

    def b(inset, half, lo, hi):
        s0 = -along / 2 + (0 if edge == -1 else inset)
        s1 = along / 2 - (0 if edge == 1 else inset)
        q = c + d * ((s0 + s1) / 2)
        return box(q.x, q.y, (lo + hi) / 2, s1 - s0, 2 * half, hi - lo, rot=rot)

    w = across / 2
    core *= w
    prof = [(-w, z1), (-w, z1 - 0.85), (-core, z1 - 1.25), (core, z1 - 1.25), (w, z1 - 0.85), (w, z1)]
    pts = [Vector((*(c + d * s + n * t), z)) for s in (-along / 2, along / 2) for t, z in prof]
    k = len(prof)
    faces = [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)]
    head = (pts, [f[::-1] for f in faces])  # 箱（core.box）と同じ、外向きの面の順にする
    parts = [head, b(0.16, core, z0, z1 - 0.1)]
    if foot:
        parts.append(b(0.0, min(core + 0.3, w), z0, 0.32 + max(0, z0)))
    return merge(parts)


def pier_body(name, hidden, ground=True):
    """橋脚の形と材質を pier_sheet の引数 body に渡す形にする。name は材質の名前の頭、hidden は上端が桁に隠れる長さ（PIER_TOP_OVERLAP）。
    ground が偽なら、基礎と地際の汚れを付けない（下の段の橋脚の上に立つ、高架属性の橋脚）。
    頭の張り出しは片側 PIER_OVERHANG まで。幅の広い道路の橋脚は、頭の幅を変えずに柱を広げる（割合のままだと 8px 張り出し、
    下の段の床が無い 2 層で、下の橋脚の頭が宙に突き出す）。
    斜めの柱は、頭も基礎も柱と同じ幅にする（横へ張り出すと、2 層の曲がりで下の段の頭の端だけが手前の柱の脇に浮いて見える）。
    色の帯の高さは、柱ごとの上端 z1 から決める（端の脚と中央の柱で上端の高さが違うので、材質も高さごとに分ける）"""
    def body(c, d, along, across, z0, z1, edge=None):
        mat = surface(f"{name}_{round(z1 * 1000)}", pier_color(z1 - hidden, ground=ground))
        diagonal = min(abs(d.x), abs(d.y)) > 0.1 * max(abs(d.x), abs(d.y))
        size = (across * PIER_CORE, 1.0) if diagonal else (across, max(PIER_CORE, 1 - 2 * PIER_OVERHANG / across))
        shape = pier_mesh(c, d, along, size[0], z0, z1, edge, ground, core=size[1])
        return (*shape, make_material(mat, "pier"))  # レイアウト検証用モードは単色
    return body
