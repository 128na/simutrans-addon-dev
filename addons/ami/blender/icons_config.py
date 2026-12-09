"""icons.py を AMI の外の物（pak256 など）に使うための設定（#532。Blender を使わない）。

環境変数 ICONS_CONFIG に JSON のファイルを渡すと、icons.py は AMI の src/ と決まりの代わりに、この設定を使う。
無ければ何も変わらない。キーと書き方は docs/objects/icons.md の「ほかのアドオンから使う」。

    python -X utf8 blender/icons_config.py    自己テスト
"""
import fnmatch
import glob
import json
import os
import tempfile

CORNERS = ("tl", "tr", "bl", "br")
MATCH_KEYS = ("match", "dat")  # 組を当てる条件
RULE_KEYS = {*MATCH_KEYS, "color", "under", "speed_of", "plate", *CORNERS}
KEYS = {"root", "path", "kinds", "colors", "glyphs", "symbols", "corners"}
BUILTIN_SYMBOLS = ("elev", "tunnel", "bridge", "bolt")  # 形は icons.py の STRUCT・BOLT


def die(msg):
    raise SystemExit(f"[icon] 設定: {msg}")


MAX_ROWS = 11  # 形の高さの上限（稲妻と同じ。札の高さ 14 と縁取りに収まる）


def _rows(key, rows):
    """ドットの形 ["#.#", ...]（# が点）"""
    if not isinstance(rows, list) or not all(isinstance(r, str) for r in rows) or not any("#" in r for r in rows):
        die(f"{key} は、# を点にした文字列の並び")
    if len(rows) > MAX_ROWS:
        die(f"{key} は {MAX_ROWS} 行まで")


def _color(key, v):
    if not isinstance(v, list) or len(v) != 3 or not all(type(x) is int and 0 <= x <= 255 for x in v):
        die(f"{key} は [r, g, b]（0〜255）")


