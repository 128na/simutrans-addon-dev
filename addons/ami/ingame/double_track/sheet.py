"""撮ったコマを一覧にする。使い方: python -X utf8 sheet.py <出力> <glob>... [--cols N] [--scale S] [--crop x0,y0,x1,y1]"""
import glob
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

args, opt = [], {"cols": "4", "scale": "1", "crop": "0,42,704,540"}
it = iter(sys.argv[1:])
for a in it:
    if a.startswith("--"):
        opt[a[2:]] = next(it)
    else:
        args.append(a)
out, pats = args[0], args[1:]
files = [f for p in pats for f in sorted(glob.glob(p))]
box = tuple(int(v) for v in opt["crop"].split(","))
s, cols = float(opt["scale"]), int(opt["cols"])
w, h = int((box[2] - box[0]) * s), int((box[3] - box[1]) * s)
font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 14)
sheet = Image.new("RGB", (w * cols, (h + 20) * ((len(files) + cols - 1) // cols)), "white")
dr = ImageDraw.Draw(sheet)
for i, f in enumerate(files):
    x, y = (i % cols) * w, (i // cols) * (h + 20)
    sheet.paste(Image.open(f).convert("RGB").crop(box).resize((w, h), Image.NEAREST), (x, y + 20))
    dr.text((x + 4, y + 1), Path(f).stem, fill="black", font=font)
sheet.save(out)
print(len(files), sheet.size)
