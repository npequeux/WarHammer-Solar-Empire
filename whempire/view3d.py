"""ModernGL 3D renderer for Warhammer Empire.

Renders the same engine state as a zoomable/orbitable 3D galaxy (Sins-style),
plus a low-orbit 3D tactical battle. The existing pygame HUD is drawn to a
transparent surface and composited as an overlay, so all gameplay stays intact.
"""

import math
import os
import random
import sys

import moderngl as mgl
import numpy as np
import pygame

from . import ai, assets3d, data, engine
from .ui import (BAD, F, GOLD, GOOD, MUTED, TEXT, GameUI, WIN_H, WIN_W,
                 panel, text, TacticalBattle)

STAR_VERT = '''
#version 330 core
in vec3 in_pos; in vec3 in_norm; in vec3 in_col; in float in_acc; in vec2 in_uv;
uniform mat4 u_mvp; uniform mat4 u_model; uniform mat3 u_normal;
out vec3 v_norm; out vec3 v_col; out float v_acc; out vec2 v_uv; out vec3 v_world;
void main() {
    vec4 w = u_model * vec4(in_pos, 1.0);
    v_world = w.xyz;
    v_norm = normalize(u_normal * in_norm);
    v_col = in_col; v_acc = in_acc; v_uv = in_uv;
    gl_Position = u_mvp * vec4(in_pos, 1.0);
}
'''

STAR_FRAG = '''
#version 330 core
in vec3 v_norm; in vec3 v_col; in float v_acc; in vec2 v_uv; in vec3 v_world;
uniform sampler2D u_tex; uniform int u_textured;
uniform vec3 u_tint; uniform vec3 u_light; uniform vec3 u_eye;
uniform float u_emissive; uniform float u_alpha;
out vec4 frag;
void main() {
    vec3 base = v_col;
    if (u_textured == 1) base *= texture(u_tex, v_uv).rgb;
    base = mix(base, base * u_tint * 1.25, v_acc * 0.8);
    vec3 N = normalize(v_norm);
    vec3 L = normalize(u_light);
    vec3 V = normalize(u_eye - v_world);
    float diff = max(dot(N, L), 0.0) * 0.55 + 0.45;
    vec3 H = normalize(L + V);
    float spec = pow(max(dot(N, H), 0.0), 30.0) * 0.32;
    float rim = pow(1.0 - max(dot(N, V), 0.0), 3.0) * 0.30;
    vec3 col = base * diff + vec3(spec) + rim * u_tint;
    col = mix(col, base * 1.7, u_emissive);
    frag = vec4(col, u_alpha);
}
'''

LINE_VERT = '''
#version 330 core
in vec3 in_pos; in vec4 in_col;
uniform mat4 u_mvp;
out vec4 v_col;
void main() { v_col = in_col; gl_Position = u_mvp * vec4(in_pos, 1.0); }
'''
LINE_FRAG = '''
#version 330 core
in vec4 v_col; out vec4 frag;
void main() { frag = v_col; }
'''

SPR_VERT = '''
#version 330 core
in vec2 in_pos; in vec2 in_uv; in vec4 in_col;
uniform mat4 u_mvp;
out vec2 v_uv; out vec4 v_col;
void main() { v_uv = in_uv; v_col = in_col; gl_Position = u_mvp * vec4(in_pos, 0.0, 1.0); }
'''
SPR_FRAG = '''
#version 330 core
in vec2 v_uv; in vec4 v_col;
uniform sampler2D u_tex; uniform int u_textured;
out vec4 frag;
void main() {
    vec4 t = (u_textured == 1) ? texture(u_tex, v_uv) : vec4(1.0);
    frag = t * v_col;
}
'''


def perspective(fovy, aspect, near, far):
    f = 1.0 / math.tan(fovy / 2)
    return np.array([
        [f / aspect, 0, 0, 0],
        [0, f, 0, 0],
        [0, 0, (far + near) / (near - far), 2 * far * near / (near - far)],
        [0, 0, -1, 0]], dtype=np.float32)


def look_at(eye, target, up=np.array([0.0, 1.0, 0.0])):
    f = target - eye
    f = f / np.linalg.norm(f)
    s = np.cross(f, up)
    ln = np.linalg.norm(s)
    s = s / ln if ln > 1e-6 else np.array([1.0, 0.0, 0.0])
    u = np.cross(s, f)
    return np.array([
        [s[0], s[1], s[2], -np.dot(s, eye)],
        [u[0], u[1], u[2], -np.dot(u, eye)],
        [-f[0], -f[1], -f[2], np.dot(f, eye)],
        [0, 0, 0, 1]], dtype=np.float32)


