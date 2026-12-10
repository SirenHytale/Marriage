"""Marriage_HoneymoonBoat_Valentine - the Honeymoon Boat's Valentine dressing (a ConditionalAttachments model).

  python gen_valentine.py   -> Marriage_HoneymoonBoat_Valentine.bbmodel + Textures/Marriage_HoneymoonBoat_Valentine_Texture.png
  then in Blockbench (marriage_art_tools.js): maExport(<bbmodel>) writes the .blockymodel next to it.

Concept: _concepts/valentine/PICK.md (heart bunting, leafy cord carried from direction 2).

Binding: the root node is an EMPTY attachment piece named `Base` (isPiece), the vanilla boat's root node. The client
binds a piece to the parent model's same-named node; the piece's children are placed from that node's BOX CENTER
(pivot + shape offset). The boat's Base pivot is (0, 0, 1.75) with offset (0, 2.75, 0), so the piece's Blockbench
origin is put on (0, 2.75, 1.75) and every position below is written in plain boat model space (the numbers come from
the vanilla model's world-space corners in Blockbench, update8_tools.js u8OpenBlocky). Base is the node the row clips
bob and pitch, and every hull node hangs under it, so the dressing moves with the hull. Nothing is placed in the
oars' sweep: the oarlocks sit at z 2..20 on both rails.

Craft (hytale-model-craft): few shapes, the outline of every heart and leaf is an alpha cut on a 0-thickness
double-sided card; the cord is a chain of slanted 2x2 boxes buried in each other; one texel per unit (the boat is
drawn at scale 2, like its own 128x192 texture).
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_shared"))
from bbgen import Model, ramp, noise, clamp  # noqa: E402

NAME = "Marriage_HoneymoonBoat_Valentine"
BASE_CENTER = (0.0, 2.75, 1.75)

LEAF = [(26, 54, 30), (44, 88, 42), (72, 126, 56), (112, 164, 76), (156, 196, 104)]
ROSE_RED = [(86, 14, 34), (138, 26, 52), (186, 44, 72), (222, 82, 108), (244, 150, 166)]
PINK = [(140, 54, 84), (200, 98, 128), (236, 152, 172), (252, 204, 214)]
GOLD = [(104, 66, 22), (168, 118, 38), (220, 172, 64), (250, 222, 132)]

m = Model(NAME, 96, 64)
m.bone("Base", BASE_CENTER, piece=True)


def heart_cells(w, h):
    """the cells of a chunky heart w x h, j = 0 at the top"""
    if (w, h) == (7, 6):
        rows = [".##.##.", "#######", "#######", ".#####.", "..###..", "...#..."]
        return {(i, j) for j, r in enumerate(rows) for i, ch in enumerate(r) if ch == "#"}
    cells = set()
    r = w / 4.0
    for j in range(h):
        for i in range(w):
            x, y = i + 0.5, j + 0.5
            if (math.hypot(x - r, y - r) <= r + 0.2 or math.hypot(x - 3 * r, y - r) <= r + 0.2
                    or (y >= r and abs(x - w / 2.0) <= (w / 2.0) * (h - y) / (h - r) + 0.25)):
                cells.add((i, j))
    return cells


def swag(name, origin, theta, phi, s0, s1, sag, hearts, nseg=6, drop=1.6):
    """a leafy cord hung on a hull panel: frame origin on the panel's outer top edge, local x along the edge
    (bone turned theta about Y), local y up the panel face (inner bone leaned phi about X), local z out of it."""
    h = m.bone(name + "_Heading", origin, parent="Base", rot=(0, theta, 0))
    b = m.bone(name, origin, parent=h, rot=(phi, 0, 0))
    ox, oy, oz = origin
    zc = 1.0                                                   # cord center: 1 unit off the panel face

    def y_at(s):
        return -drop - sag * math.sin(math.pi * (s - s0) / (s1 - s0))
    pts = [s0 + (s1 - s0) * k / nseg for k in range(nseg + 1)]
    for k in range(nseg):
        sa, sb = pts[k], pts[k + 1]
        ya, yb = y_at(sa), y_at(sb)
        ms, my = (sa + sb) / 2, (ya + yb) / 2
        ln = math.hypot(sb - sa, yb - ya)
        L = math.ceil(ln) + 1                                  # whole-unit length, ends buried in the neighbors
        ang = math.degrees(math.atan2(yb - ya, sb - sa))
        c = (ox + ms, oy + my, oz + zc + (0.15 if k % 2 else 0.0))   # alternate a hair proud: no z-fight where they bury
        m.box(b, f"{name}_Cord{k + 1}", (c[0] - L / 2, c[1] - 1, c[2] - 1), (c[0] + L / 2, c[1] + 1, c[2] + 1), "cord",
              origin=c, rot=(0, 0, ang))
    for n, (t, kind) in enumerate(hearts):
        s = s0 + (s1 - s0) * t
        y = y_at(s) - 0.8
        m.box(b, f"{name}_Heart{n + 1}", (ox + s - 3.5, oy + y - 6, oz + zc + 1.4), (ox + s + 3.5, oy + y, oz + zc + 1.4),
              kind, quad="south")


def rose(name, top, turn=45):
    """a rose on a post top: a bloom box, a bud box, and a cross of two leaf cards under it"""
    x, y, z = top
    b = m.bone(name, (x, y, z), parent="Base", rot=(0, turn, 0))
    m.box(b, name + "_Bloom", (x - 2.5, y - 1, z - 2.5), (x + 2.5, y + 3, z + 2.5), "bloom", hidden=("down",))
    m.box(b, name + "_Bud", (x - 1.5, y + 2.5, z - 1.5), (x + 1.5, y + 3.5, z + 1.5), "bud", hidden=("down",))
    m.box(b, name + "_LeafA", (x - 5, y - 0.4, z - 2), (x + 5, y - 0.4, z + 2), "leaf", quad="up")
    m.box(b, name + "_LeafB", (x - 2, y - 0.6, z - 5), (x + 2, y - 0.6, z + 5), "leafz", quad="up")


# ---------------------------------------------------------------- geometry (boat model space)
HS = (0.2, "heart_pink"), (0.5, "heart_rose"), (0.8, "heart_pink")
HB = (0.17, "heart_rose"), (0.83, "heart_pink")             # bow swags: the dip frames the livery's painted bow heart
# bow panels: outer top edge (4.7, 28.5, 65.9) -> (26.0, 28.5, 35.6), flared 20 degrees
swag("Bow_L", (4.7, 28.5, 65.9), 54.9, 20, 3, 34, 4, HB)
swag("Bow_R", (-26.0, 28.5, 35.6), -54.9, 20, 3, 34, 4, HB)
# rear rails: Side outer top edge x +-26.6, y 29.3, from abaft the aft oarlock (z -1) to the stern post (z -25)
swag("Rail_L", (26.6, 29.3, -1.0), 90, 15, 0, 24, 4, ((0.3, "heart_rose"), (0.7, "heart_pink")), nseg=5)
swag("Rail_R", (-26.6, 29.3, -25.0), -90, 15, 0, 24, 4, ((0.3, "heart_pink"), (0.7, "heart_rose")), nseg=5)
# stern transom: outer top edge z -31.6, between the stern posts
swag("Stern", (19.0, 29.8, -31.6), 180, 3, 0, 38, 5, HS)

# the bow-post heart: a gold stake in the post top and a big heart card facing ahead
bh = m.bone("Bow_Heart", (0, 31.4, 62.5), parent="Base")
m.box(bh, "Bow_Heart_Stake", (-0.5, 29.5, 62.0), (0.5, 32.5, 63.0), "stake", hidden=("down",))
m.box(bh, "Bow_Heart_Card", (-5.5, 32.6, 62.5), (5.5, 42.6, 62.5), "heart_big", quad="south")

rose("Rose_Bow", (0.0, 31.6, 64.8), turn=45)
rose("Rose_Mid_L", (24.4, 31.6, 32.4), turn=30)
rose("Rose_Mid_R", (-24.4, 31.6, 32.4), turn=60)
rose("Rose_Stern_L", (24.5, 31.2, -30.5), turn=15)
rose("Rose_Stern_R", (-24.5, 31.2, -30.5), turn=75)


# ---------------------------------------------------------------- painting
def painter(_v, _p):
    hb = heart_cells(11, 10)
    hs = heart_cells(7, 6)

    def paint(t):
        n = noise(t.x, t.y, 7)
        up = t.N[1]
        if t.part == "cord":
            # a leaf rope: lit top, darker underside, broken by leaf dabs and the odd pink bud
            v = 0.5 + 0.28 * up + 0.12 * n
            if (t.x * 7 + t.y * 3) % 11 == 0:
                v += 0.2
            if (t.x * 5 + t.y * 9) % 29 == 0 and up > -0.3:
                return ramp(PINK, 0.75)
            return ramp(LEAF, v)
        if t.part in ("heart_pink", "heart_rose"):
            if (t.i, t.j) not in hs:
                return None
            cs = PINK if t.part == "heart_pink" else ROSE_RED[2:]
            edge = (t.i + 1, t.j) not in hs or (t.i, t.j + 1) not in hs
            lit = (t.i, t.j) in ((1, 1), (2, 1), (1, 2), (1, 0))
            return ramp(cs, 1.0 if lit else 0.45 if edge else 0.72)
        if t.part == "heart_big":
            if (t.i, t.j) not in hb:
                return None
            edge = any((t.i + a, t.j + b) not in hb for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if edge:
                return ramp(GOLD, 0.85 if (t.i + t.j) < 9 else 0.4)
            if (t.i, t.j) in ((2, 2), (3, 2), (2, 3)):
                return ramp(ROSE_RED, 1.0)
            return ramp(ROSE_RED, 0.5 + 0.3 * (1 - t.j / 10) + 0.06 * n)
        if t.part == "stake":
            return ramp(GOLD, 0.5 + 0.2 * up)
        if t.part == "bloom":
            if t.face == "up":
                # a spiral read from above: dark heart, light petal rims in rings
                cx, cy = (t.w - 1) / 2, (t.h - 1) / 2
                d = max(abs(t.i - cx), abs(t.j - cy))
                return ramp(ROSE_RED, 0.25 if d < 1 else 0.85 - 0.1 * n)
            # sides: overlapping petals, a lit rim on the top row, dark gaps between petals
            if t.j == 0:
                return ramp(ROSE_RED, 0.9)
            if (t.i + t.j) % 3 == 0:
                return ramp(ROSE_RED, 0.3)
            return ramp(ROSE_RED, 0.58 + 0.1 * n - 0.08 * t.j)
        if t.part == "bud":
            return ramp(ROSE_RED, 0.75 if t.face == "up" else 0.5)
        if t.part in ("leaf", "leafz"):
            # two leaves pointing out from the middle, cut in alpha; a midrib texel line
            long_ax, short_ax, L, S = (t.i, t.j, t.w, t.h) if t.part == "leaf" else (t.j, t.i, t.h, t.w)
            u = abs(long_ax + 0.5 - L / 2) / (L / 2)
            half = (S / 2) * math.sin(math.pi * min(1.0, u * 1.05)) + 0.2
            if abs(short_ax + 0.5 - S / 2) > half or u < 0.18:
                return None
            if abs(short_ax + 0.5 - S / 2) < 0.6:
                return ramp(LEAF, 0.25)
            return ramp(LEAF, 0.62 + 0.15 * n)
        return (255, 0, 255)
    return paint


if __name__ == "__main__":
    used = m.layout(pad=1)
    print("texels used", used, "of", m.W * m.H)
    m.write(HERE, {NAME + "_Texture": {}}, painter)
