"""Valentine garland concepts: four directions overpainted on the real Honeymoon Boat render (box language: chunky
texel squares, lit top-left edges, dark lower-right edges). No image service was used (workspace rule)."""
import math, os, subprocess, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..", "..", "_review", "boat_0_bowq.png")
T = 4                                   # screen px per texel at this framing
ROSE = [(96, 20, 44), (168, 36, 70), (214, 70, 100), (240, 130, 150)]
PINK = [(150, 60, 90), (214, 110, 140), (246, 170, 188), (255, 220, 226)]
LEAF = [(30, 62, 30), (52, 100, 44), (86, 140, 60), (130, 178, 86)]
GOLD = [(104, 66, 22), (168, 118, 38), (220, 172, 64), (250, 222, 132)]
ROPE = [(110, 74, 50), (160, 116, 78), (204, 164, 116)]
RIB = [(120, 30, 60), (190, 60, 100), (236, 120, 150)]


class P:
    def __init__(self):
        self.im = Image.open(BASE).convert("RGBA")
        self.d = ImageDraw.Draw(self.im)

    def sq(self, x, y, c, s=T):
        x, y = int(round(x / T) * T), int(round(y / T) * T)
        self.d.rectangle([x, y, x + s - 1, y + s - 1], fill=c + (255,))

    def blob(self, cx, cy, r, ramp):
        for j in range(-r, r + 1):
            for i in range(-r, r + 1):
                if i * i + j * j <= r * r + r:
                    k = 3 if (i + j) < -r * 0.6 else 2 if (i + j) < 0 else 1 if (i + j) < r * 0.8 else 0
                    self.sq(cx + i * T, cy + j * T, ramp[min(k, len(ramp) - 1)])

    def heart(self, cx, cy, n, ramp, line=None):
        r = n / 4.0
        for j in range(n):
            for i in range(n):
                x, y = i + 0.5, j + 0.5
                ins = math.hypot(x - r, y - r) <= r or math.hypot(x - 3 * r, y - r) <= r or \
                    (y >= r and abs(x - n / 2) <= (n / 2) * (n - y) / (n - r))
                if ins:
                    k = 3 if (i < n * 0.35 and j < n * 0.4) else 2 if j < n * 0.55 else 1
                    self.sq(cx + (i - n / 2) * T, cy + (j - n / 2) * T, ramp[k])
        if line:
            pass

    def rope(self, p0, p1, sag, ramp, w=1):
        pts = []
        for k in range(41):
            t = k / 40
            x = p0[0] + (p1[0] - p0[0]) * t
            y = p0[1] + (p1[1] - p0[1]) * t + sag * math.sin(math.pi * t)
            pts.append((x, y))
            for q in range(w):
                self.sq(x, y + q * T, ramp[1] if q else ramp[2])
        return pts

    def rose(self, cx, cy):
        for (dx, dy) in ((-2, 1), (2, 1), (0, 2)):
            self.sq(cx + dx * T, cy + dy * T, LEAF[2])
        self.blob(cx, cy, 2, ROSE)
        self.sq(cx, cy - T, ROSE[3])

    def save(self, n):
        self.im.save(os.path.join(HERE, f"_overpaint_{n}.png"))


BOWPOST, MIDN, STERNN, MIDF, STERNF = (45, 258), (225, 253), (437, 178), (80, 185), (290, 112)


def c1():                       # heart bunting
    p = P()
    for a, b in ((BOWPOST, MIDN), (MIDN, STERNN), (BOWPOST, MIDF), (MIDF, STERNF)):
        pts = p.rope((a[0], a[1] + 12), (b[0], b[1] + 12), 26, ROPE)
        for t in (0.2, 0.4, 0.6, 0.8):
            x, y = pts[int(t * 40)]
            p.heart(x, y + 14, 5, PINK if t in (0.2, 0.6) else ROSE)
    p.heart(BOWPOST[0], BOWPOST[1] - 30, 9, ROSE)
    for q in (MIDN, STERNN, MIDF, STERNF):
        p.rose(q[0], q[1] - 6)
    p.save(1)


def c2():                       # rose vine garland
    p = P()
    for a, b in ((BOWPOST, MIDN), (MIDN, STERNN), (BOWPOST, MIDF), (MIDF, STERNF)):
        pts = p.rope((a[0], a[1] + 8), (b[0], b[1] + 8), 18, LEAF, w=2)
        for k in range(3, 40, 4):
            x, y = pts[k]
            p.sq(x - T, y - T, LEAF[3]); p.sq(x + T, y + T * 2, LEAF[0])
        for t in (0.15, 0.4, 0.65, 0.9):
            x, y = pts[int(t * 40)]
            p.rose(x, y + 2)
    p.heart(BOWPOST[0], BOWPOST[1] - 24, 7, ROSE)
    p.save(2)


def c3():                       # heart arch over the bow
    p = P()
    a, b = MIDN, MIDF
    for k in range(25):
        t = k / 24
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t - 120 * math.sin(math.pi * t)
        p.sq(x, y, LEAF[2]); p.sq(x + T, y, LEAF[1])
        if k % 4 == 0:
            p.heart(x, y - 6, 5, ROSE if k % 8 else PINK)
    p.heart((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 136, 11, ROSE)
    for q in (MIDN, MIDF):
        p.rose(q[0] - 8, q[1] - 4); p.rose(q[0] + 10, q[1])
    p.save(3)


def c4():                       # ribbon streamers + bow heart flag
    p = P()
    p.rope((BOWPOST[0] + 4, BOWPOST[1] - 70), (BOWPOST[0] + 4, BOWPOST[1] - 4), 0, ROPE)
    for j in range(8):
        for i in range(10):
            p.sq(BOWPOST[0] + 8 + i * T, BOWPOST[1] - 70 + j * T + (i * T) // 6, PINK[1 if j > 4 else 2])
    p.heart(BOWPOST[0] + 28, BOWPOST[1] - 56, 5, ROSE)
    for q in (STERNN, STERNF):
        for s in range(2):
            for k in range(22):
                p.sq(q[0] + 6 + k * T * 0.9, q[1] + 4 + s * 10 + 8 * math.sin(k / 3 + s), RIB[1 + (k % 2)])
        p.rose(q[0], q[1] - 6)
    for q in (MIDN, MIDF):
        p.rose(q[0], q[1] - 6)
    p.save(4)


if __name__ == "__main__":
    for f in (c1, c2, c3, c4):
        f()
    print("painted 4")
