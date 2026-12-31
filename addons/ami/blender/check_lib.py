"""AMI の検査（check_*.py）が共通で使う物: dat の読み・セルの参照・PNG の読み・offset・セルの digest（#303）。
検査の中身（何を落とすか）は各 check_*.py に置き、ここには「読む」物だけを置く。同じ物を 2 本の検査が別々に持たない。
"""
import glob
import hashlib
import os
import random
import re
import struct
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # アドオンのディレクトリ
sys.path.append(os.path.join(HERE, "..", "..", "tools", "blender"))
import sheet_settings  # noqa: E402  pak の大きさ（環境変数 SHEET_PAK_SIZE。既定は pak128。256 は pak256 が使う大きさ。ADR 0067）
from donor_dat import DONOR_DAT  # noqa: E402  分岐の追加画像の提供用の dat の名前。配る物を見る検査は除く

try:
    from PIL import Image  # あれば PNG を速く読む（CI は pip install Pillow）。無ければ read_rows_pure。Blender の Python には無い
except ImportError:
    Image = None

SCALE = sheet_settings.SCALE  # pak128 に対する倍率。検査の対象は src/（AMI は pak128 専用。ADR 0067）
SRC = os.path.join(HERE, "src" + sheet_settings.SUFFIX)
CELL = 256 * SCALE  # 1 セルの画素数（pak128 は 256、256 は 512）
# 道具のカーソル（cursor=）を置く絵より上げる画素数。本体が地面より 4 × タイルの幅 / 64 下げて描くので、その分上げてマスの枠に重ねる（#1411）。
# 標識・信号（roadsign）は本家と同じく上げない。blender/ami_dat.py が上げ、checks/check_icons.py が確かめる
CURSOR_RAISE = 8 * SCALE
TRANSPARENT = (231, 255, 255)
REF = re.compile(r"^>?\s*([A-Za-z0-9_\-]+)\.(\d+)\.(\d+)\s*(?:,|$)")
REF_OFFSET = re.compile(r"^>?\s*[A-Za-z0-9_\-]+\.\d+\.\d+\s*(?:,\s*(-?\d+)\s*,\s*(-?\d+))?\s*(?:,|$)")  # セルの後の offset（無ければ None, None）


# ---------------------------------------------------------------- dat
# dat の行の読みは dat_blocks の 1 か所（#303・#421）。物ごとの dict でよい検査は read_dats を使う。read_dats は 1 つの塊の同じキーを
# 後の値で上書きするので、--- を忘れて 2 つの物が続いた dat は 1 つの物に見える。それで見落とす検査（物を数える・名前を全部拾う）は
# dat_blocks の並びを自分で見る


def dat_files(src):
    """src の dat のパス（名前順）。分岐の追加画像の提供用 DONOR_DAT を除く: 配る物を見る検査は、提供用の物をこの 1 つの除き方で外す（#422）"""
    return [p for p in sorted(glob.glob(os.path.join(src, "*.dat"))) if os.path.basename(p) != DONOR_DAT]


def dat_blocks(path):
    """dat を - で始まる行（---）で分けた塊の並び。塊は行の順の (キー, 値)。前後の空白を落とした行を最初の = で分けただけで、
    キーの大文字・= の前後の空白は呼ぶ側が扱う。空行・# の行・= の無い行は入れない。空の塊も残す（最初の塊は最初の区切りより前）"""
    blocks = [[]]
    with open(path, encoding="utf8") as f:
        lines = f.read().splitlines()
    for line in lines:
        line = line.strip()
        if line.startswith("-"):
            blocks.append([])
        elif line and not line.startswith("#") and "=" in line:
            blocks[-1].append(tuple(line.split("=", 1)))
    return blocks


def is_hidden_way(keys):
    """道具の一覧に出ない道（前の版の温泉街の橋の道 #1594・ロープウェイの旧い支柱の way-object #1675・手順の道具が敷く誘導路の片側版と滑走路の端の脇の道 #1982・角の先の道 #2013。icon が無い）か。ほかの道のアイコンの付け忘れを飛ばさないよう名前も見て、
    版を配る前の比べで前の版の dat（アイコンのある道）を飛ばさないよう icon も見る。keys はキーが小文字の {キー: 値}。
    新しく敷けないので、敷いて確かめる道具と、遊ぶ人向けの一覧は飛ばす"""
    hidden = {"way": ("ami_sidewalk_bridge_", "ami_taxiway_large_apron_side", "ami_runway_shoulder_gap_",
                      "ami_runway_shoulder_tip_", "ami_taxiway_shoulder_corner_",
                      "ami_taxiway_shoulder_jog_", "ami_taxiway_shoulder_acute_bare_"),
              "way-object": "ami_ropeway_tower_"}.get(keys.get("obj"))
    return hidden is not None and "icon" not in keys and keys.get("name", "").startswith(hidden)


