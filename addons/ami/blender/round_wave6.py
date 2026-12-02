"""精細化のラウンド（#373）の、第 6 弾の物（狭軌・リニア・ラウンドアバウト・盛土の建物、溜めてあったモノレールの細部）の描き分け。
blender/round.py が AMI_FAMILY=wave6 のときに読む。

ラウンド 1〜4 の結果（と、判断 128〜134 で選んだ組）は本番（render.py と sheetlib の maglev_parts・marking・embankment_building・monorail_parts）に
入れた（#373）。今の本番に重ねると二重にかかるので、その鍵と apply の中身は外した。試した葉と評価は docs/records/2026-12-02_ami-wave6-refine-round1.md、
本番に入れた物と外した物は docs/records/2026-12-02_ami-wave6-refine-production.md、外す前の設定と葉は da8d27a のこのファイルにある。

#444（ラウンドアバウトの腕の口を曲線で輪へつなぐ。判断 143）の試し 2 つを足した:
  a: iss のように、腕の縁の線を輪から大きく広げ（縁石の曲がり）、広げた分が腕のタイルの菱形の外へはみ出す（腕のタイルの絵の切り抜きを広げる）
  b: 腕の縁の線を、1 タイル（ふつうの切り抜き）の中だけで輪から腕の幅へ寄せる
どちらも、腕の分離を iss と同じく「横断歩道の待避島を挟んだ、輪の側と外の側の 2 つの導流帯」にし、輪の側の導流帯を輪の口へ寄せる。
共有の sheetlib は変えない（apply が、このプロセスの中でだけ marking の _ra_shape・_ra_tile・_Plan.emit を差し替える）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
"""
import math

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
    # phi0: 縁の線が輪の外の白線から離れる角（腕の向きから測る。度）。u_end: 縁の線が腕の幅（EDGE_LINE）に着く u。wide: 腕のタイルの切り抜きを広げる量
    "444a": {"phi0": 30.0, "u_end": 19.0, "wide": 3.0},
    "444b": {"phi0": 21.0, "u_end": 17.0, "wide": 0.0},
    "444c": {"phi0": 30.0, "u_end": 19.0, "wide": 3.0},  # 判断 146: a の縁に、iss の形の導流帯（apply の中身が 444a と違う）
}

FLARE_STEPS = 16


def _flare_curve(R_out, phi0, u_end, edge, s):
    """輪の外の白線の上の点（腕から phi0 の角）から、輪の円に接して出て、腕の縁（v = s*edge）へ u_end で平行に着く 3 次ベジエ。
    s = +1 / -1（腕の左右）。(u, v) の点列を返す"""
    a = math.radians(phi0)
    p0 = (R_out * math.cos(a), s * R_out * math.sin(a))
    t0 = (math.sin(a), -s * math.cos(a))  # 輪の円の接線（腕の軸へ向かう側）
    k1, k2 = 2.6, 3.2
    p1 = (p0[0] + k1 * t0[0], p0[1] + k1 * t0[1])
    p3 = (u_end, s * edge)
    p2 = (u_end - k2, s * edge)
    pts = []
    for i in range(FLARE_STEPS + 1):
        t = i / FLARE_STEPS
        m = 1 - t
        pts.append((m ** 3 * p0[0] + 3 * m * m * t * p1[0] + 3 * m * t * t * p2[0] + t ** 3 * p3[0],
                    m ** 3 * p0[1] + 3 * m * m * t * p1[1] + 3 * m * t * t * p2[1] + t ** 3 * p3[1]))
    return pts


