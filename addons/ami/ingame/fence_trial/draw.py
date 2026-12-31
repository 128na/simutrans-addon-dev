# #2083: 空港の外周の柵の試し（仮の絵）。配る物ではなく、src/ は変えない。
# 使い方（addons/ami で）: python -X utf8 ingame/fence_trial/draw.py → work/2083/pak/*.pak（makeobj pak256）
# 案 A = 1x1 の飾りの建物（ami_trial_fence_*。c = 升の真ん中を通る線、e = 升の辺の内側を通る線）
# 案 B = 今の落石防護柵の、道の曲がりの升を埋める way-object（ami_trial_rockfall_corner。src のシートの合成）
import os
import subprocess

from PIL import Image, ImageDraw

BG = (231, 255, 255)
OUT = "work/2083/pak"
MESH, RAIL, POST, POST_LIT = (132, 141, 144), (196, 202, 204), (92, 100, 104), (176, 184, 186)
BASE, BASE_DARK, SNOW = (180, 182, 176), (134, 136, 132), (238, 238, 248)
H, ARM = 16, 3           # 網の高さと、その上の有刺鉄線までの高さ（画素）
E = 0.44                 # 辺の版の線の位置（升の中心 0、辺 0.5）

N, EA, S, W = (0, -0.5), (0.5, 0), (0, 0.5), (-0.5, 0)
MID = (0, 0)


def scr(p):
    a, b = p
    return (128 + (a - b) * 64, 127.5 + (a + b) * 32)


def segment(d, p, q, snow, posts):
    (x0, y0), (x1, y1) = scr(p), scr(q)
    if x1 < x0:
        (x0, y0), (x1, y1) = (x1, y1), (x0, y0)
    xs = range(int(round(x0)), int(round(x1)))
    for x in xs:
        y = int(round(y0 + (y1 - y0) * (x + 0.5 - x0) / (x1 - x0)))
        for h in range(2, H):
            if (x + h) % 4 == 0 or (x - h) % 4 == 0:
                d.point((x, y - h), MESH)
        d.point((x, y - H), SNOW if snow else RAIL)
        if x % 2 == 0:
            d.point((x, y - H - ARM), SNOW if snow else MESH)
        d.point((x, y), BASE_DARK)
        d.point((x, y - 1), SNOW if snow else BASE)
    for t in posts:
        x, y = (int(round(v)) for v in scr((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)))
        d.line((x, y - H - ARM, x, y), POST)
        d.line((x - 1, y - H, x - 1, y - 1), POST_LIT)
        if snow:
            d.point((x, y - H - ARM - 1), SNOW)


def cell(segs, snow):
    im = Image.new("RGB", (256, 256), BG)
    d = ImageDraw.Draw(im)
    for p, q, posts in sorted(segs, key=lambda s: s[0][0] + s[0][1] + s[1][0] + s[1][1]):
        segment(d, p, q, snow, posts)
    return im


FULL = [0.125, 0.375, 0.625, 0.875]     # 升をまたいで柱の間隔がそろう


def arm(to):
    return (MID, to, [0.0, 0.5])


NW, NE, SE, SW = (-E, -E), (E, -E), (E, E), (-E, E)
EDGE = {"n": ((-0.5, -E), (0.5, -E), FULL), "e": ((E, -0.5), (E, 0.5), FULL),
        "s": ((-0.5, E), (0.5, E), FULL), "w": ((-E, -0.5), (-E, 0.5), FULL)}
# 角: 辺の線を角で止める（2 本の辺の版。直線の版の線と同じ位置）
CORNER = {"nw": [(NW, (0.5, -E), [0.0, 0.33, 0.66]), (NW, (-E, 0.5), [0.0, 0.33, 0.66])],
          "ne": [(NE, (-0.5, -E), [0.0, 0.33, 0.66]), (NE, (E, 0.5), [0.0, 0.33, 0.66])],
          "se": [(SE, (E, -0.5), [0.0, 0.33, 0.66]), (SE, (-0.5, E), [0.0, 0.33, 0.66])],
          "sw": [(SW, (0.5, E), [0.0, 0.33, 0.66]), (SW, (-E, -0.5), [0.0, 0.33, 0.66])]}
