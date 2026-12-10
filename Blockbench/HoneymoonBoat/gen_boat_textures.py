"""Marriage_HoneymoonBoat - the Honeymoon Boat's two liveries, painted on the VANILLA boat's UVs.

  python gen_boat_textures.py            -> Textures/Marriage_HoneymoonBoat_Texture.png       (128 x 192, Boat.blockymodel)
                                            Textures/Marriage_HoneymoonBoat_Held_Texture.png  (128 x 128, Boat_Held.blockymodel)
  python gen_boat_textures.py concepts   -> _concepts/livery/c1..c4 textures (the four concept directions)

Adapted from Cultivation/Blockbench/Items/SpiritBoat/gen_boat_textures.py (same method, same face rects):
every vanilla wood texel is mapped by luminance through a white-paint ramp, so the planks, grain, seams and the
artists' own shading stay under the paint; alpha is copied untouched (asserted). Iron rivets become gold.
Rose paint is laid over the same luminance, so the plank seams run through it too.

Face rects (boat_faces.json; Blockbench import of the vanilla model, update8_tools.js u8DumpFaces) - only rects that
no other face shares are painted with motifs (the inner hull rect (53,66)-(113,95) is shared with the seat underside
and the posts' down faces, so it only gets the white paint):
  (0,0)-(60,29)    outer side planks, Side_R/L south; u = 0 at the bow end, v = 0 at the gunwale
  (0,30)-(37,59)   outer bow panels, Front_Side_R/L south; u = 37 is the bow tip (diagonal cut), v = 0 at the gunwale
  (45,107)-(109,111) gunwale tops (Side up, Front_Side up) and the stern's back face (Back south)
  (61,0)-(106,29)  stern deck (Back up)
  post end caps    (37,113,44,120) (110,102,117,109) (117,101,126,110) (119,113,128,122)
"""
import colorsys, math, os, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".hytale-source-release", "0.8.0-pre.8",
                                     "HytaleAssets", "Common", "Items", "Vehicles"))

# white paint: seams stay a warm grey-brown, lights stop at warm ivory (never pure white)
PAINT = [(92, 74, 78), (146, 130, 134), (192, 181, 180), (222, 214, 210), (238, 232, 226), (248, 244, 237)]
ROSE = [(96, 30, 52), (156, 56, 84), (204, 94, 122), (232, 142, 160), (246, 190, 198)]
GOLD = [(104, 66, 22), (168, 118, 38), (220, 172, 64), (250, 222, 132)]
WOOD_OAR = [(70, 44, 30), (112, 72, 46), (150, 104, 66), (186, 140, 96)]


def ramp(cs, v):
    v = min(1.0, max(0.0, v)) * (len(cs) - 1)
    i = min(len(cs) - 2, int(v))
    t = v - i
    return tuple(int(round(cs[i][k] + (cs[i + 1][k] - cs[i][k]) * t)) for k in range(3))


