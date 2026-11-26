"""Procedural high-resolution assets for the 3D renderer.

Planet surfaces are generated as 1024x512 equirectangular textures with fBm
noise, ice caps, clouds and city lights. Ship hulls are real 3D meshes with
multiple sections, wings, turrets and engine blocks. Everything is generated
deterministically and cached under assets/generated.
"""

import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

_BASE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.normpath(os.path.join(_BASE, "..", "assets", "generated"))
os.makedirs(GEN, exist_ok=True)

PALETTES = {
    "Hive World": [(0.00, (44, 52, 72)), (0.35, (96, 88, 82)),
                   (0.62, (154, 130, 96)), (1.00, (214, 186, 142))],
    "Forge World": [(0.00, (48, 42, 40)), (0.40, (104, 82, 68)),
                    (0.70, (158, 118, 88)), (1.00, (196, 158, 118))],
    "Ice World": [(0.00, (36, 66, 104)), (0.45, (108, 158, 196)),
                  (0.75, (186, 218, 232)), (1.00, (240, 248, 252))],
    "Jungle World": [(0.00, (24, 60, 38)), (0.40, (48, 112, 62)),
                     (0.72, (104, 158, 78)), (1.00, (168, 194, 112))],
    "Desert World": [(0.00, (92, 58, 34)), (0.45, (176, 124, 66)),
                     (0.75, (214, 172, 106)), (1.00, (244, 216, 158))],
    "Ocean World": [(0.00, (12, 42, 82)), (0.42, (24, 86, 146)),
                    (0.58, (44, 128, 176)), (0.80, (126, 174, 152)),
                    (1.00, (196, 214, 172))],
    "Barren World": [(0.00, (52, 48, 46)), (0.50, (112, 104, 98)),
                     (0.80, (158, 148, 138)), (1.00, (196, 188, 178))],
    "Volcanic World": [(0.00, (38, 24, 22)), (0.35, (92, 42, 30)),
                       (0.65, (158, 68, 38)), (0.88, (214, 118, 48)),
                       (1.00, (250, 192, 96))],
}


