"""精細化のラウンドの、観点 × 案の表（LEAVES）と、選んだ組の合成（#886）。Blender は使わない（round.py と combine.py が読む）。

round_<系統>.py に書くのは、ROUND（ラウンドの番号。文字列）・LEAVES・apply だけでよい:

    ROUND = "1"
    LEAVES = {
        "joint": {                                   # 観点の id（英数字と _）
            "label": "継ぎ目",
            "targets": ("ami_rail_slab",),           # 描く対象の glob。省くと系統の全部。効く対象は全部入れる
            "cells": (("ami_rail_slab", 0, 0),),     # 選ぶ画面に出すセル（シート, 行, 列）。横に並べる。
                                                     # 雪も出すなら {"temperate": (…), "snow": (…)}
            "recommend": "1", "why": "…",            # 省ける
            "cases": {"1": ("暗い帯", {…土台との差分…})},   # 案の id は 0 以外
        },
    }

案の鍵 "<ROUND>_<観点>_<案>" と、何も変えない "0null" は自動で作る。選んだ組（pick_sheet.py の答え "観点=案,…"）は、
環境変数 AMI_PICKS で渡すと鍵 "<ROUND>" になる。apply は、差分の鍵を呼ばれた時点で読む（後で呼ぶ関数の中でだけ読むと、
「読まれていない鍵」として止まる）。
"""
import re

NULL_KEY = "0null"
ADDITIVE = ("drop",)   # 2 つの観点が書いたら足し合わせる鍵（ほかの鍵は、書いた観点が 2 つあれば止める）
SEASONS = ("temperate", "snow")
_ID = re.compile(r"[0-9A-Za-z_]+")


class LeavesError(Exception):
    pass


def validate(leaves):
    seen = set()
    for vid, leaf in leaves.items():
        if not _ID.fullmatch(vid):
            raise LeavesError(f"観点の id は英数字と _ だけ: {vid!r}")
        for key in ("label", "cells", "cases"):
            if not leaf.get(key):
                raise LeavesError(f"観点 {vid} に {key} が無い")
        cells(leaf)
        for cid, case in leaf["cases"].items():
            if not _ID.fullmatch(cid) or cid == "0":
                raise LeavesError(f"観点 {vid} の案の id は 0 以外の英数字と _: {cid!r}")
            if len(case) != 2 or not isinstance(case[1], dict) or not case[1]:
                raise LeavesError(f"観点 {vid} の案 {cid} は (名前, 空でない差分の辞書) にする")
            name = f"{vid}_{cid}"
            if name in seen:
                raise LeavesError(f"観点と案の id をつないだ名前が重なる: {name}")
            seen.add(name)
        rec = leaf.get("recommend")
        if rec is not None and rec != "0" and rec not in leaf["cases"]:
            raise LeavesError(f"観点 {vid} のおすすめ {rec!r} が案に無い")


def cells(leaf):
    """観点の cells を {季節: ((シート, 行, 列), …)} にする。"""
    spec = leaf["cells"]
    if not isinstance(spec, dict):
        spec = {"temperate": spec}
    unknown = sorted(set(spec) - set(SEASONS))
    if unknown:
        raise LeavesError(f"cells のキーは {'・'.join(SEASONS)} だけ: {unknown}")
    for season, group in spec.items():
        if not group or not all(len(c) == 3 and isinstance(c[0], str) and isinstance(c[1], int) and isinstance(c[2], int) for c in group):
            raise LeavesError(f"cells は (シート, 行, 列) の一覧にする: {season} {group!r}")
    return spec


def case_key(n, vid, cid):
    return f"{n}_{vid}_{cid}"


