"""Shared builder for Marriage item models (copied 2026-12-09 from Cultivation/Blockbench/Items/bbgen.py, unchanged): a Blockbench "Hytale Prop" .bbmodel plus one painted texture per
variant, all variants sharing one UV layout.

A gen_<kind>.py script describes its geometry with Model.bone / Model.box, then calls Model.write(variants, painter):
every visible face gets its own UV region, and the painter is asked for the color of each texel GIVEN ITS 3D POSITION
on the model. Shading painted that way runs on across the faces, so a stack of boxes can be painted as the round or
faceted solid it stands for (the pill reads as a sphere, not a voxel cross).

Conventions, from Mermaids/Blockbench/Items/Trident/gen_trident.py (2026-09-29) and docs/ai/API_EVIDENCE.md:
  - 1 texel a unit; box sizes are whole numbers (blockymodel sizes are ints);
  - the root is an EMPTY R-Attachment piece, as on vanilla Essence.blockymodel - a box folded into a piece shifts what
    hangs under it, so the geometry sits under plain child bones;
  - a face nobody sees samples a clear texel (alpha 0) rather than having no texture;
  - every rotation used is about ONE axis, so the Euler order never matters.
The exported .blockymodel comes from Blockbench's own Hytale codec (cultivation_items_tools.js ciExport).
"""
import base64, io, json, math, os, uuid
from PIL import Image

FACES = ("north", "east", "south", "west", "up", "down")
NORMALS = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0),
           "down": (0, -1, 0)}


def uid():
    return str(uuid.uuid4())


def r4(v):
    return round(v, 4)


# ---------------------------------------------------------------- small vector / color helpers
def norm(v):
    m = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / m for c in v)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def ramp(cs, v):
    """v in 0..1 along a list of colors, dark -> light."""
    v = clamp(v) * (len(cs) - 1)
    i = min(len(cs) - 2, int(v))
    return lerp(cs[i], cs[i + 1], v - i)


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def noise(x, y, seed=0):
    n = (int(x) * 374761393 + int(y) * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 32767.5 - 1.0


def rot_matrix(rx, ry, rz):
    """Blockbench's cube/group Euler (degrees), three.js order 'ZYX': R = Rz . Ry . Rx."""
    ax, ay, az = (math.radians(a) for a in (rx, ry, rz))
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    Rx = ((1, 0, 0), (0, cx, -sx), (0, sx, cx))
    Ry = ((cy, 0, sy), (0, 1, 0), (-sy, 0, cy))
    Rz = ((cz, -sz, 0), (sz, cz, 0), (0, 0, 1))

    def mul(A, B):
        return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)) for i in range(3))
    return mul(Rz, mul(Ry, Rx))


def apply(M, v):
    return tuple(sum(M[i][k] * v[k] for k in range(3)) for i in range(3))


