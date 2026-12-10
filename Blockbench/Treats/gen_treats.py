"""Marriage treats: the Heart Chocolates box and the Rose Wine bottle (held items, eaten / drunk).

  python gen_treats.py -> Marriage_HeartChocolates.bbmodel + Textures/Marriage_HeartChocolates_Texture.png
                          Marriage_RoseWine.bbmodel        + Textures/Marriage_RoseWine_Texture.png
  then in Blockbench (Marriage/Blockbench/_shared/marriage_art_tools.js): maExport(<bbmodel>) for each.

Concepts: _concepts/chocolates/PICK.md (open heart box, ribbon from 1), _concepts/wine/PICK.md (slim bottle, gold foil
from 4). Rig as vanilla held items (Cultivation SpiritGourd, vanilla Pie / Potion): an EMPTY `R-Attachment` piece at
the origin, geometry in a plain child bone, bottom at y 0. One texel per unit, like vanilla food (Cheese 64x32 for
10x14x12 parts) and potions (32x64).
Shading follows the painter's 3D position (bbgen): a top-left light, a lit lip on top edges, a dark seam at the base.
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_shared"))
from bbgen import Model, ramp, noise, clamp, dot, norm  # noqa: E402

BOXRED = [(84, 14, 34), (132, 24, 50), (180, 40, 66), (214, 72, 96), (240, 130, 150)]
LINING = [(176, 90, 120), (222, 140, 166), (244, 186, 204), (255, 226, 234)]
CHOC_D = [(36, 18, 12), (62, 34, 22), (92, 54, 34), (122, 78, 50)]
CHOC_M = [(84, 48, 28), (124, 78, 46), (160, 110, 70), (196, 146, 98)]
RIBBON = [(150, 60, 96), (206, 106, 140), (240, 164, 188), (255, 216, 228)]
GOLD = [(104, 66, 22), (168, 118, 38), (220, 172, 64), (250, 222, 132)]
WINE = [(70, 16, 34), (120, 30, 58), (176, 60, 92), (220, 112, 140), (246, 180, 196)]
GLASS = [(140, 92, 112), (190, 140, 160), (224, 186, 200), (244, 222, 230)]   # rose-tinted glass
CORK = [(104, 70, 42), (150, 106, 66), (192, 148, 98), (222, 186, 136)]
RED = [(96, 16, 30), (150, 28, 46), (198, 46, 66), (232, 96, 112)]
CREAM = [(170, 150, 128), (214, 198, 176), (238, 228, 210), (250, 244, 232)]
LIGHT = norm((-0.45, 0.8, 0.4))


def lit(t):
    """0..1 diffuse from a top-left-front light, by the face normal"""
    return 0.5 + 0.5 * dot(t.N, LIGHT)


def heart_cells(w, h):
    cells = set()
    r = w / 4.0
    for j in range(h):
        for i in range(w):
            x, y = i + 0.5, j + 0.5
            if (math.hypot(x - r, y - r) <= r + 0.2 or math.hypot(x - 3 * r, y - r) <= r + 0.2
                    or (y >= r and abs(x - w / 2.0) <= (w / 2.0) * (h - y) / (h - r) + 0.25)):
                cells.add((i, j))
    return cells


# ======================================================================== Heart Chocolates
# The heart, seen from above, in a bone turned 45 degrees about Y (local u, v): an 8x8 body whose (-u, +v) corner is
# the point (it lands on +Z), and two lobes on its +u and -v edges, each a 3x7 box rounded by a 1x4 box.
HEART_RECTS = (("Body", (-4, -4, 4, 4)), ("LobeU", (4, -3.5, 7, 3.5)), ("LobeU2", (7, -2, 8, 2)),
               ("LobeV", (-3.5, -7, 3.5, -4)), ("LobeV2", (-2, -8, 2, -7)))
C45 = math.cos(math.radians(45))


def in_heart(u, v):
    return any(u0 <= u < u1 and v0 <= v < v1 for _, (u0, v0, u1, v1) in HEART_RECTS)


def heart_boxes(m, bone, y0, h, part, pre):
    ox, _, oz = m.groups[bone]["origin"]
    for name, (u0, v0, u1, v1) in HEART_RECTS:
        m.box(bone, pre + name, (ox + u0, y0, oz + v0), (ox + u1, y0 + h, oz + v1), part)


def build_chocolates():
    m = Model("Marriage_HeartChocolates", 64, 32)
    m.bone("R-Attachment", (0, 0, 0), piece=True)
    m.bone("Item", (0, 0, 0), "R-Attachment")
    m.bone("Box", (0, 0, 1.5), "Item", rot=(0, 45, 0))
    heart_boxes(m, "Box", 0, 4, "box", "Box_")
    # chocolates set into the open top, proud by 1-2: a 3x3 grid in the body, one in each lobe
    spots = [(u, v) for u in (-2.6, 0, 2.6) for v in (-2.6, 0, 2.6)] + [(5.5, 0), (0, -5.5)]
    for k, (u, v) in enumerate(spots, 1):
        kind = "choc_pink" if (u, v) == (0, 0) else "choc_m" if k % 3 == 1 else "choc_d"
        hgt = 1 if k in (2, 6, 7) else 0           # proud of the box top by 1.5 or 0.5 (the rest sits in the box)
        m.box("Box", f"Choc{k}", (u - 1, 3.5, 1.5 + v - 1), (u + 1, 3.5 + hgt + 1, 1.5 + v + 1), kind, hidden=("down",))
    # the lid: the same heart, 1 thick, hinged at the back and opened past upright, so its lining faces the viewer
    m.bone("Lid", (0, 4, -5.2), "Item", rot=(-104, 0, 0))
    m.bone("LidHeart", (0, 4, 0.0), "Lid", rot=(0, 225, 0))      # turned round: its point at the hinge, so the
                                                                 # open lid stands as an upright heart
    heart_boxes(m, "LidHeart", 4, 1, "lid", "Lid_")
    # a ribbon bow on the heart's point (front, +Z): a knot, two loop cards, two tails
    m.bone("Bow", (0, 2.5, 7.4), "Item")
    m.box("Bow", "Bow_Knot", (-1, 1.5, 7.0), (1, 3.5, 8.0), "knot")
    m.box("Bow", "Bow_LoopL", (-4, 1.0, 7.6), (-1, 4.0, 7.6), "loop", quad="south")
    m.box("Bow", "Bow_LoopR", (1, 1.0, 7.6), (4, 4.0, 7.6), "loopr", quad="south")
    m.box("Bow", "Bow_Tails", (-2, 0, 7.55), (2, 2, 7.55), "tails", quad="south")   # above y 0: the box also stands as a placed block
    return m


def heart_uv(L, oz=1.5):
    """the heart-frame (u, v) of an unrotated model-space point (the box heart is centered on z 1.5, the lid on 0)"""
    return L[0], L[2] - oz


def heart_view(L, oz=0.0):
    """(x', z') after the 45-degree turn: the heart's own upright frame, point toward +z'"""
    u, v = heart_uv(L, oz)
    return C45 * (u + v), C45 * (v - u)


def chocolates_painter(_v, _p):
    hc = heart_cells(7, 6)

    def paint(t):
        L = lit(t)
        n = noise(t.x, t.y, 4)
        top = t.face == "up"
        if t.part == "box":
            if top:
                # the open top: a dark red paper floor, a lit rim along the heart's outline (not along box seams)
                u, v = heart_uv(t.L)
                rim = any(not in_heart(u + a, v + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                return ramp(BOXRED, 0.88 if rim else 0.18 + 0.05 * n)
            if t.face == "down":
                return ramp(BOXRED, 0.15)
            if t.j == 0:                                           # a gold lip on the top row
                return ramp(GOLD, 0.35 + 0.55 * L)
            if t.j == t.h - 1:                                     # a dark seam at the base
                return ramp(BOXRED, 0.12 + 0.2 * L)
            return ramp(BOXRED, 0.25 + 0.6 * L + 0.05 * n)
        if t.part == "lid":
            xv, zv = heart_view(t.L)
            if t.face == "down":
                # the lining: pink satin, a rose heart printed upright as the open lid is seen (point toward the hinge;
                # the lid is turned 225 degrees, so the hinge side is the heart's own +z')
                ci, cj = int(math.floor(3.5 - xv)), int(math.floor(zv + 3.0))
                if (ci, cj) in hc:
                    return ramp(BOXRED, 0.55 + (0.3 if (ci, cj) in ((1, 1), (2, 1)) else 0))
                return ramp(LINING, 0.5 + 0.04 * zv + 0.09 * math.sin(xv * 1.4) + 0.04 * n)   # satin folds
            if top:
                if abs(xv) < 1.0:                                  # the ribbon band over the lid
                    return ramp(RIBBON, 0.55 + 0.2 * L)
                return ramp(BOXRED, 0.35 + 0.4 * L + 0.05 * n)
            return ramp(GOLD, 0.35 + 0.55 * L)
        if t.part in ("choc_d", "choc_m", "choc_pink"):
            cs = CHOC_M if t.part == "choc_m" else CHOC_D
            if top:
                if (t.i, t.j) == (0, 0):
                    return ramp(cs, 0.95)
                if (t.i, t.j) == (1, 1):
                    return ramp(RIBBON, 0.75) if t.part == "choc_pink" else ramp(cs, 0.4)
                return ramp(cs, 0.72)
            return ramp(cs, 0.15 + 0.6 * L) if t.j < t.h - 1 or t.h == 1 else ramp(cs, 0.1)
        if t.part == "knot":
            return ramp(RIBBON, 0.3 + 0.65 * L)
        if t.part in ("loop", "loopr"):
            i = t.i if t.part == "loopr" else t.w - 1 - t.i        # mirrored so both loops spread from the knot
            rows = ["##.", "#.#", "###"]
            if rows[t.j][i] == ".":
                return ramp(RIBBON, 0.12)
            return ramp(RIBBON, 0.75 if t.j == 0 else 0.5 if i < 2 else 0.32)
        if t.part == "tails":
            rows = [".##.", "#..#", "#..#"]
            jj = min(2, int(t.j * 3 / t.h))
            if rows[jj][t.i] == ".":
                return None
            return ramp(RIBBON, 0.5 - 0.1 * jj)
        return (255, 0, 255)
    return paint


# ======================================================================== Rose Wine
def build_wine():
    m = Model("Marriage_RoseWine", 32, 64)
    m.bone("R-Attachment", (0, 0, 0), piece=True)
    m.bone("Item", (0, 0, 0), "R-Attachment")
    m.box("Item", "Body", (-3.5, 0, -3.5), (3.5, 13, 3.5), "body")
    m.box("Item", "Shoulder", (-2.5, 13, -2.5), (2.5, 15, 2.5), "shoulder", hidden=("down",))
    m.box("Item", "Neck", (-1.5, 15, -1.5), (1.5, 21, 1.5), "neck", hidden=("down", "up"))
    m.box("Item", "Foil", (-2, 18.5, -2), (2, 20.5, 2), "foil")
    m.box("Item", "Ribbon", (-2, 16, -2), (2, 17, 2), "ribbon")
    m.bone("Cork", (0, 21, 0), "Item", rot=(0, 22.5, 0))
    m.box("Cork", "Cork_Plug", (-1.5, 20.5, -1.5), (1.5, 23.5, 1.5), "cork", hidden=("down",))
    # the bow on the ribbon's front: a knot and two loop cards, two hanging tails
    m.bone("Bow", (0, 16.5, 2.0), "Item")
    m.box("Bow", "Bow_Knot", (-0.5, 16, 2.0), (0.5, 17, 3.0), "knot")
    m.box("Bow", "Bow_LoopL", (-3.5, 15.0, 2.66), (-0.5, 18.0, 2.66), "loop", quad="south")
    m.box("Bow", "Bow_LoopR", (0.5, 15.0, 2.66), (3.5, 18.0, 2.66), "loopr", quad="south")
    m.box("Bow", "Bow_Tails", (-2, 12.0, 2.58), (2, 16.0, 2.58), "tails", quad="south")
    return m


def wine_painter(_v, _p):
    hc = heart_cells(5, 5) | set()

    def paint(t):
        L = lit(t)
        n = noise(t.x, t.y, 6)
        x, y, z = t.P
        side = t.face not in ("up", "down")
        if t.part in ("body", "shoulder"):
            if t.face == "down":
                return ramp(GLASS, 0.2)
            if t.face == "up":
                return ramp(GLASS, 0.75) if (t.i in (0, t.w - 1) or t.j in (0, t.h - 1)) else ramp(WINE, 0.55)
            edge = t.i == 0 or t.i == t.w - 1
            if t.part == "shoulder" or y > 12:                    # empty glass above the wine line
                return ramp(GLASS, (0.85 if edge else 0.45) + 0.3 * (L - 0.5) + 0.04 * n)
            if 11 < y <= 12:                                       # the wine's surface line, catching light
                return ramp(WINE, 0.95)
            if edge:                                               # the glass wall's lit rim
                return ramp(GLASS, 0.5 + 0.4 * L) if t.i == 0 else ramp(WINE, 0.18)
            # the label on the front face: a cream band with a small rose heart
            if t.face == "south" and 3 < y < 10:
                # the label: a cream panel between gold bands, a small rose heart on it
                cj = int(9 - y) - 1
                if (t.i - 1, cj) in hc_label:
                    return ramp(RED, 0.5 + (0.35 if (t.i - 1, cj) == (1, 0) else 0))
                if y > 9.0 or y < 4.0:
                    return ramp(GOLD, 0.65)
                return ramp(CREAM, 0.55 + 0.3 * L)
            return ramp(WINE, 0.25 + 0.55 * L + 0.06 * n - 0.1 * (1 - y / 12))
        if t.part == "neck":
            return ramp(GLASS, 0.35 + 0.5 * L) if t.i == 0 else ramp(WINE, 0.35 + 0.4 * L)
        if t.part == "foil":
            return ramp(GOLD, 0.95 if (t.face == "up" or t.j == 0) else 0.3 + 0.6 * L)
        if t.part == "ribbon":
            return ramp(RED, 0.3 + 0.6 * L)
        if t.part == "cork":
            if t.face == "up":
                return ramp(CORK, 0.6 + 0.15 * n)
            return ramp(CORK, 0.3 + 0.5 * L + 0.1 * n) if (t.i + t.j * 2) % 5 else ramp(CORK, 0.25)
        if t.part == "knot":
            return ramp(RED, 0.4 + 0.5 * L)
        if t.part in ("loop", "loopr"):
            i = t.i if t.part == "loopr" else t.w - 1 - t.i
            rows = ["##.", "#.#", "###"]
            if rows[t.j][i] == ".":
                return ramp(RED, 0.08)
            return ramp(RED, 0.85 if t.j == 0 else 0.55 if i < 2 else 0.35)
        if t.part == "tails":
            # two ribbon tails hanging from the knot, spreading and cut in a V at the ends
            jj = t.j
            left = 1 - min(1, jj // 2) if False else None
            cx = t.w / 2 - 0.5
            spread = 0.5 + jj * 0.35
            on = abs(abs(t.i - cx) - spread) < 0.7
            if not on or (jj == t.h - 1 and (t.i + jj) % 2 == 0):
                return None
            return ramp(RED, 0.5 - 0.06 * jj)
        return (255, 0, 255)
    return paint


hc_label = heart_cells(5, 4)

if __name__ == "__main__":
    for builder, painter, name in ((build_chocolates, chocolates_painter, "Marriage_HeartChocolates"),
                                   (build_wine, wine_painter, "Marriage_RoseWine")):
        m = builder()
        used = m.layout(pad=1)
        print(name, "texels used", used, "of", m.W * m.H)
        m.write(HERE, {name + "_Texture": {}}, painter)
