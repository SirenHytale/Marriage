"""Marriage_AisleRunner - a 1x1 white wedding-aisle runner with rose hems and painted petals.

  python gen_aisle_runner.py -> Marriage_AisleRunner.bbmodel
                                Textures/Marriage_AisleRunner_Texture.png (+ _Texture_2, _Texture_3: petal variants)
  then in Blockbench (Marriage/Blockbench/_shared/marriage_art_tools.js): maExport(<bbmodel>)

Shape (vanilla rugs and carpets: a thin box or card on the block floor, block space x/z -16..16, y 0 = block bottom;
Royal_Magic Carpet is a 2-unit box): a 22-unit cloth 1 unit thick, flanked by two 3-unit rose hems 2 units thick, the
full 32 units long along Z so runners laid end to end along Z join into one aisle. The hems and the cloth edge sit
1 unit in from the block side so a runner beside a wall does not z-fight with it.
Density: 32 texels per block (1 per unit), as vanilla cube blocks. Petals stay 2 texels clear of the Z ends, so no
petal is cut at a seam; three petal layouts (CustomModelTexture weights) keep a long aisle from repeating.
"""
import math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_shared"))
from bbgen import Model, ramp, noise  # noqa: E402

NAME = "Marriage_AisleRunner"
CLOTH = [(150, 136, 140), (196, 186, 186), (226, 219, 214), (241, 236, 229), (250, 247, 241)]
ROSE = [(98, 30, 52), (156, 56, 84), (204, 94, 122), (232, 142, 160), (246, 190, 198)]
GOLD = [(120, 80, 28), (180, 130, 44), (224, 180, 74), (250, 224, 140)]
PETAL_R = [(130, 24, 50), (184, 44, 76), (222, 84, 112), (244, 150, 168)]
PETAL_P = [(178, 92, 120), (222, 136, 162), (244, 182, 200), (255, 224, 230)]

m = Model(NAME, 64, 64)
m.bone("Runner", (0, 0, 0))
m.box("Runner", "Cloth", (-11, 0, -16), (11, 1, 16), "cloth", hidden=("down",))
m.box("Runner", "Hem_L", (11, 0, -16), (14, 2, 16), "hem", hidden=("down", "west"))
m.box("Runner", "Hem_R", (-14, 0, -16), (-11, 2, 16), "hem", hidden=("down", "east"))


PETALS = (["ab", "bc"], ["ab.", ".bc"], ["a.", "bb", ".c"], [".ab", "bc."], ["ab", ".c"], ["a.", "bc"])


def petal_layout(seed):
    """petals as {(x, z): (ramp, value)} on the top of the cloth (x -11..11, z -16..16 in units): small 2x2 and
    3x2 sprites with a lit tip, a body and a deep base, kept 2 units clear of the Z ends and apart from each other"""
    rnd = random.Random(seed)
    cells = {}
    n = tries = 0
    while n < 10 and tries < 600:
        tries += 1
        sp = rnd.choice(PETALS)
        if rnd.random() < 0.5:
            sp = [r[::-1] for r in sp]
        w, h = len(sp[0]), len(sp)
        x = rnd.randint(-9, 8 - w + 1)
        z = rnd.randint(-14, 13 - h + 1)
        pts = {(x + i, z + j): ch for j, r in enumerate(sp) for i, ch in enumerate(r) if ch != "."}
        if any((px + a, pz + b) in cells for (px, pz) in pts for a in (-1, 0, 1) for b in (-1, 0, 1)):
            continue
        cs = PETAL_R if rnd.random() < 0.55 else PETAL_P
        for p, ch in pts.items():
            cells[p] = (cs, {"a": 0.95, "b": 0.62, "c": 0.3}[ch])
        n += 1
    return cells


def painter(_v, params):
    petals = petal_layout(params["seed"])

    def paint(t):
        x, y, z = t.P
        n = noise(math.floor(x), math.floor(z), 3) * 0.5 + noise(math.floor(x / 3), math.floor(z / 3), 5) * 0.5
        weave = 0.05 if (math.floor(x) + math.floor(z)) % 2 == 0 else -0.02
        if t.part == "cloth":
            if t.face != "up":
                return ramp(CLOTH, 0.45 + 0.1 * n)               # the 1-unit cut edge at the Z ends
            cx, cz = math.floor(x), math.floor(z)
            if (cx, cz) in petals:
                cs, v = petals[(cx, cz)]
                if cs is None:
                    return ramp(CLOTH, 0.5 + 0.05 * n)
                return ramp(cs, v + 0.08 * n)
            if cx in (-11, 10):                                  # gold running stitch along each hem
                return ramp(GOLD, 0.7) if cz % 3 != 0 else ramp(CLOTH, 0.55)
            if cx in (-10, 9):                                   # the hems' shade on the cloth
                return ramp(CLOTH, 0.58 + 0.06 * n)
            # soft lengthwise folds and broad mottling: value patches, no hard lines
            fold = 0.05 * math.sin((x + 3) / 22 * math.pi * 2)
            patch = 0.07 * noise(math.floor((x + 40) / 4), math.floor((z + 16) / 8) % 4, 9)   # patches aligned to the tile
            return ramp(CLOTH, 0.78 + weave + fold + patch + 0.05 * n)
        if t.part == "hem":
            if t.face == "up":
                outer = (x > 0 and math.floor(x) == 13) or (x < 0 and math.floor(x) == -14)
                inner = (x > 0 and math.floor(x) == 11) or (x < 0 and math.floor(x) == -12)
                v = 0.7 if inner else 0.45 if outer else 0.6
                if (math.floor(z) % 4 == 0) and not outer:
                    v += 0.12                                   # a woven rib every 4 texels
                return ramp(ROSE, v + 0.08 * n)
            if t.face in ("north", "south"):
                return ramp(ROSE, 0.4)
            # the long sides: a lit lip on the top row, the hem's shadow on the bottom row
            return ramp(ROSE, 0.62 if t.j == 0 else 0.3)
        return (255, 0, 255)
    return paint


if __name__ == "__main__":
    used = m.layout(pad=1)
    print("texels used", used, "of", m.W * m.H)
    m.write(HERE, {NAME + "_Texture": {"seed": 11}, NAME + "_Texture_2": {"seed": 29}, NAME + "_Texture_3": {"seed": 47}},
            painter)
