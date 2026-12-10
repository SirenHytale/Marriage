"""Treat concepts painted as box-language illustrations (isometric boxes, lit top / mid left / dark right faces,
a light lip on each top edge). Four directions each for the Heart Chocolates and the Rose Wine. No image service was
used (workspace rule): python iso_concepts.py -> chocolates/c1..c4.png, wine/c1..c4.png (then concept.py sheet).
"""
import math, os, subprocess, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
S = 26          # screen px per unit
TILE = os.path.join(HERE, "..", "..", "_shared", "concept_tile.py")


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


class Iso:
    def __init__(self, w=1000, h=900, ox=500, oy=620):
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.ox, self.oy, self.items = ox, oy, []

    def p(self, x, y, z):
        return (self.ox + (x - z) * S * 0.866, self.oy + (x + z) * S * 0.5 - y * S)

    def box(self, x, y, z, w, h, d, top, left=None, right=None, deco=None):
        self.items.append((x + z + y * 0.01 + (w + d) / 2, (x, y, z, w, h, d, top, left, right, deco)))

    def render(self, out):
        for _, (x, y, z, w, h, d, top, left, right, deco) in sorted(self.items, key=lambda t: t[0]):
            left = left or shade(top, 0.78)
            right = right or shade(top, 0.58)
            P = self.p
            T = [P(x, y + h, z), P(x + w, y + h, z), P(x + w, y + h, z + d), P(x, y + h, z + d)]
            L = [P(x, y, z + d), P(x + w, y, z + d), P(x + w, y + h, z + d), P(x, y + h, z + d)]
            R = [P(x + w, y, z), P(x + w, y, z + d), P(x + w, y + h, z + d), P(x + w, y + h, z)]
            self.d.polygon(L, fill=left + (255,))
            self.d.polygon(R, fill=right + (255,))
            self.d.polygon(T, fill=top + (255,))
            self.d.line([T[3], T[0], T[1]], fill=shade(top, 1.18) + (255,), width=3)
            self.d.line([L[0], L[1]], fill=shade(left, 0.6) + (255,), width=2)
            if deco:
                deco(self, x, y, z, w, h, d)
        self.im.save(out)


RED = (196, 40, 66); RED_D = (120, 20, 40); PINK = (240, 150, 170); CHOC = (92, 52, 34); CHOC_L = (140, 88, 56)
GOLD = (222, 176, 70); CREAM = (240, 230, 214); ROSEG = (214, 96, 128); ROSEG_L = (246, 170, 188)
CORK = (176, 132, 86); WICK = (196, 156, 96); GLASS = (226, 200, 214)


def heart_rows(n):
    """widths of a heart seen from above as rows of boxes (staircase): (x0, w) per row, back to front"""
    r = n / 4.0
    rows = []
    for j in range(n):
        y = j + 0.5
        xs = [i for i in range(n) if (math.hypot(i + 0.5 - r, y - r) <= r or math.hypot(i + 0.5 - 3 * r, y - r) <= r
                                      or (y >= r and abs(i + 0.5 - n / 2) <= (n / 2) * (n - y) / (n - r)))]
        rows.append(xs)
    return rows


def heart_box(iso, x, y, z, n, h, top, side=None, step=1):
    for j, xs in enumerate(heart_rows(n)):
        if not xs:
            continue
        runs, start = [], xs[0]
        for a, b in zip(xs, xs[1:] + [None]):
            if b != a + 1:
                runs.append((start, a)); start = b
        for s0, s1 in runs:
            iso.box(x + s0 * step, y, z + j * step, (s1 - s0 + 1) * step, h, step, top, side)


