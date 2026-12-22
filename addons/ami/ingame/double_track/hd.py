import json
from PIL import Image
r = [json.loads(l) for l in open("diag2/log.jsonl")]
rows = []
for o in (8, 13):
    def gap(x):
        a, b = x["pos"][0], x["pos"][1]
        return (abs(((a[0] - a[1]) - (b[0] - b[1])) - 3), abs((a[0] + b[0]) / 2 - 38))

    m = sorted([x for x in r if x["file"].startswith(f"o{o:02d}_meet")], key=gap)
    f = m[0]["file"]; print(o, f, m[0]["pos"])
    c = Image.open("diag2/" + f).convert("RGB").crop((160, 252, 480, 492))
    c.save(f"crops/o{o:02d}_hdiagmeet_1x.png")
    for q, (x, y) in enumerate([(0, 0), (1, 0), (0, 1), (1, 1)]):
        c.crop((x * 160, y * 120, (x + 1) * 160, (y + 1) * 120)).resize((960, 720), Image.NEAREST).save(f"crops/o{o:02d}_hdiagmeet_q{q+1}.png")
    rows.append(c.resize((1280, 960), Image.NEAREST))
S = Image.new("RGB", (1280, 1920), "white")
for i, c in enumerate(rows):
    S.paste(c, (0, i * 960))
S.save("hdiag_view.png")