def parse_picks(text, leaves):
    """"joint=2,snow=1" を {観点: 案}（土台の観点は入れない）にする。空の要素は無視。知らない観点・案は止める。"""
    picks = {}
    seen = {}
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        vid, sep, cid = (x.strip() for x in part.partition("="))
        if not sep:
            raise LeavesError(f"答えの要素は 観点=案 の形: {part!r}")
        if vid not in leaves:
            raise LeavesError(f"知らない観点: {vid!r}（あるのは {', '.join(leaves)}）")
        if cid != "0" and cid not in leaves[vid]["cases"]:
            raise LeavesError(f"観点 {vid} に無い案: {cid!r}（あるのは 0, {', '.join(leaves[vid]['cases'])}）")
        if seen.setdefault(vid, cid) != cid:
            raise LeavesError(f"観点 {vid} に違う案が 2 回書いてある: {seen[vid]} と {cid}")
        if cid != "0":
            picks[vid] = cid
    return picks


def picks_text(picks, leaves):
    """{観点: 案} を、LEAVES の順の "観点=案,…" にする。"""
    return ",".join(f"{v}={picks[v]}" for v in leaves if v in picks)


def compose(leaves, picks):
    """選んだ案の差分を 1 つの辞書に重ねる。同じ鍵を 2 つの観点が書いたら止める（ADDITIVE の一覧は足し合わせる）。"""
    cfg, owner = {}, {}
    for vid in leaves:
        if vid not in picks:
            continue
        for key, value in leaves[vid]["cases"][picks[vid]][1].items():
            if key in ADDITIVE:
                cfg[key] = tuple(cfg.get(key, ())) + tuple(x for x in value if x not in cfg.get(key, ()))
            elif key in cfg:
                raise LeavesError(f"同じ鍵 {key!r} を 2 つの観点が書いている: {owner[key]} と {vid}")
            else:
                cfg[key] = value
                owner[key] = vid
    return cfg


def settings(mod, picks=None):
    """系統のモジュールから、({鍵: 設定}, LEAVES から作った鍵の集まり) を作る。picks は AMI_PICKS の文字列（無ければ None）。"""
    table = {NULL_KEY: {}}
    table.update(getattr(mod, "ROUND_SETTINGS", {}))
    made = set()
    leaves = getattr(mod, "LEAVES", None)
    if not leaves:
        if picks is not None:
            raise LeavesError(f"{mod.__name__} に LEAVES が無いので、選んだ組は描けない")
        return table, made
    validate(leaves)
    n = getattr(mod, "ROUND", None)
    if not n or not _ID.fullmatch(n):
        raise LeavesError(f"{mod.__name__} に ROUND（英数字の文字列）が無い")

    def add(key, cfg):
        if key in table:
            raise LeavesError(f"鍵 {key!r} が ROUND_SETTINGS と LEAVES の両方にある（ROUND を使っていない番号にする）")
        table[key] = cfg
        made.add(key)

    for vid, leaf in leaves.items():
        for cid, case in leaf["cases"].items():
            add(case_key(n, vid, cid), dict(case[1]))
    if picks is not None:
        add(n, compose(leaves, parse_picks(picks, leaves)))
    return table, made


class Tracked(dict):
    """apply がどの鍵を読んだかを覚える辞書。読まれない鍵（書き間違えた案）は、土台と同じ絵になる前に止める。
    apply が dict(cfg)・{**cfg} で写したり全部を回したりすると、全部を読んだ扱いになる（検査が効かない）。"""

    def __init__(self, data):
        super().__init__(data)
        self.read = set()

    def __getitem__(self, key):
        self.read.add(key)
        return super().__getitem__(key)

    def get(self, key, default=None):
        self.read.add(key)
        return super().get(key, default)

    def __contains__(self, key):
        self.read.add(key)
        return super().__contains__(key)

    def __iter__(self):
        self.read.update(super().keys())
        return super().__iter__()

    def keys(self):
        self.read.update(super().keys())
        return super().keys()

    def items(self):
        self.read.update(super().keys())
        return super().items()

    def values(self):
        self.read.update(super().keys())
        return super().values()

    def unread(self):
        return sorted(set(super().keys()) - self.read)
