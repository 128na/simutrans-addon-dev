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
RULE_KEYS = {"match", "plate", *CORNERS}
KEYS = {"root", "path", "kinds", "colors", "glyphs", "symbols", "corners", "plate_scale", "plate_top"}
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
            if "match" not in rule or set(rule) - RULE_KEYS:
                die(f"corners の組は match と {'・'.join(CORNERS)}・plate: {rule}")
            for key in set(rule) - {"match"}:
                for item in self.items(rule[key]):
                    if item.startswith("@") and item[1:] not in self.symbols and item[1:] not in BUILTIN_SYMBOLS:
                        die(f"symbols に無い記号: {item}")
        self.plate_scale = data.get("plate_scale")  # None は pak の倍率
        self.plate_top = data.get("plate_top")  # セルの中の札の上端（画素）。None は AMI と同じ
        for key in ("plate_scale", "plate_top"):
            v = getattr(self, key)
            if v is not None and (type(v) is not int or v < 1):
                die(f"{key} は 1 以上の整数")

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

    def corners(self, name, speed):
        """物の四隅と札の中身 {tl|tr|bl|br|plate: [字か @記号]}。合う組を順に重ね、後の組が勝つ。{speed} は最高速度（無ければ空）"""
        merged = {}
        for rule in self.rules:
            if fnmatch.fnmatchcase(name, rule["match"]):
                merged.update({k: v for k, v in rule.items() if k != "match"})
        out = {}
        for key in (*CORNERS, "plate"):
            items = [i if i.startswith("@") else i.replace("{speed}", speed or "") for i in self.items(merged.get(key))]
            out[key] = [i for i in items if i]
        return out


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
    back = Config(dict(data, kinds={"p_rail_road": "road", "p_rail": "rail"}, root="sub", plate_top=7,
                       symbols={"s": {"rows": ["#"], "color": [1, 2, 3]}},
                       corners=[{"match": "*", "tl": "a", "plate": ["@s", "b"]}]), "base")
    assert back.kind_of("p_rail_road_x") == "road" and back.root == os.path.join("base", "sub") and back.plate_top == 7
    assert back.symbols["s"] == (["#"], [1, 2, 3]) and back.corners("p_rail", None)["plate"] == ["@s", "b"]
    # 見本の設定が読め、dat を設定の path で見つける
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "infra", "rail", "p_rail"))
        open(os.path.join(tmp, "infra", "rail", "p_rail", "p_rail.dat"), "w").close()
        assert len(Config(data, tmp).dats()) == 1
    assert load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "icons_config_sample.json"))
    assert c.kind_of("p_rail") == "rail" and c.kind_of("p_rail_road_x") == "road"
    assert c.file("p_rail_x", ".png") == os.path.join("base", "infra/rail/p_rail_x", "p_rail_x.png")
    assert c.corners("p_rail", "160") == {"tl": ["160"], "tr": [], "bl": [], "br": [], "plate": ["160"]}
    assert c.corners("p_rail_pier", "1") == {"tl": [], "tr": [], "bl": ["@elev"], "br": [], "plate": []}
    assert c.corners("p_rail_depot", None)["tl"] == []
    for bad in (dict(data, typo=1), dict(data, kinds={"p": "none"}), dict(data, corners=[{"match": "*", "tl": "@no"}]),
                dict(data, plate_scale=0), dict(data, glyphs={"A": ["..."]}), dict(data, glyphs={"A": ["#"] * 12}),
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