def apply(cfg, n, R, render):
    if not cfg:
        return
    import sheetlib.marking as M  # noqa: E402

    phi0, u_end, wide = cfg["phi0"], cfg["u_end"], cfg["wide"]
    orig_tile = M._ra_tile
    orig_emit = M._Plan.emit

    def ra_shape(plan):
        """M._ra_shape の差し替え。輪の外の白線は、縁の線が離れる角 phi0 の外だけ。腕は縁の曲線・待避島・2 つの導流帯"""
        plan.accents.append(M._ra_circle(M.MARKING_RA_ISLAND))
        dirs = list(M._DIRS.values())
        a0 = math.radians(phi0)
        for i in range(M.MARKING_RA_STEPS):
            t0, t1 = 2 * math.pi * i / M.MARKING_RA_STEPS, 2 * math.pi * (i + 1) / M.MARKING_RA_STEPS
            mid = (t0 + t1) / 2
            near = min(abs(math.atan2(math.sin(mid - math.atan2(y, x)), math.cos(mid - math.atan2(y, x)))) for x, y in dirs)
            plan.seg(*[(M.MARKING_RA_IN * math.cos(t), M.MARKING_RA_IN * math.sin(t)) for t in (t0, t1)])
            if near >= a0:
                plan.seg(*[(M.MARKING_RA_OUT * math.cos(t), M.MARKING_RA_OUT * math.sin(t)) for t in (t0, t1)])
        edge = M.EDGE_LINE
        half = M.MARKING_HALF
        for dx, dy in dirs:
            arm = M._Plan()
            # 口の点線（輪の外の白線の続き。縁の線が離れる角の内）
            dashes = 8
            for k in range(dashes):
                if k % 2 == 0:
                    b0 = -a0 + 2 * a0 * k / dashes
                    b1 = b0 + 2 * a0 / dashes
                    arm.seg(*[(M.MARKING_RA_OUT * math.cos(t), M.MARKING_RA_OUT * math.sin(t)) for t in (b0, b1)])
            # 縁の曲線と、その内の路面（下の道路の縁の線を覆う。縁の線は u_end で下の道路の縁に戻る）
            curves = [_flare_curve(M.MARKING_RA_OUT, phi0, u_end, edge, s) for s in (1, -1)]
            for c in curves:
                for p, q in zip(c, c[1:]):
                    arm.seg(p, q)
            top, bot = curves
            for i in range(FLARE_STEPS):
                pad = 0.09
                quad = [(bot[i][0], bot[i][1] - pad), (bot[i + 1][0], bot[i + 1][1] - pad),
                        (top[i + 1][0], top[i + 1][1] + pad), (top[i][0], top[i][1] + pad)]
                if M._area(quad) < 0:
                    quad = quad[::-1]
                arm.pave_poly(quad)
            arm.pave(u_end, 5 * half, -M.MARKING_PAVE_IN, M.MARKING_PAVE_IN)
            # 横断歩道（待避島 |v| < 1.2 の外の 4 本）と、島を挟む 2 つの導流帯
            cw0, cw1 = M.MARKING_RA_CROSSWALK
            arm.crosswalk([-2.5, -1.5, 1.5, 2.5], M.MARKING_RA_CROSSWALK)
            isl = 1.2
            # iss の形（判断 146）: 輪の側は横断歩道までの幅のある短い長方形、外の側は待避島から外へ細く長く先細る三角
            tip = 27.0
            inner = [(13.6, -isl), (cw0 - 0.4, -isl), (cw0 - 0.4, isl), (13.6, isl)]
            outer = [(cw1 + 0.4, -isl), (tip, 0.0), (cw1 + 0.4, isl)]
            for poly in (inner, outer):
                for p, q in zip(poly, poly[1:] + poly[:1]):
                    arm.seg(p, q)
                arm.zebra(poly)
            arm.line(0.0, tip, 5 * half)
            turn = lambda pts: [(dx * u - dy * v, dy * u + dx * v) for u, v in pts]
            plan.polys += [turn(p) for p in arm.polys]
            plan.paves += [turn(p) for p in arm.paves]
        # 輪の中の進行方向の矢印（本番と同じ）
        for k in range(4):
            t = math.pi / 4 + math.pi / 2 * k
            pt = lambda a, r=M.TILE: (r * math.cos(a), r * math.sin(a))
            head = t - 0.10
            plan.seg(pt(t + 0.14), pt(t))
            plan.seg(pt(t), pt(head))
            plan.poly([pt(head, M.TILE - 0.5), pt(head - 0.12), pt(head, M.TILE + 0.5)])

    def ra_tile(tx, ty):
        draw = orig_tile(tx, ty)
        is_arm = max(abs(tx), abs(ty)) == 2

        def d(plan, snow=False):
            draw(plan, snow)
            plan.ra_wide = wide if is_arm else 0.0
        return d

    def emit(self, *a, **kw):
        extra = getattr(self, "ra_wide", 0.0)
        if not extra:
            return orig_emit(self, *a, **kw)
        old = M.MARKING_HALF
        M.MARKING_HALF = old + extra  # 腕のタイルだけ、切り抜きの箱を広げる（縁の線のはみ出し）
        try:
            return orig_emit(self, *a, **kw)
        finally:
            M.MARKING_HALF = old

    M._ra_shape = ra_shape
    M._ra_tile = ra_tile
    M._Plan.emit = emit