def model_matrix(pos, rot_y=0.0, rot_x=0.0, scale=1.0):
    cy, sy = math.cos(rot_y), math.sin(rot_y)
    cx, sx = math.cos(rot_x), math.sin(rot_x)
    ry = np.array([[cy, 0, sy, 0], [0, 1, 0, 0],
                   [-sy, 0, cy, 0], [0, 0, 0, 1]], dtype=np.float32)
    rx = np.array([[1, 0, 0, 0], [0, cx, -sx, 0],
                   [0, sx, cx, 0], [0, 0, 0, 1]], dtype=np.float32)
    m = ry @ rx
    m[:3, :3] *= scale
    m[:3, 3] = pos
    return m.astype(np.float32)


def system_world(s):
    """Map engine map coordinates into 3D galaxy space."""
    return np.array([(s["x"] - engine.WORLD_W / 2) / 80.0,
                     0.55 * math.sin(s["id"] * 1.7),
                     (s["y"] - engine.WORLD_H / 2) / 80.0], dtype=np.float32)


class Camera:
    def __init__(self):
        self.target = np.array([0.0, 0.0, 0.0], dtype=np.float32)
        self.distance = 15.5
        self.yaw = 0.65
        self.pitch = 0.80

    def eye(self):
        r = self.distance * math.cos(self.pitch)
        return self.target + np.array(
            [r * math.cos(self.yaw), self.distance * math.sin(self.pitch),
             r * math.sin(self.yaw)], dtype=np.float32)

    def view(self):
        return look_at(self.eye(), self.target)


class Batch:
    """Preallocated dynamic vertex buffer + vertex array."""

    def __init__(self, ctx, prog, fmt, attrs, capacity=4 * 1024 * 1024):
        self.ctx = ctx
        self.buf = ctx.buffer(reserve=capacity)
        self.vao = ctx.vertex_array(prog, [(self.buf, fmt, *attrs)])

    def draw(self, data, mode, vertices=None):
        if not len(data):
            return
        arr = np.asarray(data, dtype=np.float32)
        self.buf.write(arr.tobytes())
        self.vao.render(mode, vertices=vertices if vertices is not None else len(arr))