def lum(c):
    return (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255.0


def heart_mask(w, h):
    """texel classes of a chunky heart w x h: 'o' outline, 'f' fill, 'h' highlight (upper-left lobe)"""
    cells = set()
    r = w / 4.0
    for j in range(h):
        for i in range(w):
            x, y = i + 0.5, j + 0.5
            inside = (math.hypot(x - r, y - r) <= r + 0.15 or math.hypot(x - 3 * r, y - r) <= r + 0.15)
            if y >= r and abs(x - w / 2.0) <= (w / 2.0) * (h - y) / (h - r) + 0.2:
                inside = True
            if inside:
                cells.add((i, j))
    out = {}
    for (i, j) in cells:
        edge = any((i + a, j + b) not in cells for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        out[(i, j)] = "o" if edge else "f"
    hi = [(int(r * 0.55) + 1, int(r * 0.6) + 1), (int(r * 0.55) + 2, int(r * 0.6) + 1), (int(r * 0.55) + 1, int(r * 0.6) + 2)]
    for c in hi:
        if out.get(c) == "f":
            out[c] = "h"
    return out


class Painter:
    def __init__(self, src_name):
        self.src = Image.open(os.path.join(SNAP, src_name)).convert("RGBA")
        self.W, self.H = self.src.size
        self.out = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        s, o = self.src.load(), self.out.load()
        self.s, self.o = s, o
        W, H = self.W, self.H
        lums = sorted(lum(s[x, y]) for y in range(H) for x in range(W) if s[x, y][3] > 0)
        self.lo, self.hi = lums[int(len(lums) * 0.02)], lums[int(len(lums) * 0.985)]
        self.v = {}
        for y in range(H):
            for x in range(W):
                r, g, b, a = s[x, y]
                if a == 0:
                    continue
                h, sat, val = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
                v = min(1.0, max(0.0, (lum((r, g, b)) - self.lo) / (self.hi - self.lo)))
                self.v[x, y] = v
                if x > 106 and y < 30:
                    o[x, y] = (r, g, b, a)                        # the shell decal (unused by the model): vanilla
                elif 0.18 < h < 0.45 and sat > 0.35:
                    o[x, y] = (r, g, b, a)                        # the seaweed decal (unused): vanilla
                elif sat < 0.36:
                    o[x, y] = ramp(GOLD, 0.25 + 1.5 * (val - 0.3)) + (a,)   # grey iron rivets -> gold
                else:
                    o[x, y] = ramp(PAINT, 0.05 + 0.95 * v ** 0.45) + (a,)
        self.rivet = {(x, y) for (x, y) in self.v if colorsys.rgb_to_hsv(*[c / 255 for c in s[x, y][:3]])[1] < 0.36
                      and not (x > 106 and y < 30)}

    def put(self, x, y, c):
        if 0 <= x < self.W and 0 <= y < self.H and self.o[x, y][3] > 0:
            self.o[x, y] = tuple(c) + (self.o[x, y][3],)

    def paint(self, cs, x, y, base, k=0.55):
        """lay paint of ramp cs over texel (x, y), keeping the plank luminance under it"""
        if (x, y) in self.v and (x, y) not in self.rivet:
            self.put(x, y, ramp(cs, base + k * (self.v[x, y] - 0.55)))

    def band(self, cs, x0, x1, y0, y1, base=0.62, lip=True, seam=True, wear=0):
        """a painted band: lit 1-texel lip on its top row, warm dark seam under its bottom row"""
        for y in range(y0, y1):
            for x in range(x0, x1):
                b = base + (0.16 if (lip and y == y0) else 0) - (0.1 if y == y1 - 1 else 0)
                if wear and ((x * 13 + y * 7) % wear == 0):
                    continue                                       # a chipped texel: the white shows through
                self.paint(cs, x, y, b)
        if seam:
            for x in range(x0, x1):
                if (x, y1) in self.v:
                    self.paint(PAINT, x, y1, 0.18)

    def heart(self, x0, y0, w, h, fill=ROSE, line=GOLD):
        m = heart_mask(w, h)
        for (i, j), ch in m.items():
            x, y = x0 + i, y0 + j
            if ch == "o":
                lit = (i + j) < (w + h) / 2.6
                self.put(x, y, ramp(line, 0.85 if lit else 0.45))
            elif ch == "h":
                self.put(x, y, ramp(fill, 1.0))
            else:
                self.put(x, y, ramp(fill, 0.55 + 0.25 * (1 - j / h) + (0.06 if (i * 5 + j * 3) % 7 == 0 else 0)))
        for (i, j), ch in m.items():                               # a carved shadow under the heart
            if (i, j + 1) not in m:
                if (x0 + i, y0 + j + 1) in self.v:
                    self.paint(PAINT, x0 + i, y0 + j + 1, 0.25)

    def gold_rect(self, x0, y0, x1, y1, base=0.35, k=0.5):
        for y in range(y0, y1):
            for x in range(x0, x1):
                if (x, y) in self.v:
                    self.put(x, y, ramp(GOLD, base + k * self.v[x, y]))

    def caps(self, boss=ROSE):
        """post end caps: a gold frame with a rose boss"""
        for (x0, y0, x1, y1) in ((110, 102, 117, 109), (37, 113, 44, 120), (117, 101, 126, 110), (119, 113, 128, 122)):
            cx, cy = (x0 + x1 - 1) / 2, (y0 + y1 - 1) / 2
            for y in range(y0, y1):
                for x in range(x0, x1):
                    edge = x in (x0, x1 - 1) or y in (y0, y1 - 1)
                    if abs(x - cx) <= 1 and abs(y - cy) <= 1:
                        self.put(x, y, ramp(boss, 0.9 if (x <= cx and y <= cy) else 0.5))
                    else:
                        self.put(x, y, ramp(GOLD, 0.32 if edge else 0.66 + (0.08 if (x * 3 + y * 5) % 7 == 0 else 0)))

    def oars(self):
        """oar shafts and blades stay warm wood (vanilla oars, slightly honeyed), so the hull reads painted"""
        if self.H <= 128:
            return
        for y in range(128, self.H):
            for x in range(self.W):
                if (x, y) in self.v:
                    self.put(x, y, ramp(WOOD_OAR, 0.1 + 0.9 * self.v[x, y]))


    def deck(self):
        """floorboards and seat tops stay honey wood (varnished, not painted): a third material inside the white hull"""
        for (x0, y0, x1, y1) in ((0, 64, 35, 125), (0, 156, 35, 180), (38, 31, 80, 55)):
            for y in range(y0, min(y1, self.H)):
                for x in range(x0, x1):
                    if (x, y) in self.v and (x, y) not in self.rivet:
                        self.put(x, y, ramp(WOOD_OAR, 0.2 + 0.85 * self.v[x, y]))


# ------------------------------------------------------------------ the four concept directions
def d1_waterline(p):
    """white hull, rose lower hull (waterline stripe) under a gold pinstripe, gold gunwale, heart on the bow"""
    p.band(ROSE, 0, 60, 21, 29, base=0.6)
    p.band(ROSE, 0, 37, 21, 29, base=0.6)
    p.gold_rect(0, 20, 60, 21, 0.5, 0.4)
    p.gold_rect(0, 20, 37, 21, 0.5, 0.4)
    p.band(GOLD, 0, 60, 0, 2, base=0.55)
    p.band(GOLD, 0, 37, 0, 2, base=0.55)
    p.gold_rect(45, 107, 109, 111, 0.4, 0.45)
    p.heart(13, 36, 11, 10)
    p.caps()
    p.oars()


def d2_gunwale(p):
    """white hull, a broad rose gunwale band and rose rail tops, gold pinstripe under it, gold caps, gold-lined heart"""
    p.band(ROSE, 0, 60, 0, 4, base=0.6)
    p.band(ROSE, 0, 37, 0, 4, base=0.6)
    p.gold_rect(0, 4, 60, 5, 0.5, 0.4)
    p.gold_rect(0, 4, 37, 5, 0.5, 0.4)
    for y in range(107, 111):
        for x in range(45, 109):
            p.paint(ROSE, x, y, 0.62 + (0.15 if y == 107 else 0))
    p.heart(12, 37, 13, 12)                                    # the bigger bow heart carried over from direction 3
    p.caps(boss=ROSE)
    p.oars()
    p.deck()


def d3_hearts(p):
    """white hull, rose rails, a row of small rose hearts along the side planks, a big heart on the bow"""
    for y in range(107, 111):
        for x in range(45, 109):
            p.paint(ROSE, x, y, 0.62 + (0.15 if y == 107 else 0))
    p.band(ROSE, 0, 60, 0, 2, base=0.6)
    p.band(ROSE, 0, 37, 0, 2, base=0.6)
    for i, x in enumerate(range(6, 56, 10)):
        p.heart(x, 11 + (i % 2), 7, 6, line=ROSE)
    p.heart(12, 35, 13, 12)
    p.caps()
    p.oars()


def d4_ribbon(p):
    """white hull, gold gunwale, a rose ribbon swag along the sides, a gold-framed heart medallion on the bow"""
    p.band(GOLD, 0, 60, 0, 2, base=0.55)
    p.band(GOLD, 0, 37, 0, 2, base=0.55)
    p.gold_rect(45, 107, 109, 111, 0.4, 0.45)
    for x in range(60):                                        # two swags hanging between three tie points
        t = (x % 30) / 30.0
        yc = 4 + 7 * math.sin(math.pi * t)
        for y in range(int(yc), int(yc) + 3):
            p.paint(ROSE, x, y, 0.75 if y == int(yc) else 0.55)
        if (x, int(yc) + 3) in p.v:
            p.paint(PAINT, x, int(yc) + 3, 0.22)
    for x0 in (0, 29, 57):                                     # small bow knots at the tie points
        for (i, j) in ((0, 2), (1, 3), (2, 2), (-1, 3), (1, 4), (0, 5), (2, 5)):
            p.paint(ROSE, x0 + i, j, 0.85 if j < 4 else 0.45)
    for y in range(34, 49):                                    # gold medallion frame on the bow panel
        for x in range(11, 26):
            if x in (11, 25) or y in (34, 48):
                p.put(x, y, ramp(GOLD, 0.8 if (x == 11 or y == 34) else 0.4))
    p.heart(13, 36, 11, 10, line=ROSE)
    p.caps()
    p.oars()


DIRECTIONS = {1: d1_waterline, 2: d2_gunwale, 3: d3_hearts, 4: d4_ribbon}
CHOSEN = 2                                                     # recorded in _concepts/livery/PICK.md


def build(src_name, fn):
    p = Painter(src_name)
    fn(p)
    assert p.src.getchannel("A").tobytes() == p.out.getchannel("A").tobytes(), "alpha must match vanilla exactly"
    return p.out


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "concepts":
        d = os.path.join(HERE, "_concepts", "livery", "textures")
        os.makedirs(d, exist_ok=True)
        for n, fn in DIRECTIONS.items():
            build("Boat_Texture.png", fn).save(os.path.join(d, f"c{n}.png"))
            print("concept", n, fn.__name__)
    else:
        os.makedirs(os.path.join(HERE, "Textures"), exist_ok=True)
        for src_name, dst in (("Boat_Texture.png", "Marriage_HoneymoonBoat_Texture.png"),
                              ("Boat_Held_Texture.png", "Marriage_HoneymoonBoat_Held_Texture.png")):
            out = build(src_name, DIRECTIONS[CHOSEN])
            out.save(os.path.join(HERE, "Textures", dst))
            print(dst, out.size, "alpha identical to vanilla")