class Config:
    def __init__(self, data, base):
        """data は JSON の中身、base は設定のファイルのあるディレクトリ"""
        if not isinstance(data, dict) or set(data) - KEYS:
            die(f"知らないキー: {' '.join(sorted(set(data) - KEYS))}" if isinstance(data, dict) else "JSON のオブジェクトにする")
        missing = {"path", "kinds", "colors", "corners"} - set(data)
        if missing:
            die(f"要るキーが無い: {' '.join(sorted(missing))}")
        self.root = os.path.normpath(os.path.join(base, data.get("root", ".")))
        self.path = data["path"]
        if "{name}" not in self.path:
            die("path には {name} が要る（例 infra/{kind}/{name}）")
        self.kinds = data["kinds"]
        self.colors = data["colors"]
        for kind in self.kinds.values():
            if kind not in self.colors:
                die(f"colors に無い種類: {kind}")
        for kind, pair in self.colors.items():
            if not isinstance(pair, list) or len(pair) != 2:
                die(f"colors.{kind} は [左上の [r, g, b], 右下の [r, g, b]]")
            for c in pair:
                _color(f"colors.{kind}", c)
        self.glyphs = data.get("glyphs", {})
        for ch, rows in self.glyphs.items():
            if len(ch) != 1:
                die(f"glyphs のキーは 1 字: {ch}")
            _rows(f"glyphs.{ch}", rows)
        self.symbols = {}  # 名前 → (行の並び, 色か None)
        for name, v in data.get("symbols", {}).items():
            if isinstance(v, dict) and set(v) - {"rows", "color"}:
                die(f"symbols.{name} の知らないキー: {' '.join(sorted(set(v) - {'rows', 'color'}))}")
            rows, color = (v.get("rows"), v.get("color")) if isinstance(v, dict) else (v, None)
            _rows(f"symbols.{name}", rows)
            if color is not None:
                _color(f"symbols.{name}.color", color)
            self.symbols[name] = (rows, color)
        self.rules = data["corners"]
        for rule in self.rules:
            if not set(rule) & set(MATCH_KEYS) or set(rule) - RULE_KEYS:
                die(f"corners の組は match か dat と、{'・'.join(sorted(RULE_KEYS - set(MATCH_KEYS)))}: {rule}")
            if "color" in rule and rule["color"] not in self.colors:
                die(f"colors に無い色: {rule['color']}")
            if "dat" in rule and not (isinstance(rule["dat"], dict) and all(isinstance(v, str) for v in rule["dat"].values())):
                die(f"dat は {{キー: 値の模様}}: {rule}")
            if not all(isinstance(rule[k], str) for k in ("under", "speed_of") if rule.get(k) is not None):
                die(f"under・speed_of は物の名前 1 つ: {rule}")
            for key in set(rule) & {*CORNERS, "plate"}:
                for item in self.items(rule[key]):
                    if item.startswith("@") and item[1:] not in self.symbols and item[1:] not in BUILTIN_SYMBOLS:
                        die(f"symbols に無い記号: {item}")

    @staticmethod
    def items(value):
        """隅の中身（文字列・その並び・null）を並びにする"""
        if value is None:
            return []
        out = [value] if isinstance(value, str) else value
        if not isinstance(out, list) or not all(isinstance(v, str) for v in out):
            die(f"隅の中身は文字列かその並び: {value}")
        return out

    def kind_of(self, name):
        """名前の頭（_ の区切り）が最も長く合う種類"""
        hits = [p for p in self.kinds if name == p or name.startswith(p + "_")]
        if not hits:
            die(f"kinds のどの頭にも合わない名前: {name}")
        return self.kinds[max(hits, key=len)]

    def file(self, name, suffix):
        """物（シート）の名前から導くファイルのパス"""
        return os.path.join(self.root, self.path.format(kind=self.kind_of(name), name=name), name + suffix)

    def dats(self):
        return sorted(glob.glob(os.path.join(self.root, self.path.format(kind="*", name="*"), "*.dat")))

    def resolve(self, d, dats):
        """物（dat の中身 d）の四隅・札・色・下に敷く物。合う組を順に重ね、後の組が勝つ。
        dats は名前 → dat の中身。{speed} は dat の topspeed（speed_of があればその物の topspeed。無ければ空）"""
        name = d["name"]
        merged = {}
        for rule in self.rules:
            if fnmatch.fnmatchcase(name, rule.get("match", "*")) and \
                    all(k.lower() in d and fnmatch.fnmatchcase(d[k.lower()], v) for k, v in rule.get("dat", {}).items()):
                merged.update({k: v for k, v in rule.items() if k not in MATCH_KEYS})
        for key in ("under", "speed_of"):
            if merged.get(key) and merged[key] not in dats:
                die(f"{name} の {key} の物の dat が無い: {merged[key]}")
        speed = (dats[merged["speed_of"]] if merged.get("speed_of") else d).get("topspeed", "")
        corners = {}
        for key in (*CORNERS, "plate"):
            items = [i if i.startswith("@") else i.replace("{speed}", speed) for i in self.items(merged.get(key))]
            corners[key] = [i for i in items if i]
        return dict(corners=corners, way=merged.get("color") or self.kind_of(name), under=merged.get("under"))


def load(path):
    """path が空なら None"""
    if not path:
        return None
    with open(path, encoding="utf-8-sig") as f:
        return Config(json.load(f), os.path.dirname(os.path.abspath(path)))