def read_dats(src):
    """src の dat を読み、物ごとに {name, obj, waytype, file, keys: {キー: 値}} を返す。1 つのファイルに --- で分けて複数の物が入ってよい。
    キーは小文字にし、キーと値の前後の空白は落とす"""
    objs = []
    for path in sorted(glob.glob(os.path.join(src, "*.dat"))):
        for pairs in dat_blocks(path):
            block = {k.strip().lower(): v.strip() for k, v in pairs}
            if block:
                objs.append(dict(name=block.get("name", "?"), obj=block.get("obj"), waytype=block.get("waytype"),
                                 file=os.path.basename(path), keys=block))
    return objs


def drop_missing(src, objs):
    """環境変数 CHECK_SKIP_MISSING=1 のとき、絵のシート（dat のセルの参照が指す PNG）が src に無い物を除く。除いた物の数も返す。
    描いた分だけを検査したいときに使う（シートが全部そろった手元と CI では付けない）"""
    if not os.environ.get("CHECK_SKIP_MISSING"):
        return objs, 0
    kept = [o for o in objs
            if all(os.path.exists(os.path.join(src, cell[0] + ".png")) for cell in (cell_of(v) for v in o["keys"].values()) if cell)]
    return kept, len(objs) - len(kept)


def cell_of(value):
    m = REF.match(value)
    return (m.group(1), int(m.group(2)), int(m.group(3))) if m else None


def fmt(cell):
    return "%s.%d.%d" % cell


# ---------------------------------------------------------------- png（8bit RGB か RGBA・インターレースなしだけ。RGBA はアルファを捨てて RGB で返す）
# RGBA はチューブのカバーのシートだけ（半透明のガラス。#443）。透明な画素は #E7FFFF（アルファ 0）で書くので、アルファを捨てても空のセルは同じに見分けられる
# 読みは 2 つ: Pillow があれば read_rows_pil（速い）、無ければ read_rows_pure（標準ライブラリだけ）。弾く PNG は png_header の 1 か所で決め、
# 返す画素は同じ（check_lib.py --self-test が突き合わせる。#744）
def png_header(path, head):
    """PNG の先頭（署名と IHDR。29 バイト以上）から (w, h, 1 画素のバイト数) を返す。読めない形の PNG は SystemExit"""
    if head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        raise SystemExit(f"PNG でない: {path}")
    w, h, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", head[16:29])
    if depth != 8 or ctype not in (2, 6) or interlace != 0:  # Pillow は 16bit を 8bit に落として黙って通すので、IHDR を自分で見る
        raise SystemExit(f"8bit RGB か RGBA・インターレースなしの PNG でない（読めない）: {path} depth={depth} color={ctype} interlace={interlace}")
    return w, h, 3 if ctype == 2 else 4


def read_rows(path, nrows):
    """PNG の上から nrows 行を、行ごとの bytearray（RGB）で返す。幅・高さも返す"""
    return (read_rows_pure if Image is None else read_rows_pil)(path, nrows)


def read_rows_pil(path, nrows):
    """read_rows の Pillow の読み"""
    with open(path, "rb") as f:
        w, h, _ = png_header(path, f.read(29))
    with Image.open(path) as im:
        nrows = min(nrows, h)
        data = memoryview(im.convert("RGB").tobytes())  # RGBA はアルファを捨てるだけ（合成しない）
    stride = w * 3
    return w, h, [bytearray(data[y * stride:(y + 1) * stride]) for y in range(nrows)]