class Model:
    def __init__(self, name, tex_w, tex_h):
        self.name, self.W, self.H = name, tex_w, tex_h
        self.elements, self.groups, self.tree, self.parent_of, self.meta = [], {}, {}, {}, {}
        self.root = None

    # ------------------------------------------------------------ hierarchy
    def bone(self, name, origin, parent=None, rot=(0, 0, 0), piece=False):
        if sum(1 for a in rot if a) > 1:
            raise SystemExit(f"{name}: rotate a bone about one axis only")
        u = uid()
        self.groups[name] = {
            "name": name, "uuid": u, "export": True, "locked": False, "scope": 0, "selected": False,
            "_static": {"properties": {}, "temp_data": {}}, "origin": [r4(v) for v in origin],
            "rotation": [r4(v) + 0.0 for v in rot], "color": 0, "is_piece": piece, "children": [], "reset": False,
            "shade": True, "mirror_uv": False, "visibility": True, "autouv": 0, "isOpen": True,
            "primary_selected": False,
        }
        self.tree[name] = {"uuid": u, "isOpen": True, "children": []}
        self.parent_of[name] = parent
        if parent:
            self.tree[parent]["children"].append(self.tree[name])
        elif self.root is None:
            self.root = name
        return name

    def box(self, bone, name, frm, to, part, origin=None, rot=None, shading="standard", quad=None, hidden=(),
            double=False):
        """A box from frm to to (model space, before any rotation). quad = the one textured face of a zero-thickness
        plate (exported as a blockymodel quad); hidden = faces nobody sees (they sample a clear texel)."""
        if rot and sum(1 for a in rot if a) > 1:
            raise SystemExit(f"{name}: rotate a box about one axis only")
        for a in range(3):
            size = to[a] - frm[a]
            if size < 0 or abs(size - round(size)) > 1e-6:
                raise SystemExit(f"{name}: size {size} on axis {a} is not a whole, non-negative number")
        origin = origin or [(a + b) / 2 for a, b in zip(frm, to)]
        e = {
            "name": name, "box_uv": False, "render_order": "default", "locked": False, "export": True, "scope": 0,
            "allow_mirror_modeling": True, "shading_mode": shading, "double_sided": bool(double or quad),
            "from": [r4(v) for v in frm], "to": [r4(v) for v in to], "autouv": 0, "color": 0,
            "origin": [r4(v) for v in origin], "faces": {}, "type": "cube", "uuid": uid(),
        }
        if rot and any(rot):
            e["rotation"] = [r4(v) for v in rot]
        self.elements.append(e)
        self.meta[e["uuid"]] = {"bone": bone, "part": part, "quad": quad, "hidden": set(hidden)}
        kids = self.tree[bone]["children"]
        kids.insert(sum(isinstance(c, str) for c in kids), e["uuid"])
        return e

    # ------------------------------------------------------------ geometry queries
    def chain(self, e):
        """(matrix, origin) pairs from the element itself out to the root bone."""
        out = []
        if e.get("rotation"):
            out.append((rot_matrix(*e["rotation"]), e["origin"]))
        b = self.meta[e["uuid"]]["bone"]
        while b:
            g = self.groups[b]
            if any(g["rotation"]):
                out.append((rot_matrix(*g["rotation"]), g["origin"]))
            b = self.parent_of[b]
        return out

    def to_world(self, e, p, is_dir=False):
        for M, o in self.chain(e):
            if is_dir:
                p = apply(M, p)
            else:
                p = tuple(a + b for a, b in zip(apply(M, tuple(x - y for x, y in zip(p, o))), o))
        return p

    @staticmethod
    def face_size(e, f):
        dx, dy, dz = (round(t - s) for s, t in zip(e["from"], e["to"]))
        return {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz),
                "down": (dx, dz)}[f]

    @staticmethod
    def texel_local(e, f, i, j):
        """The unrotated model-space center of texel (i, j) (column from the left, row from the top) of face f,
        in Blockbench's default face orientation: sides upright, seen from outside; up with north at the top;
        down with south at the top."""
        (x0, y0, z0), (x1, y1, z1) = e["from"], e["to"]
        u, v = i + 0.5, j + 0.5
        return {
            "north": (x1 - u, y1 - v, z0), "south": (x0 + u, y1 - v, z1),
            "east": (x1, y1 - v, z1 - u), "west": (x0, y1 - v, z0 + u),
            "up": (x0 + u, y1, z0 + v), "down": (x0 + u, y0, z1 - v),
        }[f]

    def bounds(self):
        pts = []
        for e in self.elements:
            (x0, y0, z0), (x1, y1, z1) = e["from"], e["to"]
            for p in [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]:
                pts.append(self.to_world(e, p))
        return [min(p[a] for p in pts) for a in range(3)], [max(p[a] for p in pts) for a in range(3)]

    # ------------------------------------------------------------ UV layout
    def layout(self, pad=1):
        self.regions = []                                   # (element, face, x0, y0, w, h)
        todo = []
        for e in self.elements:
            m = self.meta[e["uuid"]]
            for f in FACES:
                if m["quad"]:
                    if f == m["quad"]:
                        todo.append((e, f))
                elif f not in m["hidden"]:
                    todo.append((e, f))
        occ = [[False] * (self.W + pad) for _ in range(self.H + pad)]

        def fits(xx, yy, w, h):
            return all(not occ[yy + j][xx + i] for j in range(h) for i in range(w))

        def mark(xx, yy, w, h, p):
            for j in range(h + p):
                for i in range(w + p):
                    if yy + j < self.H + pad and xx + i < self.W + pad:
                        occ[yy + j][xx + i] = True

        todo.sort(key=lambda t: (-self.face_size(*t)[1], -self.face_size(*t)[0]))
        for e, f in todo:
            w, h = self.face_size(e, f)
            spot = next(((xx, yy) for yy in range(self.H - h + 1) for xx in range(self.W - w + 1)
                         if fits(xx, yy, w, h)), None)
            if spot is None:
                raise SystemExit(f"{e['name']} {f} ({w}x{h}) does not fit in {self.W}x{self.H}")
            mark(*spot, w, h, pad)
            self.regions.append((e, f) + spot + (w, h))
            e["faces"][f] = {"uv": [spot[0], spot[1], spot[0] + w, spot[1] + h], "texture": 0}
        # one clear patch for every hidden face (the largest hidden face decides its size)
        hid = [(e, f) for e in self.elements for f in FACES
               if not self.meta[e["uuid"]]["quad"] and f in self.meta[e["uuid"]]["hidden"]]
        if hid:
            cw = max(self.face_size(e, f)[0] for e, f in hid)
            ch = max(self.face_size(e, f)[1] for e, f in hid)
            spot = next(((xx, yy) for yy in range(self.H - ch, -1, -1) for xx in range(self.W - cw, -1, -1)
                         if fits(xx, yy, cw, ch)), None)
            if spot is None:
                raise SystemExit(f"no clear {cw}x{ch} patch left for the hidden faces")
            mark(*spot, cw, ch, 0)
            for e, f in hid:
                w, h = self.face_size(e, f)
                e["faces"][f] = {"uv": [spot[0], spot[1], spot[0] + w, spot[1] + h], "texture": 0}
        for e in self.elements:
            if self.meta[e["uuid"]]["quad"]:
                for f in FACES:
                    e["faces"].setdefault(f, {"uv": [0, 0, 0, 0], "texture": None})
        used = sum(w * h for *_, w, h in self.regions)
        return used

    # ------------------------------------------------------------ painting
    def paint(self, painter):
        """painter(t) -> (r, g, b) or (r, g, b, a) or None (clear), where t describes one texel:
        t.part, t.face, t.name, t.i, t.j, t.w, t.h (texel and region size), t.L (unrotated model-space point),
        t.P (model-space point after every rotation), t.N (its outward normal after rotation)."""
        img = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        px = img.load()

        class T:
            pass
        for e, f, x0, y0, w, h in self.regions:
            m = self.meta[e["uuid"]]
            n_world = self.to_world(e, NORMALS[f], is_dir=True)
            if m["quad"]:
                n_world = norm(n_world)
            for j in range(h):
                for i in range(w):
                    t = T()
                    t.part, t.face, t.name, t.i, t.j, t.w, t.h = m["part"], f, e["name"], i, j, w, h
                    t.L = self.texel_local(e, f, i, j)
                    t.P = self.to_world(e, t.L)
                    t.N = n_world
                    t.x, t.y = x0 + i, y0 + j
                    c = painter(t)
                    if c is None:
                        continue
                    px[x0 + i, y0 + j] = tuple(int(v) for v in c) + (() if len(c) == 4 else (255,))
        return img

    # ------------------------------------------------------------ output
    def write(self, here, variants, painter_for, default=None):
        """Paint every variant to Textures/<variant>.png and write <name>.bbmodel embedding `default`'s texture."""
        os.makedirs(os.path.join(here, "Textures"), exist_ok=True)
        default = default or next(iter(variants))
        pngs = {}
        for vname, params in variants.items():
            img = self.paint(painter_for(vname, params))
            path = os.path.join(here, "Textures", vname + ".png")
            img.save(path)
            pngs[vname] = (path, img)
        path, img = pngs[default]
        buf = io.BytesIO()
        img.save(buf, "PNG")
        texture = {
            "path": path, "name": os.path.basename(path), "folder": "", "namespace": "", "id": "0", "group": "",
            "width": self.W, "height": self.H, "uv_width": self.W, "uv_height": self.H, "particle": False,
            "use_as_default": False, "layers_enabled": False, "sync_to_project": "", "render_mode": "default",
            "render_sides": "auto", "wrap_mode": "clamp", "pbr_channel": "color", "frame_time": 1,
            "frame_order_type": "loop", "frame_order": "", "frame_interpolate": False, "visible": True,
            "internal": True, "saved": True, "uuid": uid(),
            "source": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(),
        }
        model = {
            "meta": {"format_version": "5.0", "model_format": "hytale_prop", "box_uv": False},
            "name": self.name, "visible_box": [1, 1, 0], "variable_placeholders": "",
            "variable_placeholder_buttons": [], "timeline_setups": [], "unhandled_root_fields": {},
            "resolution": {"width": self.W, "height": self.H}, "elements": self.elements,
            "groups": list(self.groups.values()), "outliner": [self.tree[self.root]], "textures": [texture],
            "animations": [],
        }
        out = os.path.join(here, self.name + ".bbmodel")
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(model, fh, indent=1)
        lo, hi = self.bounds()
        unrot = {e["uuid"] for e in self.elements if not any(e.get("rotation", (0, 0, 0)))}
        folded = sum(1 for g in self.groups.values()
                     if not g["is_piece"] and any(isinstance(c, str) and c in unrot for c in self.tree[g["name"]]["children"]))
        nodes = len(self.elements) + len(self.groups) - folded
        print(f"{self.name}: {len(self.elements)} shapes + {len(self.groups)} bones - {folded} folded = {nodes} nodes; "
              f"bounds x {lo[0]:.1f}..{hi[0]:.1f} y {lo[1]:.1f}..{hi[1]:.1f} z {lo[2]:.1f}..{hi[2]:.1f}; "
              f"{len(variants)} textures {self.W}x{self.H}")
        return out