def self_test():
    data = {"path": "infra/{kind}/{name}", "kinds": {"p_rail": "rail", "p_rail_road": "road"},
            "colors": {"rail": [[0, 0, 0], [1, 1, 1]], "road": [[2, 2, 2], [3, 3, 3]]},
            "corners": [{"match": "p_*", "tl": "{speed}", "plate": "{speed}"},
                        {"match": "*_pier", "tl": None, "bl": "@elev", "plate": None}]}
    c = Config(data, "base")
    # 最長の頭が勝つ（並びの順に寄らない）。札は左上と別の中身にできる
    back = Config(dict(data, kinds={"p_rail_road": "road", "p_rail": "rail"}, root="sub",
                       symbols={"s": {"rows": ["#"], "color": [1, 2, 3]}},
                       corners=[{"match": "*", "tl": "a", "plate": ["@s", "b"]}]), "base")
    assert back.kind_of("p_rail_road_x") == "road" and back.root == os.path.join("base", "sub")
    assert back.symbols["s"] == (["#"], [1, 2, 3]) and back.resolve({"name": "p_rail"}, {})["corners"]["plate"] == ["@s", "b"]
    # dat の値で当てる・色を替える・下に敷く物と速度を借りる物
    by_dat = Config(dict(data, corners=[
        {"match": "*", "tl": "{speed}"},
        {"dat": {"obj": "way-object", "Own_Waytype": "electrified*"}, "color": "road", "under": "p_bed", "speed_of": "p_rail",
         "plate": ["@bolt", "{speed}"]}]), "base")
    wire = {"name": "p_rail_wire", "obj": "way-object", "own_waytype": "electrified_track", "topspeed": "90"}
    got = by_dat.resolve(wire, {"p_rail": {"topspeed": "160"}, "p_bed": {"topspeed": "50"}})
    assert got == {"corners": {"tl": ["160"], "tr": [], "bl": [], "br": [], "plate": ["@bolt", "160"]},
                   "way": "road", "under": "p_bed"}, got
    plain = by_dat.resolve({"name": "p_rail_x", "obj": "way", "topspeed": "40"}, {})
    assert plain["corners"]["tl"] == ["40"] and plain["way"] == "rail" and plain["under"] is None
    # dat の条件は全部が合うときだけ。match と dat の両方がある組は両方が要る。無い物を借りると止まる
    assert by_dat.resolve(dict(wire, own_waytype="x"), {})["under"] is None
    both = Config(dict(data, corners=[{"match": "*_pier", "dat": {"obj": "way"}, "tl": "P"}]), "base")
    assert both.resolve({"name": "p_rail", "obj": "way"}, {})["corners"]["tl"] == []
    assert both.resolve({"name": "p_rail_pier", "obj": "way"}, {})["corners"]["tl"] == ["P"]
    try:
        by_dat.resolve(wire, {"p_rail": {}})
    except SystemExit:
        pass
    else:
        raise AssertionError("under の物が無いのに止まらない")
    # 見本の設定が読め、dat を設定の path で見つける
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "infra", "rail", "p_rail"))
        open(os.path.join(tmp, "infra", "rail", "p_rail", "p_rail.dat"), "w").close()
        assert len(Config(data, tmp).dats()) == 1
    assert load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "icons_config_sample.json"))
    assert c.kind_of("p_rail") == "rail" and c.kind_of("p_rail_road_x") == "road"
    assert c.file("p_rail_x", ".png") == os.path.join("base", "infra/rail/p_rail_x", "p_rail_x.png")
    def corners(name, speed=None):
        return c.resolve({"name": name, **({"topspeed": speed} if speed else {})}, {})["corners"]

    assert corners("p_rail", "160") == {"tl": ["160"], "tr": [], "bl": [], "br": [], "plate": ["160"]}
    assert corners("p_rail_pier", "1") == {"tl": [], "tr": [], "bl": ["@elev"], "br": [], "plate": []}
    assert corners("p_rail_depot")["tl"] == []
    for bad in (dict(data, typo=1), dict(data, kinds={"p": "none"}), dict(data, corners=[{"match": "*", "tl": "@no"}]),
                dict(data, corners=[{"tl": "a"}]), dict(data, corners=[{"match": "*", "color": "none"}]),
                dict(data, plate_scale=2), dict(data, glyphs={"A": ["..."]}), dict(data, glyphs={"A": ["#"] * 12}),
                dict(data, symbols={"s": {"rows": ["#"], "colour": [0, 0, 0]}}),
                dict(data, colors=dict(data["colors"], rail=[[0, 0, 256], [0, 0, 0]]))):
        try:
            Config(bad, ".")
        except SystemExit:
            continue
        raise AssertionError(f"止まらない: {bad}")
    for name in ("p_canal", "p_railx"):
        try:
            c.kind_of(name)
        except SystemExit:
            continue
        raise AssertionError(f"止まらない: {name}")
    print("icons_config: ok")


if __name__ == "__main__":
    self_test()
