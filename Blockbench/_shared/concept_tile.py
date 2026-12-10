"""Compose one concept image (cN.png) from a large view, a smaller second view and palette chips.

    python concept_tile.py <out.png> <big.png> <small.png> <#hex,#hex,...> [title]
Backdrop is the concept sheets' dark slate radial; no text is drawn on the image (concept rule: no labels).
"""
import sys
from PIL import Image, ImageDraw

out, big, small, chips = sys.argv[1:5]
W, H = 1536, 1024
bg = Image.new("RGBA", (W, H))
d = ImageDraw.Draw(bg)
for r in range(900, 0, -6):
    t = r / 900
    c = tuple(int(a * (1 - t) + b * t) for a, b in zip((59, 69, 88), (21, 26, 36)))
    d.ellipse([W * 0.42 - r * 1.3, H * 0.42 - r, W * 0.42 + r * 1.3, H * 0.42 + r], fill=c + (255,))
def place(path, box):
    im = Image.open(path).convert("RGBA")
    px = im.load()
    bgc = px[0, 0]
    if bgc[3] == 255:                                   # key out a flat render background
        im = im.copy(); q = im.load()
        for y in range(im.height):
            for x in range(im.width):
                if q[x, y][:3] == bgc[:3]:
                    q[x, y] = (0, 0, 0, 0)
    bb = im.getbbox()
    im = im.crop(bb)
    s = min(box[2] / im.width, box[3] / im.height)
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.NEAREST)
    bg.alpha_composite(im, (box[0] + (box[2] - im.width) // 2, box[1] + (box[3] - im.height) // 2))
place(big, (40, 40, 1000, 900))
place(small, (1040, 300, 460, 460))
for i, h in enumerate(chips.split(",")):
    h = h.lstrip("#")
    c = tuple(int(h[k:k + 2], 16) for k in (0, 2, 4))
    d.rectangle([70 + i * 56, 930, 70 + i * 56 + 44, 974], fill=c + (255,), outline=(10, 10, 14, 255), width=2)
bg.convert("RGB").save(out)
print("OK", out)