def choc(n):
    iso = Iso()
    if n == 1:      # closed heart box, ribbon cross and bow
        heart_box(iso, -5, 0, -5, 10, 2.5, RED, step=1)
        heart_box(iso, -5.3, 2.5, -5.3, 10, 0.6, shade(RED, 1.1), step=1.06)
        iso.box(-0.5, 3.1, -5, 1, 0.3, 10, PINK); iso.box(-5, 3.1, -0.5, 10, 0.3, 1, PINK)
        iso.box(-1.6, 3.4, -1.2, 1.4, 1.2, 1.2, PINK); iso.box(0.4, 3.4, -1.2, 1.4, 1.2, 1.2, PINK)
        iso.box(-0.4, 3.4, -0.6, 0.8, 0.9, 0.8, shade(PINK, 0.9))
    elif n == 2:    # open heart box: lid leaning behind, chocolates in a tray
        heart_box(iso, -6, 0, -10, 10, 4.5, RED_D)
        heart_box(iso, -5, 0, -3, 10, 2.5, RED)
        for (cx, cz) in ((-3, -1), (-1, -1), (1, -1), (3, -1), (-2, 1), (0, 1), (2, 1), (-1, 3), (1, 3), (0, 5)):
            iso.box(cx - 0.6, 2.5, cz - 0.6, 1.3, 0.8, 1.3, CHOC_L if (cx + cz) % 2 else CHOC)
        iso.box(-5, 2.6, 0.3, 10, 0.2, 0.6, PINK)
    elif n == 3:    # square gift box with a heart on the lid
        iso.box(-4, 0, -4, 8, 3, 8, CREAM)
        iso.box(-4.3, 3, -4.3, 8.6, 1, 8.6, RED)
        heart_box(iso, -2.5, 4, -2.5, 5, 0.3, PINK, step=1)
        iso.box(-0.5, 0, -4.4, 1, 4.1, 8.8, GOLD); iso.box(-4.4, 0, -0.5, 8.8, 4.1, 1, GOLD)
    else:           # gold-rimmed heart tin, stacked chocolates beside it
        heart_box(iso, -5, 0, -5, 10, 2, GOLD)
        heart_box(iso, -4.5, 2, -4.5, 9, 0.6, RED, step=1)
        for k in range(3):
            iso.box(5.6, k * 0.9, 1 + k * 0.2, 1.5, 0.8, 1.5, CHOC if k % 2 else CHOC_L)
    out = os.path.join(HERE, "chocolates", f"_p{n}.png")
    iso.render(out)
    return out


def wine(n):
    iso = Iso(oy=760)
    if n == 1:      # tall slim bottle, ribbon bow at the neck, heart label
        iso.box(-2, 0, -2, 4, 9, 4, ROSEG)
        iso.box(-1.5, 9, -1.5, 3, 1.2, 3, ROSEG_L)
        iso.box(-1, 10.2, -1, 2, 4, 2, ROSEG)
        iso.box(-0.7, 14.2, -0.7, 1.4, 1.5, 1.4, CORK)
        iso.box(-1.2, 11.5, -1.2, 2.4, 0.7, 2.4, RED)
        iso.box(1.2, 10.6, -0.2, 1.4, 1.6, 0.4, RED)
        iso.box(-1.6, 2.5, 2.05, 3.2, 3.5, 0.1, CREAM)
    elif n == 2:    # squat round-shouldered flask, like the vanilla potion
        iso.box(-3, 0, -3, 6, 5, 6, GLASS)
        iso.box(-2.5, 0.5, -2.5, 5, 3.6, 5, ROSEG)
        iso.box(-2, 5, -2, 4, 1, 4, GLASS)
        iso.box(-1, 6, -1, 2, 2.5, 2, GLASS)
        iso.box(-0.8, 8.5, -0.8, 1.6, 1.4, 1.6, CORK)
        iso.box(-1.3, 6.5, -1.3, 2.6, 0.6, 2.6, RED)
    elif n == 3:    # bottle in a wicker sleeve
        iso.box(-2.5, 0, -2.5, 5, 5, 5, WICK)
        iso.box(-2, 5, -2, 4, 3, 4, ROSEG)
        iso.box(-1, 8, -1, 2, 4, 2, ROSEG)
        iso.box(-0.7, 12, -0.7, 1.4, 1.4, 1.4, CORK)
        iso.box(-1.2, 9, -1.2, 2.4, 0.6, 2.4, RED)
    else:           # dark bottle, gold foil cap, big heart label
        iso.box(-2, 0, -2, 4, 8, 4, (110, 34, 60))
        iso.box(-1, 8, -1, 2, 5, 2, (110, 34, 60))
        iso.box(-1.2, 11, -1.2, 2.4, 3, 2.4, GOLD)
        heart_box(iso, -1.5, 2.5, 2.05, 3, 0.1, PINK)
        iso.box(-1.8, 2, 2.05, 3.6, 4, 0.05, CREAM)
    out = os.path.join(HERE, "wine", f"_p{n}.png")
    iso.render(out)
    return out


if __name__ == "__main__":
    for kind, fn, chips in (("chocolates", choc, "#c42842,#782828,#f096aa,#5c3422,#8c5838,#deb046"),
                            ("wine", wine, "#d66080,#f6aabc,#e2c8d6,#b08456,#c42842,#f0e6d6")):
        os.makedirs(os.path.join(HERE, kind), exist_ok=True)
        for n in (1, 2, 3, 4):
            p = fn(n)
            subprocess.run([sys.executable, TILE, os.path.join(HERE, kind, f"c{n}.png"), p, p, chips], check=True,
                           stdout=subprocess.DEVNULL)
    print("ok")