def read_rows_pure(path, nrows):
    """read_rows の純 Python の読み（PNG の行のフィルタを自分で解く）"""
    with open(path, "rb") as f:
        data = f.read()
    w, h, bpp = png_header(path, data[:29])
    pos, idat = 8, []
    while pos < len(data):
        n, typ = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        pos += 12 + n
        if typ == b"IDAT":
            idat.append(body)
        elif typ == b"IEND":
            break
    nrows = min(nrows, h)
    stride = w * bpp
    raw = zlib.decompressobj().decompress(b"".join(idat), (stride + 1) * nrows)
    prev = bytearray(stride)
    rows = []
    for y in range(nrows):
        off = y * (stride + 1)
        f = raw[off]
        line = bytearray(raw[off + 1:off + 1 + stride])
        if f == 1:  # Sub
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif f == 2:  # Up
            line = bytearray((a + b) & 255 for a, b in zip(line, prev))
        elif f == 3:  # Average
            for i in range(stride):
                line[i] = (line[i] + ((line[i - bpp] if i >= bpp else 0) + prev[i]) // 2) & 255
        elif f == 4:  # Paeth
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        elif f != 0:
            raise SystemExit(f"PNG の行のフィルタが分からない: {path} 行 {y} フィルタ {f}")
        prev = line
        if bpp == 4:  # アルファを捨てて RGB にする
            rgb = bytearray(w * 3)
            rgb[0::3], rgb[1::3], rgb[2::3] = line[0::4], line[1::4], line[2::4]
            line = rgb
        rows.append(line)
    return w, h, rows


def png_size(path):
    """PNG の幅・高さ（IHDR だけ読む）"""
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit(f"PNG でない: {path}")
    return struct.unpack(">II", head[16:24])


def size_error(path, w, h):
    """シートの大きさ w x h がセルの大きさ CELL の倍数でなければ、その文を返す（別の大きさのシート。128 のシートを 256 で検査した、など。
    セルの切りが全部ずれて、ほかの検査が分かりにくい文で落ちる）。倍数なら None"""
    if w % CELL or h % CELL:
        return f"シート {os.path.basename(path)} の大きさ {w}x{h} が、セルの大きさ {CELL}px の倍数でない（SHEET_PAK_SIZE と合わないシート）"
    return None


def offset_of(value):
    """セルの参照の offset（x, y）。無ければ None"""
    m = REF_OFFSET.match(value)
    return None if not m or m.group(1) is None else (int(m.group(1)), int(m.group(2)))


_OPAQUE = [bytes(0 if v == t else 1 for v in range(256)) for t in TRANSPARENT]  # R・G・B ごとの「透明の値でなければ 1」の表


def opaque_mask(line):
    """RGB の並びの 1 行を、画素ごとの bytes（透明でなければ 1・透明なら 0）にする。画素を 1 つずつ見るより速い（#1158）"""
    v = 0
    for i, table in enumerate(_OPAQUE):
        v |= int.from_bytes(line[i::3].translate(table), "big")
    return v.to_bytes(len(line) // 3, "big")


def cell_digest(rows, row, col):
    """read_rows の行（RGB）から、セル (row, col) の画素を上の行から並べた sha256（blender/icons.py の cell_digest と同じ並び。控えを読む側（check_icons・check_crossing）の共通の 1 か所）"""
    h = hashlib.sha256()
    for y in range(row * CELL, (row + 1) * CELL):
        h.update(bytes(rows[y][col * CELL * 3:(col + 1) * CELL * 3]))
    return h.hexdigest()


# ---------------------------------------------------------------- 自己テスト
def _write_png(path, w, h, ctype, pixels, depth=8, interlace=0):
    """pixels（行ごとの bytes）を、行ごとにフィルタ 0〜4 を順に使った PNG にする（圧縮する側の Pillow にはフィルタを選ばせられない）"""
    bpp = {0: 1, 2: 3, 3: 1, 6: 4}[ctype] * (depth // 8)
    raw, prev = bytearray(), bytes(w * bpp)
    for y, line in enumerate(pixels):
        kind = y % 5
        raw.append(kind)
        for i, v in enumerate(line):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            p = a + b - c
            paeth = a if abs(p - a) <= abs(p - b) and abs(p - a) <= abs(p - c) else b if abs(p - b) <= abs(p - c) else c
            raw.append((v - (0, a, b, (a + b) // 2, paeth)[kind]) & 255)
        prev = line

    def chunk(typ, body):
        return struct.pack(">I", len(body)) + typ + body + struct.pack(">I", zlib.crc32(typ + body))

    z = zlib.compress(bytes(raw))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, depth, ctype, 0, 0, interlace))
                + chunk(b"IDAT", z[:7]) + chunk(b"IDAT", z[7:]) + chunk(b"IEND", b""))  # IDAT は分かれていてよい


def self_test():
    readers = [read_rows_pure] + ([] if Image is None else [read_rows_pil])
    errors = []
    w, h = 13, 12
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "t.png")
        for ctype, bpp in ((2, 3), (6, 4)):
            rnd = random.Random(744)
            pixels = [bytes(rnd.choice((0, 1, 127, 128, 254, 255, rnd.randrange(256))) for _ in range(w * bpp)) for _ in range(h)]
            _write_png(path, w, h, ctype, pixels)
            rgb = [bytearray(b for i, b in enumerate(line) if bpp == 3 or i % 4 != 3) for line in pixels]  # アルファ（0 も混ざる）は捨てる
            for read in readers:
                for nrows in (1, 7, h, h + 5):
                    got = read(path, nrows)
                    if got != (w, h, rgb[:nrows]) or not all(type(r) is bytearray for r in got[2]):
                        errors.append(f"{read.__name__}: color={ctype} nrows={nrows} の画素が違う")
        for label, kw in (("16bit", dict(ctype=2, depth=16)), ("グレースケール", dict(ctype=0)),
                          ("パレット", dict(ctype=3)), ("インターレース", dict(ctype=2, interlace=1)), ("PNG でない", None)):
            if kw is None:
                with open(path, "wb") as f:
                    f.write(b"GIF89a" + bytes(40))
            else:
                size = w * {0: 1, 2: 3, 3: 1}[kw["ctype"]] * (kw.get("depth", 8) // 8)
                _write_png(path, w, h, pixels=[bytes(size)] * h, **kw)
            for read in readers:
                try:
                    read(path, h)
                    errors.append(f"{read.__name__}: {label} の PNG を弾かなかった")
                except SystemExit:
                    pass
    for e in errors:
        print(e)
    if errors:
        raise SystemExit(1)
    print("check_lib の PNG の読みの自己テスト: OK（" + "・".join(r.__name__ for r in readers) + "）")


if __name__ == "__main__":
    if sys.argv[1:] != ["--self-test"]:
        raise SystemExit("使い方: python -X utf8 blender/check_lib.py --self-test")
    self_test()