def fbm(width, height, seed, octaves=5, base=6):
    """Tileable-in-X fractal value noise in [0, 1]."""
    rng = np.random.default_rng(seed)
    out = np.zeros((height, width), dtype=np.float32)
    total = 0.0
    amp = 1.0
    for o in range(octaves):
        gw = base * (2 ** o)
        gh = max(3, base // 2 * (2 ** o))
        grid = rng.random((gh + 1, gw + 1)).astype(np.float32)
        grid[:, gw] = grid[:, 0]
        grid[gh, :] = grid[gh - 1, :]
        xs = np.linspace(0, gw, width, endpoint=False)
        ys = np.linspace(0, gh, height, endpoint=False)
        x0 = xs.astype(np.int32)
        y0 = ys.astype(np.int32)
        fx = (xs - x0)[None, :]
        fy = (ys - y0)[:, None]
        v00 = grid[y0[:, None], x0[None, :]]
        v10 = grid[y0[:, None], (x0 + 1)[None, :]]
        v01 = grid[(y0 + 1)[:, None], x0[None, :]]
        v11 = grid[(y0 + 1)[:, None], (x0 + 1)[None, :]]
        v = ((1 - fx) * (1 - fy) * v00 + fx * (1 - fy) * v10 +
             (1 - fx) * fy * v01 + fx * fy * v11)
        out += v * amp
        total += amp
        amp *= 0.52
    return out / total


def _gradient(palette, values):
    stops = [p[0] for p in palette]
    cols = np.array([p[1] for p in palette], dtype=np.float32)
    result = np.empty(values.shape + (3,), dtype=np.float32)
    for c in range(3):
        result[..., c] = np.interp(values, stops, cols[:, c])
    return result


def planet_texture(planet_type, seed, size=(1024, 512)):
    """Return path to a generated diffuse texture for a planet type."""
    safe = planet_type.lower().replace(" ", "_").replace("'", "")
    path = os.path.join(GEN, "planet_%s_%d.png" % (safe, seed % 97))
    if os.path.exists(path):
        return path
    w, h = size
    base = fbm(w, h, seed, octaves=6, base=5)
    detail = fbm(w, h, seed + 31, octaves=8, base=14)
    elev = 0.68 * base + 0.32 * detail
    img = _gradient(PALETTES.get(planet_type, PALETTES["Barren World"]), elev)

    # Polar caps.
    lat = np.abs(np.linspace(-1, 1, h, dtype=np.float32))[:, None]
    ice = np.clip((lat - 0.80) / 0.13, 0, 1)[..., None]
    img = img * (1 - ice) + ice * np.array([224, 238, 248], dtype=np.float32)

    # Clouds.
    clouds = fbm(w, h, seed + 77, octaves=5, base=7)
    cmask = np.clip((clouds - 0.61) * 3.4, 0, 0.55)[..., None]
    img = img * (1 - cmask) + cmask * np.array([238, 242, 250], dtype=np.float32)

    # Settlement lights on industrial worlds.
    if planet_type in ("Hive World", "Forge World"):
        rng = np.random.default_rng(seed + 101)
        ys = rng.integers(int(h * 0.18), int(h * 0.82), 420)
        xs = rng.integers(0, w, 420)
        for x, y in zip(xs, ys):
            img[y, x] = np.array([255, 206, 120], dtype=np.float32)

    # Fine grain to avoid flat bands.
    grain = np.random.default_rng(seed + 9).normal(0, 4.5, (h, w, 1))
    img = np.clip(img + grain, 0, 255)
    Image.fromarray(img.astype(np.uint8), "RGB").save(path, optimize=True)
    return path


def glow_texture(name="glow", colour=(255, 210, 130), size=256):
    path = os.path.join(GEN, "%s_%d_%d.png" %
                        (name, colour[0], size))
    if not os.path.exists(path):
        yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
        c = (size - 1) / 2
        d = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / c
        a = np.clip(1 - np.clip(d, 0, 1), 0, 1) ** 2.4
        arr = np.zeros((size, size, 4), dtype=np.uint8)
        arr[..., :3] = colour
        arr[..., 3] = (a * 255).astype(np.uint8)
        Image.fromarray(arr, "RGBA").save(path)
    return path


def nebula_texture(seed, size=512):
    path = os.path.join(GEN, "nebula_%d.png" % seed)
    if os.path.exists(path):
        return path
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    c = (size - 1) / 2
    d = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / c
    n = fbm(size, size, seed, octaves=5, base=4)
    a = np.clip(1 - np.clip(d, 0, 1), 0, 1) ** 2.0 * np.clip(n * 1.5, 0, 1)
    arr = np.zeros((size, size, 4), dtype=np.uint8)
    arr[..., 0] = 110
    arr[..., 1] = 90
    arr[..., 2] = 170
    arr[..., 3] = (a * 170).astype(np.uint8)
    Image.fromarray(arr, "RGBA").save(path)
    return path


def font_atlas(size=30, cell_w=26, cell_h=38):
    """ASCII atlas (32..126) laid out 16 columns x 6 rows."""
    path = os.path.join(GEN, "font_%d.png" % size)
    if os.path.exists(path):
        return path, cell_w, cell_h
    cols, rows = 16, 6
    img = Image.new("RGBA", (cols * cell_w, rows * cell_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", size)
    except OSError:
        font = ImageFont.load_default()
    for i in range(95):
        ch = chr(32 + i)
        x = (i % cols) * cell_w + 2
        y = (i // cols) * cell_h + 2
        draw.text((x, y), ch, font=font, fill=(255, 255, 255, 255))
    img.save(path)
    return path, cell_w, cell_h


class Builder:
    """Accumulates indexed triangle geometry with per-vertex colour/accent."""

    def __init__(self):
        self.v = []
        self.n = []
        self.c = []
        self.a = []
        self.i = []

    def _push(self, pts, normal, color, accent):
        start = len(self.v)
        for p in pts:
            self.v.append(tuple(float(x) for x in p))
            self.n.append(tuple(float(x) for x in normal))
            self.c.append(tuple(float(x) for x in color))
            self.a.append(float(accent))
        self.i.extend([start, start + 1, start + 2,
                       start, start + 2, start + 3])

    def quad(self, p1, p2, p3, p4, color=(0.55, 0.58, 0.62), accent=0.0):
        p1, p2, p3, p4 = map(np.array, (p1, p2, p3, p4))
        normal = np.cross(p2 - p1, p4 - p1)
        ln = np.linalg.norm(normal)
        normal = normal / ln if ln > 1e-8 else np.array([0.0, 1.0, 0.0])
        self._push([p1, p2, p3, p4], normal, color, accent)

    def box(self, center, size, color=(0.55, 0.58, 0.62), accent=0.0,
            rot=(0.0, 0.0, 0.0)):
        cx, cy, cz = center
        sx, sy, sz = (s * 0.5 for s in size)
        corners = np.array([
            [-sx, -sy, -sz], [sx, -sy, -sz], [sx, sy, -sz], [-sx, sy, -sz],
            [-sx, -sy, sz], [sx, -sy, sz], [sx, sy, sz], [-sx, sy, sz]])
        rx, ry, rz = rot
        cr, sr = math.cos(rx), math.sin(rx)
        cyr, syr = math.cos(ry), math.sin(ry)
        czr, szr = math.cos(rz), math.sin(rz)
        for axis, (c, s) in enumerate(((cr, sr), (cyr, syr), (czr, szr))):
            if c == 1 and s == 0:
                continue
            if axis == 0:
                corners[:, 1], corners[:, 2] = (
                    corners[:, 1] * c - corners[:, 2] * s,
                    corners[:, 1] * s + corners[:, 2] * c)
            elif axis == 1:
                corners[:, 0], corners[:, 2] = (
                    corners[:, 0] * c + corners[:, 2] * s,
                    -corners[:, 0] * s + corners[:, 2] * c)
            else:
                corners[:, 0], corners[:, 1] = (
                    corners[:, 0] * c - corners[:, 1] * s,
                    corners[:, 0] * s + corners[:, 1] * c)
        corners += np.array([cx, cy, cz])
        faces = [(0, 1, 2, 3), (5, 4, 7, 6), (4, 0, 3, 7),
                 (1, 5, 6, 2), (3, 2, 6, 7), (4, 5, 1, 0)]
        for f in faces:
            self.quad(*(corners[k] for k in f), color=color, accent=accent)

    def hull(self, sections, color=(0.50, 0.53, 0.58), accent=0.0):
        """sections: (x, half_width, half_height, y_offset, z_offset)."""
        rings = []
        for x, hw, hh, oy, oz in sections:
            rings.append([
                np.array([x, oy - hh, oz - hw]),
                np.array([x, oy + hh, oz - hw]),
                np.array([x, oy + hh, oz + hw]),
                np.array([x, oy - hh, oz + hw]),
            ])
        for a, b in zip(rings, rings[1:]):
            for k in range(4):
                self.quad(a[k], b[k], b[(k + 1) % 4], a[(k + 1) % 4],
                          color, accent)
        for ring, rev in ((rings[0], True), (rings[-1], False)):
            pts = list(ring) if not rev else list(reversed(ring))
            self.quad(*pts, color=color, accent=accent)

    def arrays(self):
        return (np.array(self.v, dtype=np.float32),
                np.array(self.n, dtype=np.float32),
                np.array(self.c, dtype=np.float32),
                np.array(self.a, dtype=np.float32),
                np.array(self.i, dtype=np.uint32))


def build_ship(ship_type):
    """Return indexed mesh arrays for a ship class, in local units."""
    b = Builder()
    steel = (0.54, 0.57, 0.62)
    dark = (0.26, 0.29, 0.34)
    light = (0.76, 0.78, 0.82)
    glow = (1.0, 0.78, 0.42)

    if ship_type == "frigate":
        b.hull([(-1.7, .06, .06, 0, 0), (-1.1, .20, .16, 0, 0),
                (0.1, .30, .22, 0, 0), (1.1, .22, .17, 0, 0),
                (1.8, .04, .04, 0, 0)], steel)
        b.box((-0.2, 0, 0.48), (1.3, .10, .55), dark)
        b.box((-0.2, 0, -0.48), (1.3, .10, .55), dark)
        b.box((0.55, .24, 0), (0.7, .22, .26), light)
        for z in (-0.18, 0.18):
            b.box((-1.72, 0, z), (.12, .16, .16), glow, 1.0)

    elif ship_type == "cruiser":
        b.hull([(-2.8, .10, .10, 0, 0), (-2.0, .36, .24, 0, 0),
                (-0.4, .48, .32, 0, 0), (1.6, .40, .28, 0, 0),
                (2.6, .08, .08, 0, 0)], steel)
        b.box((-0.5, 0, .62), (2.2, .16, .52), dark)
        b.box((-0.5, 0, -.62), (2.2, .16, .52), dark)
        b.box((0.4, .36, 0), (1.0, .26, .34), light)
        for x in (-0.9, 0.7, 1.6):
            b.box((x, .34, 0), (.28, .22, .10), dark)
        for z in (-.28, 0, .28):
            b.box((-2.82, 0, z), (.14, .18, .16), glow, 1.0)

    elif ship_type == "battleship":
        b.hull([(-4.4, .18, .16, 0, 0), (-3.3, .72, .38, 0, 0),
                (-0.5, .92, .50, 0, 0), (2.5, .74, .40, 0, 0),
                (3.8, .14, .14, 0, 0)], steel)
        b.box((-1.2, 0, 1.05), (4.0, .22, .66), dark)
        b.box((-1.2, 0, -1.05), (4.0, .22, .66), dark)
        b.box((0.6, .58, 0), (2.0, .42, .48), light)
        for x in (-2.0, -0.2, 1.6):
            for z in (-.55, .55):
                b.box((x, .58, z), (.46, .36, .22), dark)
                b.box((x + .22, .58, z), (.12, .10, .10), glow, 1.0)
        for z in (-.55, -.18, .18, .55):
            b.box((-4.42, 0, z), (.18, .22, .18), glow, 1.0)

    elif ship_type == "carrier":
        b.hull([(-3.6, .18, .14, 0, 0), (-2.6, .85, .24, 0, 0),
                (-0.2, 1.10, .30, 0, 0), (2.4, .90, .26, 0, 0),
                (3.3, .16, .14, 0, 0)], steel)
        b.box((0.0, .34, 0), (4.4, .08, 1.70), dark)
        for x in (-1.4, -0.4, 0.6, 1.6):
            b.box((x, .39, 0), (.08, .03, 1.36), light, 0.4)
        b.box((2.0, .62, .55), (1.0, .42, .40), light)
        for z in (-.55, .55):
            b.box((-3.62, 0, z), (.18, .20, .18), glow, 1.0)

    elif ship_type == "transport":
        b.hull([(-2.0, .28, .26, 0, 0), (-1.4, .52, .42, 0, 0),
                (1.2, .52, .42, 0, 0), (1.9, .28, .26, 0, 0)], steel)
        for x in (-1.0, -0.2, 0.6):
            for y in (-.42, .42):
                b.box((x, y, 0), (.66, .30, .80), dark)
        b.box((1.55, .34, 0), (.5, .24, .34), light)
        for z in (-.28, .28):
            b.box((-2.02, 0, z), (.12, .16, .16), glow, 1.0)

    elif ship_type == "titan":
        b.hull([(-6.2, .30, .28, 0, 0), (-4.8, 1.25, .62, 0, 0),
                (-1.0, 1.55, .90, 0, 0), (3.0, 1.15, .70, 0, 0),
                (5.0, .24, .24, 0, 0)], dark)
        b.box((-1.0, .90, 0), (3.2, .55, .75), light)
        for x in (-3.2, -0.8, 1.8):
            b.box((x, 1.25, 0), (.44, .85, .34), steel)
            b.box((x, 1.80, 0), (.14, .40, .14), glow, 1.0)
        for z in (-1.2, 1.2):
            b.box((-0.5, .0, z), (5.0, .30, .55), steel)
            b.box((2.0, .30, z), (.70, .40, .30), dark)
        for z in (-.95, -.32, .32, .95):
            b.box((-6.22, 0, z), (.24, .28, .22), glow, 1.0)

    else:
        b.box((0, 0, 0), (2, .4, .8), steel)

    return b.arrays()


def sphere_mesh(rings=30, segments=60):
    v, n, uv, idx = [], [], [], []
    for r in range(rings + 1):
        theta = math.pi * r / rings
        st, ct = math.sin(theta), math.cos(theta)
        for s in range(segments + 1):
            phi = 2 * math.pi * s / segments
            x, y, z = st * math.cos(phi), ct, st * math.sin(phi)
            v.append((x, y, z))
            n.append((x, y, z))
            uv.append((s / segments, 1 - r / rings))
    for r in range(rings):
        for s in range(segments):
            a = r * (segments + 1) + s
            b_ = a + segments + 1
            idx.extend([a, b_, a + 1, b_, b_ + 1, a + 1])
    return (np.array(v, dtype=np.float32), np.array(n, dtype=np.float32),
            np.array(uv, dtype=np.float32), np.array(idx, dtype=np.uint32))


def ring_mesh(segments=96):
    pts = []
    for i in range(segments):
        a = 2 * math.pi * i / segments
        pts.append((math.cos(a), 0.0, math.sin(a)))
    return np.array(pts, dtype=np.float32)
