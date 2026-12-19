import sys, os
from PIL import Image, ImageDraw, ImageFont
# AMI の約束: 256px のセル（タイルの中心はセルの (128,128)）、dat のオフセット -64,-32、makeobj は pak256
out = sys.argv[1]
C = 256
GROUP_COL = [(40,160,60),(60,90,200),(220,180,30),(200,60,60)]
img = Image.new("RGB", (C*8, C*5), (231,255,255))
d = ImageDraw.Draw(img)
try:
    f = ImageFont.truetype("arial.ttf", 34); f2 = ImageFont.truetype("arial.ttf", 16)
except Exception:
    f = ImageFont.load_default(34); f2 = ImageFont.load_default(16)
for g in range(4):
    for k in range(8):
        x0, y0 = k*C, g*C
        cx, cy = x0+128, y0+128
        d.rectangle([cx-30, cy-94, cx+30, cy-66], fill=GROUP_COL[g], outline=(0,0,0))
        d.text((cx, cy-80), str(k), font=f, fill=(255,255,255), anchor="mm", stroke_width=1, stroke_fill=(0,0,0))
        d.line([cx, cy-66, cx, cy], fill=(0,0,0), width=2)
        d.polygon([(cx, cy-32), (cx+63, cy), (cx, cy+31), (cx-63, cy)], outline=(255,0,255))
        d.text((cx, cy-106), f"g{g}", font=f2, fill=(0,0,0), anchor="mm")
d.rectangle([4, 4*C+4, 60, 4*C+60], fill=(40,160,60))
d.rectangle([C+4, 4*C+4, C+60, 4*C+60], fill=(40,160,60))
img.save(os.path.join(out, "tltest.png"))
lines = ["obj=roadsign", "name=ami824_tl_test", "copyright=test", "waytype=road", "min_speed=0", "cost=500", "maintenance=0", "intro_year=1900", "icon=> tltest.4.0", "cursor=tltest.4.1,-64,-32"]
for g in range(4):
    for k in range(8):
        lines.append(f"image[{g*8+k}]=tltest.{g}.{k},-64,-32")
open(os.path.join(out, "tltest.dat"), "w", encoding="utf8").write("\n".join(lines) + "\n")