class View3D:
    def __init__(self, state, save_path="save.json"):
        self.state = state
        pygame.display.set_mode((WIN_W, WIN_H), pygame.OPENGL | pygame.DOUBLEBUF)
        pygame.display.set_caption("Warhammer Empire - 3D Galactic Conquest")
        self.ctx = mgl.create_context()
        self.ctx.disable(mgl.DEPTH_TEST)
        self.ctx.enable(mgl.BLEND)
        self.ctx.blend_func = mgl.SRC_ALPHA, mgl.ONE_MINUS_SRC_ALPHA
        self.prog_mesh = self.ctx.program(vertex_shader=STAR_VERT,
                                          fragment_shader=STAR_FRAG)
        self.prog_line = self.ctx.program(vertex_shader=LINE_VERT,
                                          fragment_shader=LINE_FRAG)
        self.prog_spr = self.ctx.program(vertex_shader=SPR_VERT,
                                         fragment_shader=SPR_FRAG)
        self.cam = Camera()
        self.time = 0.0
        self.dragging = False
        self.drag_last = (0, 0)
        self.overlay = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        self.ui = GameUI(self.overlay, state, save_path=save_path)
        self.ui.selected_sys = engine.get_empire(state, state["player"])["capital"]
        self.assets_init()
        self.build_starfield()

    # ------------------------------------------------------------- assets
    def tex(self, path, rgba=False):
        img = pygame.image.load(path).convert_alpha()
        w, h = img.get_size()
        arr = np.frombuffer(pygame.image.tostring(img, "RGBA", False),
                            dtype=np.uint8).reshape(h, w, 4)
        if rgba:
            data = arr[::-1].tobytes()
            comp = 4
        else:
            data = arr[::-1, :, :3].tobytes()
            comp = 3
        t = self.ctx.texture((w, h), comp, data)
        t.filter = (mgl.LINEAR, mgl.LINEAR)
        return t

    def assets_init(self):
        a = assets3d
        self.ship_meshes = {}
        for ship in data.SHIP_ORDER:
            v, n, c, ac, idx = a.build_ship(ship)
            uv = np.zeros((len(v), 2), dtype=np.float32)
            inter = np.column_stack([v, n, c, ac, uv]).astype(np.float32)
            vbo = self.ctx.buffer(inter.tobytes())
            ibo = self.ctx.buffer(idx.tobytes())
            self.ship_meshes[ship] = self.ctx.vertex_array(
                self.prog_mesh,
                [(vbo, "3f 3f 3f 1f 2f", "in_pos", "in_norm", "in_col",
                  "in_acc", "in_uv")], index_buffer=ibo, index_element_size=4)
        v, n, uv, idx = a.sphere_mesh()
        c = np.ones((len(v), 3), dtype=np.float32)
        ac = np.zeros(len(v), dtype=np.float32)
        inter = np.column_stack([v, n, c, ac, uv]).astype(np.float32)
        vbo = self.ctx.buffer(inter.tobytes())
        ibo = self.ctx.buffer(idx.tobytes())
        self.sphere_vao = self.ctx.vertex_array(
            self.prog_mesh,
            [(vbo, "3f 3f 3f 1f 2f", "in_pos", "in_norm", "in_col",
              "in_acc", "in_uv")], index_buffer=ibo, index_element_size=4)

        self.planet_tex = {}
        for i, ptype in enumerate(data.PLANET_TYPES):
            path = a.planet_texture(ptype[0], 100 + i * 13)
            self.planet_tex[ptype[0]] = self.tex(path)
        self.glow_tex = self.tex(a.glow_texture(), rgba=True)
        self.nebula_tex = {}
        for i in range(7):
            self.nebula_tex[i] = self.tex(a.nebula_texture(11 + i * 7), rgba=True)
        self.font_path, self.cell_w, self.cell_h = a.font_atlas()
        self.font_tex = self.tex(self.font_path, rgba=True)

        self.lines = Batch(self.ctx, self.prog_line, "3f 4f",
                           ("in_pos", "in_col"), 2 * 1024 * 1024)
        self.sprites = Batch(self.ctx, self.prog_spr, "2f 2f 4f",
                             ("in_pos", "in_uv", "in_col"), 8 * 1024 * 1024)
        self.overlay_tex = self.ctx.texture((WIN_W, WIN_H), 4)
        self.overlay_tex.filter = (mgl.LINEAR, mgl.LINEAR)
        quad = np.array([
            -1, -1, 0, 0, 1, 1, 1, 1,
            -1, 1, 0, 1, 1, 1, 1, 1,
            1, -1, 1, 0, 1, 1, 1, 1,
            -1, 1, 0, 1, 1, 1, 1, 1,
            1, -1, 1, 0, 1, 1, 1, 1,
            1, 1, 1, 1, 1, 1, 1, 1,
        ], dtype=np.float32)
        self.overlay_vao = self.ctx.vertex_array(
            self.prog_spr,
            [(self.ctx.buffer(quad.tobytes()), "2f 2f 4f",
              "in_pos", "in_uv", "in_col")])

    def build_starfield(self):
        rng = np.random.default_rng(9182)
        n = 1600
        dirs = rng.normal(size=(n, 3))
        dirs /= np.linalg.norm(dirs, axis=1)[:, None]
        self.stars = dirs * 120.0
        self.star_cols = rng.uniform(0.55, 1.0, size=(n, 3))

    # --------------------------------------------------------------- math
    def matrices(self):
        proj = perspective(0.92, WIN_W / WIN_H, 0.1, 500.0)
        view = self.cam.view()
        return proj, view, proj @ view

    @staticmethod
    def upload_m4(prog, name, m):
        # Flat tuple in column-major order is the reliable path for mat4.
        prog[name].value = tuple(float(x) for x in np.asarray(m).T.flatten())

    def project(self, point, vp):
        p = vp @ np.array([point[0], point[1], point[2], 1.0], dtype=np.float32)
        if p[3] <= 0.001:
            return None
        x, y = p[0] / p[3], p[1] / p[3]
        return ((x * 0.5 + 0.5) * WIN_W, (1 - (y * 0.5 + 0.5)) * WIN_H)

    # -------------------------------------------------------------- sprite
    def sprite(self, out, sx, sy, w, h, col=(1, 1, 1, 1), uv=(0, 0, 1, 1)):
        x0, x1 = sx - w / 2, sx + w / 2
        y0, y1 = sy - h / 2, sy + h / 2
        ax, ay = x0 / WIN_W * 2 - 1, 1 - y0 / WIN_H * 2
        bx, by = x1 / WIN_W * 2 - 1, 1 - y1 / WIN_H * 2
        u0, v0, u1, v1 = uv
        out.extend([
            ax, by, u0, v0, *col, bx, by, u1, v0, *col, ax, ay, u0, v1, *col,
            ax, ay, u0, v1, *col, bx, by, u1, v0, *col, bx, ay, u1, v1, *col])

    def texture_sprite(self, out, img_pos, size, colour, tex_uv=(0, 0, 1, 1)):
        self.sprite(out, img_pos[0], img_pos[1], size, size, colour, tex_uv)

    def add_text(self, out, s, x, y, height=17, colour=(1, 1, 1, 1)):
        scale = height / self.cell_h
        cw = self.cell_w * scale
        for k, ch in enumerate(s[:120]):
            code = ord(ch)
            if code < 32 or code > 126 or ch == " ":
                continue
            idx = code - 32
            col, row = idx % 16, idx // 16
            u0, u1 = col / 16, (col + 1) / 16
            v0, v1 = 1 - (row + 1) / 6, 1 - row / 6
            self.sprite(out, x + k * cw * 0.62 + cw / 2, y + height / 2,
                        cw * 0.92, height, colour, (u0, v0, u1, v1))
        return x + len(s) * cw * 0.62

    # ------------------------------------------------------------- drawing
    def set_mesh_uniforms(self, vp, tint=(1, 1, 1), light=(0.5, 0.8, 0.3),
                          emissive=0.0, alpha=1.0, textured=False):
        p = self.prog_mesh
        self.upload_m4(p, "u_mvp", vp)
        p["u_tint"].value = tuple(float(x) for x in tint)
        p["u_light"].value = tuple(float(x) for x in light)
        p["u_eye"].value = tuple(float(x) for x in self.cam.eye())
        p["u_emissive"].value = float(emissive)
        p["u_alpha"].value = float(alpha)
        p["u_textured"].value = 1 if textured else 0

    def draw_mesh(self, mesh, vp, pos, rot_y=0.0, rot_x=0.0, scale=1.0,
                  tint=(1, 1, 1), **kwargs):
        m = model_matrix(pos, rot_y, rot_x, scale)
        self.set_mesh_uniforms(vp, tint=tint, **kwargs)
        self.upload_m4(self.prog_mesh, "u_model", m)
        self.prog_mesh["u_normal"].value = tuple(
            float(x) for x in np.asarray(m[:3, :3]).T.flatten())
        mesh.render(mgl.TRIANGLES)

    def draw_sphere(self, vp, pos, radius, tint=(1, 1, 1),
                    texture=None, emissive=0.0, alpha=1.0):
        self.set_mesh_uniforms(vp, tint=tint, emissive=emissive, alpha=alpha,
                               textured=texture is not None)
        if texture is not None:
            texture.use(location=0)
            self.prog_mesh["u_tex"].value = 0
        self.draw_mesh(self.sphere_vao, vp, pos, scale=radius,
                       tint=tint, emissive=emissive, alpha=alpha,
                       textured=texture is not None)

    def draw_background(self, vp, sprites):
        # Screen-space sprites must never write depth, or they hide all geometry.
        self.ctx.depth_mask = False
        # Nebulae first, far away and additive. Each texture gets its own draw.
        self.prog_spr["u_mvp"].write(np.eye(4, dtype=np.float32).tobytes())
        nebulae = []
        for i in range(7):
            phase = self.time * 0.006 + i * 1.3
            sx = (0.16 + 0.7 * (0.5 + 0.5 * math.sin(phase))) * WIN_W
            sy = (0.15 + 0.7 * (0.5 + 0.5 * math.cos(phase * 0.8 + i))) * WIN_H
            nebulae.clear()
            self.texture_sprite(nebulae, (sx, sy), 700, (0.62, 0.48, 0.92, 0.46))
            self.nebula_tex[i].use(location=0)
            self.prog_spr["u_tex"].value = 0
            self.prog_spr["u_textured"].value = 1
            self.sprites.draw(nebulae, mgl.TRIANGLES)
        # Solid stars follow in the caller's batch.
        self.prog_spr["u_textured"].value = 0
        eye = self.cam.eye()
        for p, c in zip(self.stars, self.star_cols):
            sp = self.project(p, vp)
            if sp and -20 < sp[0] < WIN_W + 20 and -20 < sp[1] < WIN_H + 20:
                self.sprite(sprites, sp[0], sp[1], 2.6, 2.6,
                            (float(c[0]), float(c[1]), float(c[2]), 0.95))

    def draw_galaxy(self):
        vp_proj, view, vp = self.matrices()
        self.ctx.clear(0.015, 0.02, 0.045, 1.0)
        ctx = self.ctx
        ctx.disable(mgl.DEPTH_TEST)
        ctx.blend_func = mgl.SRC_ALPHA, mgl.ONE_MINUS_SRC_ALPHA
        sprites = []
        glows = []
        labels_sprites = []
        self.draw_background(vp, sprites)
        ctx.depth_mask = True

        # Hyperlanes in 3D.
        lines = []
        for a, b in self.state["lanes"]:
            sa, sb = self.state["systems"][a], self.state["systems"][b]
            pa, pb = system_world(sa), system_world(sb)
            col = (0.32, 0.37, 0.46, 0.55)
            if self.ui.selected_sys in (a, b):
                col = (0.92, 0.72, 0.32, 0.85)
            lines.extend([*pa, *col, *pb, *col])
        self.upload_m4(self.prog_line, "u_mvp", vp)
        ctx.disable(mgl.DEPTH_TEST)
        self.lines.draw(lines, mgl.LINES)

        # Systems.
        labels = []
        for s in self.state["systems"]:
            pos = system_world(s)
            sp = self.project(pos, vp)
            if sp and -100 < sp[0] < WIN_W + 100 and -100 < sp[1] < WIN_H + 100:
                labels.append((s, sp))
            star_col = tuple(v / 255.0 for v in s["star_color"])
            # Star.
            self.draw_sphere(vp, pos, 0.30, tint=star_col, emissive=0.92)
            # Corona / bloom.
            if sp:
                rad = max(26, min(170, 1500 / max(4, self.cam.distance)))
                self.glow_tex.use(location=0)
                self.prog_spr["u_tex"].value = 0
                self.texture_sprite(glows, sp, rad, (*star_col, 0.72))
            # Planets on orbital rings.
            for k, p in enumerate(s["planets"]):
                a = p["angle"] + self.time * 0.055 * (1 + p["size"] / 12)
                orbit = 0.78 + p["orbit"] / 80.0 * 0.75
                px = pos[0] + math.cos(a) * orbit
                pz = pos[2] + math.sin(a) * orbit * 0.65
                py = pos[1] + math.sin(a * 0.7 + k) * 0.12
                pcol = tuple(v / 255.0 for v in p["color"])
                pr = 0.14 + p["size"] / 70.0
                self.draw_sphere(vp, (px, py, pz), pr,
                                 tint=(1, 1, 1),
                                 texture=self.planet_tex[p["type"]])
                # Atmosphere halo.
                psp = self.project((px, py, pz), vp)
                if psp:
                    self.texture_sprite(glows, psp, pr * 230, (*pcol, 0.42))
                if p["size"] >= 9:
                    ringpts = []
                    steps = 40
                    for i in range(steps + 1):
                        ang = 2 * math.pi * i / steps
                        ringpts.append(np.array([
                            px + math.cos(ang) * pr * 1.7, py,
                            pz + math.sin(ang) * pr * 1.7], dtype=np.float32))
                    rg = []
                    for u, v in zip(ringpts, ringpts[1:]):
                        rg.extend([*u, *pcol, 0.55, *v, *pcol, 0.55])
                    self.upload_m4(self.prog_line, "u_mvp", vp)
                    self.lines.draw(rg, mgl.LINES)
            # Owner ring.
            if s["owner"]:
                oc = data.FACTIONS[s["owner"]]["color"]
                ring = []
                rr = 1.85 + len(s["buildings"]) * 0.07
                steps = 48
                pts = [system_world(s) + np.array([math.cos(2 * math.pi * i / steps) * rr,
                                                   0.0,
                                                   math.sin(2 * math.pi * i / steps) * rr],
                                                  dtype=np.float32)
                       for i in range(steps + 1)]
                for u, v in zip(pts, pts[1:]):
                    ring.extend([*u, *(c / 255.0 for c in oc), 0.9,
                                 *v, *(c / 255.0 for c in oc), 0.9])
                self.upload_m4(self.prog_line, "u_mvp", vp)
                self.lines.draw(ring, mgl.LINES)
            # Fleet ship models.
            fl = [f for f in engine.system_fleets(self.state, s["id"])][:3]
            for fi, f in enumerate(fl):
                fid = f["owner"]
                col = data.FACTIONS[fid]["color"]
                tint = tuple(min(1.6, c / 150.0) for c in col)
                count = min(5, sum(f["ships"].values()))
                main_type = max(f["ships"], key=f["ships"].get)
                for k in range(count):
                    ang = a * 0.2 + fi * 1.5 + k * 2.1
                    fp = pos + np.array([math.cos(ang) * 1.15,
                                         0.42 + k * 0.10,
                                         math.sin(ang) * 1.15], dtype=np.float32)
                    self.draw_mesh(self.ship_meshes[main_type], vp, fp,
                                   rot_y=-ang, scale=0.22, tint=tint,
                                   emissive=0.15)

        # Selected-system brackets as screen-space marks.
        for s, sp in labels:
            if s["id"] == self.ui.selected_sys:
                r = 30 + math.sin(self.time * 2.2) * 3
                col = (0.93, 0.76, 0.38, 0.95)
                self.sprite(sprites, sp[0], sp[1] - r, 14, 3, col)
                self.sprite(sprites, sp[0], sp[1] + r, 14, 3, col)
                self.sprite(sprites, sp[0] - r, sp[1], 3, 14, col)
                self.sprite(sprites, sp[0] + r, sp[1], 3, 14, col)
            oc = data.FACTIONS[s["owner"]]["color"] if s["owner"] else (215, 220, 235)
            self.add_text(labels_sprites, s["name"], sp[0] - 40, sp[1] + 22,
                          15, (oc[0] / 255, oc[1] / 255, oc[2] / 255, 0.95))

        # Textured glows and labels each with their own texture, then solids.
        ctx.depth_mask = False
        ctx.blend_func = mgl.SRC_ALPHA, mgl.ONE
        self.glow_tex.use(location=0)
        self.prog_spr["u_tex"].value = 0
        self.prog_spr["u_textured"].value = 1
        self.sprites.draw(glows, mgl.TRIANGLES)
        self.font_tex.use(location=0)
        self.sprites.draw(labels_sprites, mgl.TRIANGLES)
        ctx.blend_func = mgl.SRC_ALPHA, mgl.ONE_MINUS_SRC_ALPHA
        self.prog_spr["u_textured"].value = 0
        self.sprites.draw(sprites, mgl.TRIANGLES)

    def draw_battle(self, battle):
        vp_proj, view, vp = self.matrices()
        self.ctx.clear(0.02, 0.03, 0.05, 1.0)
        sprites = []
        self.draw_background(vp, sprites)
        self.ctx.depth_mask = True
        # Battle plane: tactical screen coordinates mapped into XZ.
        for s in battle.ships:
            if s["hull"] <= 0:
                continue
            p = np.array([(s["x"] - WIN_W / 2) / 60.0, 0.0,
                          (s["y"] - WIN_H / 2) / 60.0], dtype=np.float32)
            col = data.FACTIONS[s["owner"]]["color"]
            tint = tuple(min(1.7, c / 145.0) for c in col)
            # Engine wake.
            if len(s["trail"]) > 1:
                wake = []
                prev = np.array([(s["trail"][0][0] - WIN_W / 2) / 60.0, 0.0,
                                 (s["trail"][0][1] - WIN_H / 2) / 60.0],
                                dtype=np.float32)
                for t in s["trail"][1:] + [(s["x"], s["y"])]:
                    cur = np.array([(t[0] - WIN_W / 2) / 60.0, 0.0,
                                    (t[1] - WIN_H / 2) / 60.0], dtype=np.float32)
                    cc = tuple(v / 255.0 for v in col)
                    wake.extend([*prev, *cc, 0.6, *cur, *cc, 0.6])
                    prev = cur
                self.upload_m4(self.prog_line, "u_mvp", vp)
                self.lines.draw(wake, mgl.LINES)
            self.draw_mesh(self.ship_meshes[s["type"]], vp, p,
                           rot_y=-s["angle"], scale=0.55, tint=tint,
                           emissive=0.20)
            sp = self.project(p, vp)
            if sp:
                frac = max(0, s["hull"] / s["max"])
                lc = (0.35, 0.85, 0.45, 0.95) if s["side"] == 0 else (0.95, 0.35, 0.32, 0.95)
                bw = 46
                self.sprite(sprites, sp[0], sp[1] - 44, bw + 2, 7, (0.02, 0.03, 0.05, 0.95))
                self.sprite(sprites, sp[0] - bw / 2 + bw * frac / 2, sp[1] - 44,
                            bw * frac, 4, lc)
                if s["maxshield"] > 0:
                    sf = max(0, s["shield"] / s["maxshield"])
                    self.sprite(sprites, sp[0] - bw / 2 + bw * sf / 2, sp[1] - 51,
                                bw * sf, 3, (0.35, 0.7, 1.0, 0.9))
                if s["selected"]:
                    self.sprite(sprites, sp[0], sp[1], 62, 2, (0.95, 0.78, 0.38, 0.9))
                    self.sprite(sprites, sp[0], sp[1], 2, 62, (0.95, 0.78, 0.38, 0.9))
        # Laser fire in 3D.
        lines = []
        for laser in battle.lasers:
            a = np.array([(laser["x1"] - WIN_W / 2) / 60.0, 0.0,
                          (laser["y1"] - WIN_H / 2) / 60.0], dtype=np.float32)
            b = np.array([(laser["x2"] - WIN_W / 2) / 60.0, 0.0,
                          (laser["y2"] - WIN_H / 2) / 60.0], dtype=np.float32)
            c = tuple(v / 255.0 for v in laser["color"])
            lines.extend([*a, *c, 1.0, *b, *c, 1.0])
        self.upload_m4(self.prog_line, "u_mvp", vp)
        self.lines.draw(lines, mgl.LINES)
        self.ctx.depth_mask = False
        self.prog_spr["u_textured"].value = 0
        self.sprites.draw(sprites, mgl.TRIANGLES)

    def draw_overlay(self):
        ov = self.overlay
        ov.fill((0, 0, 0, 0))
        ui = self.ui
        ui.clickables = []
        if ui.battle:
            self.battle_hud(ov, ui.battle)
        else:
            ui.draw_topbar()
            ui.draw_sidebar()
            ui.draw_bottom()
            if ui.mode == "tech":
                ui.draw_tech()
            elif ui.mode == "help":
                ui.draw_help()
            elif ui.state["game_over"]:
                ui.draw_gameover()
        ui.draw_toast()
        arr = np.frombuffer(pygame.image.tostring(ov, "RGBA", False),
                            dtype=np.uint8).reshape(WIN_H, WIN_W, 4)
        self.overlay_tex.write(arr[::-1].tobytes())
        self.overlay_tex.use(location=0)
        self.prog_spr["u_tex"].value = 0
        self.prog_spr["u_textured"].value = 1
        self.prog_spr["u_mvp"].write(np.eye(4, dtype=np.float32).tobytes())
        self.ctx.depth_mask = False
        self.ctx.blend_func = mgl.SRC_ALPHA, mgl.ONE_MINUS_SRC_ALPHA
        self.overlay_vao.render(mgl.TRIANGLES)
        self.ctx.depth_mask = True

    def battle_hud(self, surf, battle):
        r = pygame.Rect(0, 0, WIN_W, 44)
        panel(surf, r, (12, 17, 27), (108, 82, 40), 0)
        text(surf, "TACTICAL ENGAGEMENT", 20, 13, F(16, True, True), GOLD)
        text(surf, battle.system_name.upper(), 240, 15, F(12, True), TEXT)
        a = len(battle.alive(0))
        d = len(battle.alive(1))
        text(surf, "YOUR FLEET %d/%d" % (a, battle.total_a), 450, 15,
             F(12, True), GOOD)
        text(surf, "ENEMY %d/%d" % (d, battle.total_d), 650, 15,
             F(12, True), BAD)
        ui = self.ui
        ui.button(surf, pygame.Rect(WIN_W - 470, 7, 110, 30),
                  "SPEED x%d" % battle.speed, "battle_speed", small=True)
        ui.button(surf, pygame.Rect(WIN_W - 350, 7, 110, 30),
                  "AUTO-RESOLVE", "battle_auto", accent=True, small=True)
        ui.button(surf, pygame.Rect(WIN_W - 230, 7, 100, 30),
                  "RETREAT", "battle_retreat", small=True)
        ui.button(surf, pygame.Rect(WIN_W - 120, 7, 105, 30),
                  "PAUSED" if battle.paused else "PAUSE [ESC]",
                  "battle_pause", small=True)
        text(surf, "3D FLEET ACTION  ·  left-click ship to select  ·  right-click enemy to focus fire",
             WIN_W // 2, WIN_H - 26, F(12), MUTED, "ct", False)

    # --------------------------------------------------------------- input
    def handle_click(self, pos):
        ui = self.ui
        for rect, action, arg, enabled in reversed(ui.clickables):
            if rect.collidepoint(pos):
                if enabled:
                    ui.do_action(action, arg, pos)
                else:
                    ui.notice = "Not available"
                return
        if ui.battle:
            b = ui.battle
            _, _, vp = self.matrices()
            for s in b.ships:
                if s["hull"] <= 0 or s["side"] != 0:
                    continue
                p = np.array([(s["x"] - WIN_W / 2) / 60.0, 0.0,
                              (s["y"] - WIN_H / 2) / 60.0], dtype=np.float32)
                sp = self.project(p, vp)
                if sp and math.hypot(sp[0] - pos[0], sp[1] - pos[1]) < 28:
                    for other in b.ships:
                        other["selected"] = False
                    s["selected"] = True
                    ui.notice = "Ship selected - right-click an enemy"
                    return
            return
        if ui.mode != "map":
            return
        _, _, vp = self.matrices()
        best = None
        for s in self.state["systems"]:
            sp = self.project(system_world(s), vp)
            if not sp:
                continue
            dist = math.hypot(sp[0] - pos[0], sp[1] - pos[1])
            if dist < 30 and (best is None or dist < best[1]):
                best = (s["id"], dist)
        if best:
            if ui.targeting and ui.selected_fleet:
                ok, why = engine.move_fleet(self.state, ui.selected_fleet, best[0])
                ui.notice = why
                if ok:
                    ui.targeting = False
            else:
                ui.do_action("select_system", best[0])
                fl = [f for f in engine.system_fleets(self.state, best[0])
                      if f["owner"] == self.state["player"]]
                ui.selected_fleet = fl[0]["id"] if fl else None
                self.cam.target = system_world(self.state["systems"][best[0]])
                self.cam.distance = min(self.cam.distance, 10.0)

    def events(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return False
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE and self.ui.battle:
                    self.ui.battle.paused = not self.ui.battle.paused
                    self.ui.notice = ("Battle paused" if self.ui.battle.paused
                                      else "Battle resumed")
                    continue
                self.ui.handle_event(ev)
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                if ev.button == 1:
                    self.handle_click(ev.pos)
                elif ev.button == 3 and self.ui.battle:
                    self.ui.battle.right_click(ev.pos)
                else:
                    self.dragging = True
                    self.drag_last = ev.pos
            elif ev.type == pygame.MOUSEBUTTONUP:
                self.dragging = False
            elif ev.type == pygame.MOUSEMOTION and self.dragging:
                dx = ev.pos[0] - self.drag_last[0]
                dy = ev.pos[1] - self.drag_last[1]
                if ev.buttons & 4:  # middle drag pans
                    self.cam.target[0] -= dx * 0.015 * self.cam.distance / 12
                    self.cam.target[2] -= dy * 0.015 * self.cam.distance / 12
                else:
                    self.cam.yaw -= dx * 0.006
                    self.cam.pitch = max(0.12, min(1.45, self.cam.pitch + dy * 0.005))
                self.drag_last = ev.pos
            elif ev.type == pygame.MOUSEWHEEL:
                self.cam.distance = max(2.2, min(38.0,
                                      self.cam.distance * (0.9 if ev.y > 0 else 1.11)))
        return True

    def spawn_test_battle(self):
        """Dev shortcut: stage a fleet action against the nearest rival world."""
        st = self.state
        pid = st["player"]
        cap = engine.get_empire(st, pid)["capital"]
        enemy = next((s["id"] for s in st["systems"]
                      if s["owner"] and s["owner"] != pid), cap)
        a = engine.new_fleet(st, pid, enemy,
                             {"frigate": 4, "cruiser": 3, "battleship": 1},
                             "Imperial Strike Fleet")
        rival = next(f for f, e in st["empires"].items() if e["alive"] and f != pid)
        d = engine.new_fleet(st, rival, enemy,
                             {"frigate": 5, "cruiser": 2, "carrier": 1},
                             "Rival Fleet")
        event = {"type": "battle", "system": enemy, "attackers": [a],
                 "defenders": [d], "attacker": pid, "defender": rival,
                 "resolved": False}
        self.ui.battle = TacticalBattle(self.ui, event)
        self.ui.battle.paused = True  # inspect the staging before engaging
        self.ui.notice = "Battle stations! ESC to resume"

    def update_camera(self, dt):
        keys = pygame.key.get_pressed()
        if not self.ui.battle:
            if keys[pygame.K_q]:
                self.cam.yaw -= dt * 0.8
            if keys[pygame.K_e]:
                self.cam.yaw += dt * 0.8
            if keys[pygame.K_r]:
                self.cam.pitch = min(1.45, self.cam.pitch + dt * 0.6)
            if keys[pygame.K_f]:
                self.cam.pitch = max(0.12, self.cam.pitch - dt * 0.6)
            if keys[pygame.K_LEFT]:
                self.cam.target[0] -= dt * 4
            if keys[pygame.K_RIGHT]:
                self.cam.target[0] += dt * 4
            if keys[pygame.K_UP]:
                self.cam.target[2] -= dt * 4
            if keys[pygame.K_DOWN]:
                self.cam.target[2] += dt * 4
        else:
            self.cam.yaw = 0.0
            self.cam.pitch = 1.02
            self.cam.distance = 19.0
            self.cam.target[:] = (0.0, 0.0, 0.0)

    def run(self):
        clock = pygame.time.Clock()
        was_battle = False
        while True:
            dt = min(0.05, clock.tick(60) / 1000.0)
            if not self.events():
                break
            self.time += dt
            self.update_camera(dt)
            if self.ui.battle:
                was_battle = True
                battle = self.ui.battle
                if not battle.paused:
                    battle.update(dt * battle.speed)
                if self.ui.battle:
                    self.draw_battle(self.ui.battle)
                else:
                    self.draw_galaxy()
            else:
                if was_battle:
                    was_battle = False
                    self.cam.distance = 14.0
                    self.cam.pitch = 0.88
                self.draw_galaxy()
            self.draw_overlay()
            pygame.display.flip()
        pygame.quit()


def run_3d(state=None, save_path="save.json", demo_battle=False, closeup=False):
    pygame.init()
    if state is None:
        state = engine.new_game()
    view = View3D(state, save_path=save_path)
    if demo_battle:
        view.spawn_test_battle()
    if closeup:
        cap = engine.get_empire(state, state["player"])["capital"]
        view.cam.target = system_world(state["systems"][cap])
        view.cam.distance = 3.8
        view.cam.pitch = 0.42
    view.run()