# 向き 0〜3 の中身。本体は地図を 90 度回すと向きの番号を絵の回りと逆に進めるので、反時計回り（N→W→S→E）に並べる
OBJS = {
    "c_straight": [[arm(W), arm(EA)], [arm(N), arm(S)], [arm(W), arm(EA)], [arm(N), arm(S)]],
    "c_corner": [[arm(N), arm(EA)], [arm(W), arm(N)], [arm(S), arm(W)], [arm(EA), arm(S)]],
    "c_end": [[arm(N)], [arm(W)], [arm(S)], [arm(EA)]],
    "e_straight": [[EDGE[k]] for k in "nwse"],
    "e_corner": [CORNER[k] for k in ("nw", "sw", "se", "ne")],
}


def head(name, obj):
    return f"obj={obj}\nname={name}\ncopyright=AMI trial\nintro_year=1900\nintro_month=1\nretire_year=2999\nretire_month=1\n"


def build(name, sheet, dat):
    sheet.save(f"{OUT}/{name}.png")
    with open(f"{OUT}/{name}.dat", "w", encoding="utf-8", newline="\n") as f:
        f.write(dat)
    r = subprocess.run(["makeobj", "pak256", f"{name}.pak", f"{name}.dat"], cwd=OUT, capture_output=True)
    if r.returncode or not os.path.exists(f"{OUT}/{name}.pak"):
        raise SystemExit(r.stdout.decode(errors="replace") + r.stderr.decode(errors="replace"))


def buildings():
    for key, layouts in OBJS.items():
        name = "ami_trial_fence_" + key
        sheet = Image.new("RGB", (1024, 512), BG)
        dat = head(name, "building") + ("type=cur\ndims=1,1,4\npassengers=0\nchance=0\nnoconstruction=1\nneeds_ground=1\n"
                                        "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic\ncost=100\n")
        for i, segs in enumerate(layouts):
            for season in (0, 1):
                sheet.paste(cell(segs, season), (i * 256, season * 256))
                dat += f"backimage[{i}][0][0][0][0][{season}]={name}.{season}.{i},-64,-32\n"
        build(name, sheet, dat)


def rockfall_corner():
    """道の曲がり（ne・nw・se・sw）の外側の 2 辺に、直線の落石防護柵の絵を重ねる"""
    back = Image.open("src/ami_wall_road_rockfall_back.png").convert("RGB")
    front = Image.open("src/ami_wall_road_rockfall_front.png").convert("RGB")

    def pick(im, row, col):
        return im.crop((col * 256, row * 256, (col + 1) * 256, (row + 1) * 256))

    def over(*cells):
        out = Image.new("RGB", (256, 256), BG)
        for c in cells:
            mask = Image.new("1", c.size)
            mask.putdata([p != BG for p in c.getdata()])
            out.paste(c, (0, 0), mask)
        return out

    # 列 2 = ns、列 3 = ew。行 0 = 奥の絵（back の版）、行 4 = 手前の絵（front の版）
    west, north = pick(back, 0, 2), pick(back, 0, 3)
    east, south = pick(front, 4, 2), pick(front, 4, 3)
    corners = {"ne": ([west], [south]), "nw": ([], [east, south]), "se": ([north, west], []), "sw": ([north], [east])}
    name = "ami_trial_rockfall_corner"
    dat = head(name, "way-object") + "waytype=road\nown_waytype=road\ncost=100\nmaintenance=0\ntopspeed=1000\n"
    dat += f"icon=> {name}.2.0\ncursor={name}.2.0,-64,-32\n"
    sheet = Image.new("RGB", (1024, 768), BG)          # 行 0 = 奥、1 = 手前、2 = アイコン
    for i, (key, (b, f)) in enumerate(corners.items()):
        if b:
            sheet.paste(over(*b), (i * 256, 0))
            dat += f"backimage[{key}]={name}.0.{i},-64,-32\nbackdiagonal[{key}]={name}.0.{i},-64,-32\n"
        if f:
            sheet.paste(over(*f), (i * 256, 256))
            dat += f"frontimage[{key}]={name}.1.{i},-64,-32\nfrontdiagonal[{key}]={name}.1.{i},-64,-32\n"
    sheet.paste(over(west, south), (0, 512))
    build(name, sheet, dat)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    buildings()
    rockfall_corner()
    print("ok", sorted(f for f in os.listdir(OUT) if f.endswith(".pak")))
