"""pygame frontend: galactic map, gothic HUD, tech tree and real-time battles."""

import math
import os
import random

import pygame

from . import ai, data, engine

WIN_W, WIN_H = 1440, 900
TOP_H, SIDE_W, BOTTOM_H = 66, 358, 48
MAP_RECT = pygame.Rect(0, TOP_H, WIN_W - SIDE_W, WIN_H - TOP_H - BOTTOM_H)
SIDE_RECT = pygame.Rect(WIN_W - SIDE_W, TOP_H, SIDE_W, WIN_H - TOP_H - BOTTOM_H)
BOTTOM_RECT = pygame.Rect(0, WIN_H - BOTTOM_H, WIN_W, BOTTOM_H)

INK = (9, 12, 21)
PANEL = (17, 23, 36)
PANEL2 = (24, 32, 49)
EDGE = (62, 72, 92)
GOLD = (222, 183, 104)
GOLD_DARK = (108, 82, 40)
TEXT = (228, 232, 242)
MUTED = (139, 151, 172)
DIM = (91, 102, 122)
GOOD = (128, 200, 140)
BAD = (224, 108, 96)
CYAN = (126, 198, 216)

_font_cache = {}


def F(size, bold=False, serif=False):
    key = (size, bold, serif)
    if key not in _font_cache:
        name = "georgia" if serif else "consolas"
        f = pygame.font.SysFont(name, size, bold=bold)
        if not f or f.get_height() < size * 0.7:
            f = pygame.font.Font(None, size)
        _font_cache[key] = f
    return _font_cache[key]


def text(surf, s, x, y, font=None, color=TEXT, align="tl", shadow=True):
    font = font or F(15)
    t = font.render(str(s), True, color)
    r = t.get_rect()
    # Accept both "horizontal,vertical" and "vertical,horizontal" codes.
    if len(align) == 2 and align[0] in "tcb" and align[1] in "lcr":
        h, v = align[1], align[0]
    else:
        h, v = align[0], align[1]
    if h == "c":
        r.centerx = x
    elif h == "r":
        r.right = x
    else:
        r.left = x
    if v == "c":
        r.centery = y
    elif v == "b":
        r.bottom = y
    else:
        r.top = y
    if shadow:
        sh = font.render(str(s), True, (0, 0, 0))
        surf.blit(sh, (r.x + 1, r.y + 1))
    surf.blit(t, r)
    return r


def panel(surf, rect, fill=PANEL, border=EDGE, radius=6, alpha=255):
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(s, (*fill, alpha), (0, 0, rect.width, rect.height),
                     border_radius=radius)
    if border:
        pygame.draw.rect(s, (*border, alpha), (0, 0, rect.width, rect.height),
                         1, border_radius=radius)
    pygame.draw.line(s, (*GOLD_DARK, alpha), (8, 2), (rect.width - 8, 2))
    surf.blit(s, rect.topleft)


def glow_surface(color, radius):
    r = max(2, int(radius))
    s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
    for i in range(r, 0, -1):
        a = int(78 * (1 - i / r) ** 2)
        pygame.draw.circle(s, (*color, a), (r, r), i)
    return s


class GameUI:
    def __init__(self, screen, state, save_path="save.json"):
        self.screen = screen
        self.state = state
        self.save_path = save_path
        self.cam = {"x": engine.WORLD_W / 2, "y": engine.WORLD_H / 2, "z": 0.86}
        self.clock = pygame.time.Clock()
        self.t = 0.0
        self.clickables = []
        self.selected_sys = engine.get_empire(state, state["player"])["capital"]
        self.selected_fleet = None
        self.targeting = False
        self.mode = "map"          # map | tech | help | gameover
        self.battle = None
        self.pending_battles = []
        self.toast = None
        self.toast_t = 0.0
        self.notice = ""
        self.dragging = False
        self.drag_last = (0, 0)
        self.bg = self._make_background()
        self.bg_scaled = None
        self.bg_scaled_zoom = None
        self.glows = {}
        self.planets = {}
        self.sprites = {}
        self._prepare_info_surfaces()

    # ------------------------------------------------------------- assets
    def _glow(self, color, radius):
        key = (tuple(color[:3]), int(radius))
        if key not in self.glows:
            self.glows[key] = glow_surface(color[:3], radius)
        return self.glows[key]

    def _make_background(self):
        rng = random.Random(4242)
        s = pygame.Surface((engine.WORLD_W, engine.WORLD_H))
        s.fill((7, 10, 19))
        # Nebula clouds, pre-rendered once at several scales.
        palette = [(78, 52, 118), (36, 76, 112), (96, 54, 62), (40, 92, 92)]
        for _ in range(26):
            col = rng.choice(palette)
            radius = rng.randint(90, 240)
            g = glow_surface(col, radius)
            g.set_alpha(rng.randint(30, 70))
            s.blit(g, (rng.randrange(0, engine.WORLD_W) - radius,
                       rng.randrange(0, engine.WORLD_H) - radius))
        # Dust lanes.
        cloud = pygame.Surface((engine.WORLD_W, engine.WORLD_H), pygame.SRCALPHA)
        for _ in range(70):
            x, y = rng.randrange(engine.WORLD_W), rng.randrange(engine.WORLD_H)
            pygame.draw.ellipse(cloud, (120, 130, 160, rng.randint(3, 9)),
                                (x, y, rng.randint(60, 220), rng.randint(20, 70)))
        s.blit(cloud, (0, 0))
        # Stars.
        for _ in range(1250):
            x, y = rng.randrange(engine.WORLD_W), rng.randrange(engine.WORLD_H)
            b = rng.randint(60, 225)
            sz = 1 if rng.random() < 0.88 else 2
            col = (b, b, min(255, b + 18))
            pygame.draw.circle(s, col, (x, y), sz)
        for _ in range(22):
            x, y = rng.randrange(engine.WORLD_W), rng.randrange(engine.WORLD_H)
            col = rng.choice([(180, 208, 255), (255, 222, 180), (255, 190, 190)])
            pygame.draw.circle(s, col, (x, y), 1)
            g = glow_surface(col, 13)
            s.blit(g, (x - 13, y - 13))
        return s

    def _prepare_info_surfaces(self):
        self.logo = pygame.Surface((210, 40), pygame.SRCALPHA)
        for i in range(4):
            pygame.draw.polygon(self.logo, (*GOLD, 190 - i * 30),
                                [(6 + i * 5, 6), (16 + i * 5, 20),
                                 (6 + i * 5, 34), (11 + i * 5, 20)])
        text(self.logo, "WARHAMMER", 30, 4, F(15, True, True), GOLD)
        text(self.logo, "E M P I R E", 30, 22, F(11, False, True), MUTED)

    def planet_sprite(self, color, size):
        key = (tuple(color[:3]), size)
        if key in self.planets:
            return self.planets[key]
        pad = 3
        d = size * 2 + pad * 2
        s = pygame.Surface((d, d), pygame.SRCALPHA)
        c = (d // 2, d // 2)
        base = tuple(max(0, int(v * 0.55)) for v in color[:3])
        pygame.draw.circle(s, base, c, size)
        pygame.draw.circle(s, color[:3], c, size - 1)
        # Lit crescent and terminator.
        hi = tuple(min(255, int(v * 1.25) + 20) for v in color[:3])
        pygame.draw.circle(s, (*hi, 120), (c[0] - size // 3, c[1] - size // 3),
                           max(2, size // 2))
        pygame.draw.circle(s, (4, 6, 12, 150), (c[0] + size // 3, c[1] + size // 3),
                           size - 2)
        pygame.draw.circle(s, (*hi, 70), (c[0] - size // 3, c[1] - size // 3),
                           max(2, size // 3))
        if size >= 9:
            pygame.draw.ellipse(s, (*color[:3], 90),
                                (c[0] - size - 3, c[1] - 3, size * 2 + 6, 6), 1)
        self.planets[key] = s
        return s

    def ship_sprite(self, style, size, color):
        key = (style, size, tuple(color[:3]))
        if key in self.sprites:
            return self.sprites[key]
        s = pygame.Surface((size * 3, size * 3), pygame.SRCALPHA)
        c = (int(size * 1.5), int(size * 1.5))
        col = color[:3]
        dark = tuple(max(0, int(v * 0.35)) for v in col)
        hi = tuple(min(255, int(v * 1.3) + 18) for v in col)

        def poly(points, fill, outline=None):
            pts = [(c[0] + x * size, c[1] + y * size) for x, y in points]
            pygame.draw.polygon(s, fill, pts)
            if outline:
                pygame.draw.polygon(s, outline, pts, 1)

        if style == "imperium":
            poly([(1.0, 0), (-0.7, -0.55), (-0.4, 0), (-0.7, 0.55)], col, dark)
            poly([(0.55, 0), (-0.3, -0.28), (-0.2, 0.28)], hi)
            pygame.draw.circle(s, (245, 226, 160), (c[0] - size // 4, c[1]), 2)
        elif style == "ork":
            poly([(0.9, 0), (-0.3, -0.75), (-0.85, -0.5), (-0.6, 0.6),
                  (-0.2, 0.75)], col, dark)
            poly([(0.5, 0), (-0.2, -0.35), (-0.35, 0.35)], hi)
            pygame.draw.rect(s, (60, 48, 30),
                             (c[0] - size, c[1] - 2, int(size * 0.5), 4))
        elif style == "eldar":
            poly([(1.1, 0), (0.0, -0.42), (-0.95, -0.16), (-0.55, 0),
                  (-0.95, 0.16), (0.0, 0.42)], col, dark)
            pygame.draw.line(s, hi, (c[0] - size // 2, c[1]),
                             (c[0] + size, c[1]), 1)
        elif style == "chaos":
            poly([(1.0, 0), (0.2, -0.5), (0.0, -0.85), (-0.25, -0.4),
                  (-0.9, -0.25), (-0.55, 0), (-0.9, 0.25), (-0.25, 0.4),
                  (0.0, 0.85), (0.2, 0.5)], col, dark)
            poly([(0.5, 0), (-0.15, -0.28), (-0.1, 0.28)], hi)
        else:  # neutral / unknown
            poly([(1, 0), (-0.7, -0.6), (-0.4, 0), (-0.7, 0.6)], col, dark)
        # Engine bloom and weapon mounts give every class some readable detail.
        pygame.draw.circle(s, (255, 202, 128, 200),
                           (c[0] - int(size * 0.78), c[1]), max(1, size // 3))
        for oy in (-0.34, 0.34):
            pygame.draw.circle(s, hi, (c[0], int(c[1] + oy * size)),
                               max(1, size // 5))
        self.sprites[key] = s
        return s

    # ---------------------------------------------------------- coordinates
    def world_to_map(self, wx, wy):
        z = self.cam["z"]
        return ((wx - self.cam["x"]) * z + MAP_RECT.w / 2,
                (wy - self.cam["y"]) * z + MAP_RECT.h / 2)

    def map_to_world(self, mx, my):
        z = self.cam["z"]
        return (mx - MAP_RECT.w / 2) / z + self.cam["x"], \
               (my - MAP_RECT.h / 2) / z + self.cam["y"]

    def screen_to_world(self, pos):
        return self.map_to_world(pos[0] - MAP_RECT.x, pos[1] - MAP_RECT.y)

    def focus(self, sid):
        s = engine.get_system(self.state, sid)
        self.cam["x"], self.cam["y"] = s["x"], s["y"]

    # ---------------------------------------------------------------- events
    def handle_event(self, ev):
        if ev.type == pygame.QUIT:
            return "quit"
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                if self.battle:
                    self.battle.paused = not self.battle.paused
                    self.notice = "Battle paused" if self.battle.paused else "Battle resumed"
                    return None
                if self.targeting:
                    self.targeting = False
                    self.notice = "Orders cancelled"
                elif self.mode != "map":
                    self.mode = "map"
                return None
            if self.mode == "map" and not self.battle:
                if ev.key in (pygame.K_SPACE, pygame.K_n):
                    self.do_action("end_turn")
                elif ev.key == pygame.K_t:
                    self.mode = "tech"
                elif ev.key == pygame.K_h:
                    self.mode = "help"
                elif ev.key == pygame.K_f and self.selected_fleet:
                    f = engine.get_fleet(self.state, self.selected_fleet)
                    if f:
                        self.focus(f["system"])
                elif ev.key in (pygame.K_PLUS, pygame.K_EQUALS):
                    self.zoom(1.15)
                elif ev.key == pygame.K_MINUS:
                    self.zoom(1 / 1.15)
            elif self.mode == "tech" and ev.key == pygame.K_t:
                self.mode = "map"
        elif ev.type == pygame.MOUSEWHEEL:
            if self.mode == "map" and not self.battle and MAP_RECT.collidepoint(pygame.mouse.get_pos()):
                self.zoom(1.12 if ev.y > 0 else 1 / 1.12)
        elif ev.type == pygame.MOUSEBUTTONDOWN:
            if ev.button in (2, 3) and not self.battle:
                self.dragging = True
                self.drag_last = ev.pos
            elif ev.button == 1:
                self.handle_click(ev.pos)
            elif ev.button == 3 and self.battle:
                self.battle.right_click(ev.pos)
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button in (2, 3):
            self.dragging = False
        elif ev.type == pygame.MOUSEMOTION and self.dragging:
            dx, dy = ev.pos[0] - self.drag_last[0], ev.pos[1] - self.drag_last[1]
            z = self.cam["z"]
            self.cam["x"] -= dx / z
            self.cam["y"] -= dy / z
            self.cam["x"] = max(0, min(engine.WORLD_W, self.cam["x"]))
            self.cam["y"] = max(0, min(engine.WORLD_H, self.cam["y"]))
            self.drag_last = ev.pos
        if self.dragging and pygame.mouse.get_focused():
            pass
        # keyboard panning is sampled in update()
        return None

    def zoom(self, factor):
        before = self.screen_to_world(pygame.mouse.get_pos())
        self.cam["z"] = max(0.45, min(2.2, self.cam["z"] * factor))
        after = self.screen_to_world(pygame.mouse.get_pos())
        self.cam["x"] += before[0] - after[0]
        self.cam["y"] += before[1] - after[1]

    def handle_click(self, pos):
        for rect, action, arg, enabled in reversed(self.clickables):
            if rect.collidepoint(pos):
                if enabled:
                    self.do_action(action, arg, pos)
                else:
                    self.notice = "Not available"
                return
        if self.battle:
            for s in self.battle.ships:
                if s["hull"] > 0 and s["side"] == 0 and \
                        math.hypot(s["x"] - pos[0], s["y"] - pos[1]) < 24:
                    for other in self.battle.ships:
                        other["selected"] = False
                    s["selected"] = True
                    self.notice = "Ship selected - right-click an enemy to focus fire"
                    return
            return
        if MAP_RECT.collidepoint(pos) and not self.battle and self.mode == "map":
            wx, wy = self.screen_to_world(pos)
            best = None
            for s in self.state["systems"]:
                d = math.hypot(s["x"] - wx, s["y"] - wy)
                if d < 28 / self.cam["z"] and (best is None or d < best[1]):
                    best = (s["id"], d)
            if best:
                if self.targeting and self.selected_fleet:
                    ok, why = engine.move_fleet(self.state, self.selected_fleet, best[0])
                    self.notice = why
                    if ok:
                        self.targeting = False
                else:
                    self.selected_sys = best[0]
                    fl = [f for f in engine.system_fleets(self.state, best[0])
                          if f["owner"] == self.state["player"]]
                    self.selected_fleet = fl[0]["id"] if fl else None

    def button(self, surf, rect, label, action, arg=None, enabled=True,
               accent=False, small=False):
        mouse = pygame.mouse.get_pos()
        mpos = mouse if surf is self.screen else (
            mouse[0] - surf.get_abs_offset()[0],
            mouse[1] - surf.get_abs_offset()[1])
        hover = rect.collidepoint(mpos)
        f = F(11 if small else 13, bold=True)
        fill = (42, 54, 78) if hover and enabled else (28, 37, 55)
        if accent and enabled:
            fill = (120, 92, 42) if hover else (86, 66, 32)
        if not enabled:
            fill = (24, 28, 38)
        pygame.draw.rect(surf, fill, rect, border_radius=4)
        pygame.draw.rect(surf, GOLD_DARK if not accent else GOLD, rect, 1,
                         border_radius=4)
        text(surf, label, rect.centerx, rect.centery, f,
             TEXT if enabled else DIM, "cc", shadow=False)
        self.clickables.append((rect, action, arg, enabled))
        return hover

    # ---------------------------------------------------------------- update
    def update(self, dt):
        self.t += dt
        if self.toast:
            self.toast_t -= dt
            if self.toast_t <= 0:
                self.toast = None
        if self.battle:
            self.battle.update(dt * self.battle.speed)
            return
        keys = pygame.key.get_pressed()
        if self.mode == "map" and not self.targeting:
            pan = 420 * dt / self.cam["z"]
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                self.cam["x"] -= pan
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                self.cam["x"] += pan
            if keys[pygame.K_UP] or keys[pygame.K_w]:
                self.cam["y"] -= pan
            if keys[pygame.K_DOWN] or keys[pygame.K_s]:
                self.cam["y"] += pan
            self.cam["x"] = max(0, min(engine.WORLD_W, self.cam["x"]))
            self.cam["y"] = max(0, min(engine.WORLD_H, self.cam["y"]))

    def show_toast(self, msg, color=GOLD):
        self.toast = (msg, color)
        self.toast_t = 3.0

    # -------------------------------------------------------------- actions
    def do_action(self, action, arg=None, pos=None):
        st, pid = self.state, self.state["player"]
        if action == "battle_pause" and self.battle:
            self.battle.paused = not self.battle.paused
            self.notice = "Battle paused" if self.battle.paused else "Battle resumed"
        elif action == "battle_speed" and self.battle:
            self.battle.speed = {1: 2, 2: 4, 4: 1}[self.battle.speed]
        elif action == "battle_auto" and self.battle:
            ev = self.battle.event
            name = engine.get_system(st, ev["system"])["name"]
            self.battle = None
            self.pending_battles = []
            engine.resolve_battle(st, ev)
            self.show_toast("Battle of %s auto-resolved" % name, GOLD)
            self._start_next_battle()
        elif action == "battle_retreat" and self.battle:
            self.battle.finish(retreat=True)
        elif action == "noop":
            pass
        elif action == "end_turn":
            if self.targeting:
                self.targeting = False
            for fid in data.FACTION_ORDER:
                if fid != pid:
                    ai.take_turn(st, fid)
            events = engine.advance_turn(st)
            for ev in events:
                if ev["type"] == "battle":
                    has_def = any(i in st["fleets"] for i in ev["defenders"])
                    if has_def and pid in (ev["attacker"], ev["defender"]):
                        self.pending_battles.append(ev)
                    else:
                        engine.resolve_battle(st, ev)
                elif ev.get("message"):
                    self.show_toast(ev["message"],
                                    GOOD if ev["type"] in ("tech", "colonized") else GOLD)
            engine.finish_turn(st)
            self._start_next_battle()
        elif action == "select_system":
            self.selected_sys = arg
            fl = [f for f in engine.system_fleets(st, arg) if f["owner"] == pid]
            self.selected_fleet = fl[0]["id"] if fl else None
        elif action == "select_fleet":
            self.selected_fleet = arg
        elif action == "order_move":
            self.targeting = True
            self.notice = "Select a destination system"
        elif action == "focus":
            f = engine.get_fleet(st, self.selected_fleet)
            if f:
                self.focus(f["system"])
        elif action == "build":
            ok, why = engine.queue_building(st, pid, self.selected_sys, arg)
            self.show_toast(why, GOOD if ok else BAD)
        elif action == "produce":
            ok, why = engine.queue_ship(st, pid, self.selected_sys, arg)
            self.show_toast(why, GOOD if ok else BAD)
        elif action == "research":
            ok, why = engine.set_research(st, pid, arg)
            self.show_toast(why, GOOD if ok else BAD)
            if ok:
                self.mode = "map"
        elif action == "cancel_queue":
            s = engine.get_system(st, self.selected_sys)
            if arg is not None and 0 <= arg < len(s["queue"]):
                item = s["queue"].pop(arg)
                cost = (data.BUILDINGS if item["kind"] == "building" else data.SHIPS)[item["id"]]["cost"]
                engine.get_empire(st, pid)["credits"] += cost
                self.show_toast("Order cancelled", MUTED)
        elif action == "tech":
            self.mode = "tech"
        elif action == "help":
            self.mode = "help"
        elif action == "close":
            self.mode = "map"
        elif action == "save":
            with open(self.save_path, "w", encoding="utf-8") as fh:
                fh.write(engine.serialize(st))
            self.show_toast("Game saved", GOOD)
        elif action == "load":
            if os.path.exists(self.save_path):
                with open(self.save_path, encoding="utf-8") as fh:
                    self.state = engine.load_game(fh.read())
                st = self.state
                self.selected_sys = engine.get_empire(st, st["player"])["capital"]
                self.selected_fleet = None
                self.show_toast("Game loaded", GOOD)
            else:
                self.show_toast("No save found", BAD)
        elif action == "restart":
            self.state = engine.new_game(seed=random.randrange(1, 2**31))
            self.selected_sys = engine.get_empire(self.state, self.state["player"])["capital"]
            self.selected_fleet = None
            self.mode = "map"

    # ----------------------------------------------------------- battle flow
    def _start_next_battle(self):
        while self.pending_battles:
            ev = self.pending_battles.pop(0)
            self.battle = TacticalBattle(self, ev)
            return
        self.battle = None

    # ------------------------------------------------------------------ draw
    def draw(self):
        self.clickables = []
        self.screen.fill(INK)
        if self.battle:
            self.draw_battle()
        else:
            self.draw_topbar()
            self.draw_map()
            self.draw_sidebar()
            self.draw_bottom()
            if self.mode == "tech":
                self.draw_tech()
            elif self.mode == "help":
                self.draw_help()
            elif self.mode == "gameover" or self.state["game_over"]:
                self.draw_gameover()
        self.draw_toast()

    def draw_toast(self):
        if not self.toast:
            return
        msg, col = self.toast
        f = F(15, True)
        w = min(720, f.size(msg)[0] + 44)
        r = pygame.Rect((WIN_W - w) // 2, TOP_H + 18, w, 38)
        panel(self.screen, r, (18, 26, 40), (*col,), 5)
        text(self.screen, msg, r.centerx, r.centery, f, col, "cc", False)

    # ---------------------------------------------------------------- topbar
    def draw_topbar(self):
        r = pygame.Rect(0, 0, WIN_W, TOP_H)
        pygame.draw.rect(self.screen, (13, 18, 29), r)
        pygame.draw.line(self.screen, GOLD_DARK, (0, TOP_H - 2), (WIN_W, TOP_H - 2), 2)
        self.screen.blit(self.logo, (14, 12))
        pid = self.state["player"]
        e = engine.get_empire(self.state, pid)
        y = engine.empire_yields(self.state, pid)
        x = 246
        self._stat(x, 14, "TURN", self.state["turn"], GOLD); x += 104
        self._stat(x, 14, "CREDITS", y["credits"], (224, 198, 118)); x += 130
        self._stat(x, 14, "PRODUCTION", y["production"], (176, 190, 208)); x += 152
        self._stat(x, 14, "RESEARCH", y["research"], CYAN); x += 130
        rr = pygame.Rect(x, 12, 220, 42)
        panel(self.screen, rr, (22, 30, 46), EDGE, 5)
        if e["researching"]:
            t = data.TECHS[e["researching"]]
            text(self.screen, t["name"].upper(), rr.x + 10, rr.y + 5, F(10, True), GOLD)
            pct = min(1.0, e["research_progress"] / t["cost"])
            self.bar(self.screen, (rr.x + 10, rr.y + 24, 200, 8), pct, CYAN)
            text(self.screen, "%d / %d" % (int(e["research_progress"]), t["cost"]),
                 rr.right - 8, rr.y + 5, F(10), MUTED, "tr")
        else:
            text(self.screen, "SELECT A RESEARCH", rr.centerx, rr.centery,
                 F(11, True), GOLD, "cc", False)
            self.button(self.screen, pygame.Rect(rr.right - 80, rr.y + 5, 74, 15),
                        "TECH (T)", "tech", small=True)
        self.button(self.screen, pygame.Rect(WIN_W - 154, 14, 62, 38), "SAVE", "save",
                    small=True)
        self.button(self.screen, pygame.Rect(WIN_W - 86, 14, 72, 38), "LOAD", "load",
                    small=True)

    def _stat(self, x, y, label, value, color):
        text(self.screen, label, x, y + 4, F(10, True), MUTED)
        text(self.screen, str(value), x, y + 20, F(21, True, True), color)

    def bar(self, surf, rect, pct, color):
        pygame.draw.rect(surf, (10, 14, 22), rect, border_radius=3)
        if pct > 0:
            r = pygame.Rect(rect.x + 1, rect.y + 1,
                            max(1, int((rect.width - 2) * min(1, pct))), rect.height - 2)
            pygame.draw.rect(surf, color, r, border_radius=3)
        pygame.draw.rect(surf, (70, 82, 104), rect, 1, border_radius=3)

    # ------------------------------------------------------------------ map
    def draw_map(self):
        surf = self.screen.subsurface(MAP_RECT)
        z = self.cam["z"]
        if self.bg_scaled_zoom != z:
            self.bg_scaled = pygame.transform.smoothscale(
                self.bg, (int(engine.WORLD_W * z), int(engine.WORLD_H * z)))
            self.bg_scaled_zoom = z
        ox = MAP_RECT.w / 2 - self.cam["x"] * z
        oy = MAP_RECT.h / 2 - self.cam["y"] * z
        surf.blit(self.bg_scaled, (int(ox), int(oy)))

        # Hyperlanes.
        for a, b in self.state["lanes"]:
            sa, sb = self.state["systems"][a], self.state["systems"][b]
            p1 = self.world_to_map(sa["x"], sa["y"])
            p2 = self.world_to_map(sb["x"], sb["y"])
            dx, dy = p2[0] - p1[0], p2[1] - p1[1]
            dist = math.hypot(dx, dy)
            if dist < 4:
                continue
            step = 12
            for i in range(0, int(dist), step):
                f1, f2 = i / dist, min(1, (i + 5) / dist)
                pygame.draw.line(surf, (72, 84, 104, 120),
                                 (p1[0] + dx * f1, p1[1] + dy * f1),
                                 (p1[0] + dx * f2, p1[1] + dy * f2), 1)
        # Selected fleet route.
        if self.selected_fleet in self.state["fleets"]:
            fl = self.state["fleets"][self.selected_fleet]
            if fl["path"]:
                pts = [self.world_to_map(engine.get_system(self.state, fl["system"])["x"],
                                         engine.get_system(self.state, fl["system"])["y"])]
                pts += [self.world_to_map(engine.get_system(self.state, i)["x"],
                                          engine.get_system(self.state, i)["y"])
                        for i in fl["path"]]
                for p, q in zip(pts, pts[1:]):
                    pygame.draw.line(surf, GOLD, p, q, 2)
                for p in pts[1:]:
                    pygame.draw.circle(surf, GOLD, (int(p[0]), int(p[1])), 4, 1)

        # Highlight every system reachable from the selected one.
        if self.selected_sys in self.state["adjacency"]:
            for nb in self.state["adjacency"][self.selected_sys]:
                ns = self.state["systems"][nb]
                nx, ny = self.world_to_map(ns["x"], ns["y"])
                pygame.draw.circle(surf, (150, 126, 72),
                                   (int(nx), int(ny)), int(30 * z), 1)

        for s in self.state["systems"]:
            self.draw_system(surf, s, z)

        # Legend.
        lx, ly = 14, MAP_RECT.h - 46
        pygame.draw.rect(surf, (8, 12, 20), (lx - 4, ly - 4, 320, 26),
                         border_radius=3)
        cx = lx + 6
        for label, col in (("YOURS", engine.faction_color(self.state, self.state["player"])),
                           ("RIVALS", (224, 84, 84)), ("UNCLAIMED", (150, 150, 165))):
            pygame.draw.circle(surf, col, (cx, ly + 9), 4)
            text(surf, label, cx + 9, ly + 2, F(9, True), MUTED, shadow=False)
            cx += 100

        # Frame + legend.
        pygame.draw.rect(surf, (0, 0, 0, 0), surf.get_rect(), 1)
        if self.targeting:
            text(surf, "SELECT DESTINATION SYSTEM   (ESC to cancel)",
                 16, 14, F(13, True), GOLD)
        if self.notice:
            text(surf, self.notice, 16, MAP_RECT.h - 68, F(12), GOLD)
        text(surf, "LMB select  ·  RMB drag  ·  wheel zoom  ·  SPACE end turn",
             MAP_RECT.w - 16, MAP_RECT.h - 20, F(11), DIM, "br", False)

    def draw_system(self, surf, s, z):
        x, y = self.world_to_map(s["x"], s["y"])
        if not (-120 < x < MAP_RECT.w + 120 and -120 < y < MAP_RECT.h + 120):
            return
        col = s["star_color"]
        rad = max(4, int(7 * z))
        if s["owner"]:
            oc = engine.faction_color(self.state, s["owner"])
            aura = tuple(max(8, int(v * 0.20)) for v in oc)
            pygame.draw.circle(surf, aura, (int(x), int(y)), int(31 * z))
        g = self._glow(col, int(34 * z))
        surf.blit(g, (int(x - g.get_width() / 2), int(y - g.get_height() / 2)))
        pygame.draw.circle(surf, tuple(col), (int(x), int(y)), rad + 2)
        pygame.draw.circle(surf, (255, 255, 245), (int(x), int(y)), max(2, rad - 2))
        # Corona rays.
        for k in range(4):
            a = math.pi / 4 * k + self.t * 0.08
            L = rad + 9 + math.sin(self.t * 2 + k) * 2
            pygame.draw.line(surf, (*col, 120),
                             (x + math.cos(a) * (rad + 3), y + math.sin(a) * (rad + 3)),
                             (x + math.cos(a) * L, y + math.sin(a) * L), 1)
        # Planets.
        for p in s["planets"]:
            orb = max(12, int(p["orbit"] * z))
            a = p["angle"] + self.t * 0.02 * (1 + p["size"] / 10)
            px, py = x + math.cos(a) * orb, y + math.sin(a) * orb * 0.42
            pygame.draw.ellipse(surf, (90, 104, 128, 70),
                                (x - orb, y - orb * 0.42, orb * 2, orb * 0.84), 1)
            sp = self.planet_sprite(p["color"], max(3, int(p["size"] * z)))
            surf.blit(sp, (int(px - sp.get_width() / 2), int(py - sp.get_height() / 2)))
        # Owner ring + pennant.
        if s["owner"]:
            oc = engine.faction_color(self.state, s["owner"])
            rr = int(22 * z) + len(s["buildings"]) * 2
            pygame.draw.circle(surf, (*oc, 200), (int(x), int(y)), rr, 2)
            pygame.draw.polygon(surf, oc,
                                [(x + rr - 2, y - 6), (x + rr + 12, y),
                                 (x + rr - 2, y + 6)])
        # Selection brackets.
        if s["id"] == self.selected_sys:
            rr = int(34 * z) + math.sin(self.t * 3) * 2
            c = GOLD
            for sx, sy in [(1, 1), (-1, 1), (1, -1), (-1, -1)]:
                cx, cy = x + sx * rr, y + sy * rr
                pygame.draw.line(surf, c, (cx - sx * 8, cy), (cx, cy), 2)
                pygame.draw.line(surf, c, (cx, cy - sy * 8), (cx, cy), 2)
        # Fleets.
        fl = [f for f in engine.system_fleets(self.state, s["id"])]
        for i, f in enumerate(fl):
            fc = engine.faction_color(self.state, f["owner"])
            ox = (-14 + (i % 3) * 14) * z
            oy = (20 + (i // 3) * 16) * z
            fx, fy = x + ox, y + oy
            n = sum(f["ships"].values())
            spr = self.ship_sprite(data.FACTIONS[f["owner"]]["style"],
                                   max(3, int(5 * z)), fc)
            rotated = pygame.transform.rotate(spr, -90)
            surf.blit(rotated, (int(fx - rotated.get_width() / 2),
                                int(fy - rotated.get_height() / 2)))
            badge = pygame.Surface((18, 16), pygame.SRCALPHA)
            pygame.draw.circle(badge, (10, 14, 24, 230), (9, 8), 8)
            pygame.draw.circle(badge, (*fc, 255), (9, 8), 8, 1)
            surf.blit(badge, (int(fx + 8), int(fy - 8)))
            text(surf, str(n), int(fx + 8), int(fy - 8), F(10, True), TEXT, "cc", False)
            if f["id"] == self.selected_fleet:
                pygame.draw.circle(surf, GOLD, (int(fx), int(fy)), 16, 1)
        # Nameplate.
        label = s["name"]
        f = F(12 if z > 0.7 else 10, True, True)
        tw = f.size(label)[0]
        ly = y + int(30 * z) + (26 if fl else 0)
        plate = pygame.Surface((tw + 12, 18), pygame.SRCALPHA)
        plate.fill((6, 9, 16, 190))
        pygame.draw.rect(plate, (*GOLD_DARK, 200), (0, 0, tw + 12, 18), 1)
        surf.blit(plate, (int(x - tw / 2 - 6), int(ly)))
        text(surf, label, int(x), int(ly + 2), f,
             engine.faction_color(self.state, s["owner"]) if s["owner"] else TEXT,
             "cc", False)
        rect = pygame.Rect(int(x - 20), int(y - 20),
                           max(34, int(40 * z)), max(34, int(40 * z)))
        self.clickables.append((rect.move(MAP_RECT.x, MAP_RECT.y),
                                "select_system", s["id"], True))

    # -------------------------------------------------------------- sidebar
    def draw_sidebar(self):
        surf = self.screen.subsurface(SIDE_RECT)
        surf.fill(PANEL)
        pygame.draw.line(surf, GOLD_DARK, (0, 0), (0, SIDE_RECT.h), 2)
        s = engine.get_system(self.state, self.selected_sys)
        pid = self.state["player"]
        y = engine.empire_yields(self.state, pid)
        # Header.
        text(surf, s["name"].upper(), 16, 14, F(20, True, True),
             engine.faction_color(self.state, s["owner"]) if s["owner"] else GOLD)
        text(surf, "%s · %d planets" % (s["star_name"], len(s["planets"])),
             16, 42, F(11), MUTED)
        if s["owner"]:
            e = engine.get_empire(self.state, s["owner"])
            text(surf, e["name"], SIDE_RECT.w - 16, 18, F(11, True),
                 engine.faction_color(self.state, s["owner"]), "tr")
        yy = 62
        if s["owner"] == pid:
            yields = engine.system_yields(self.state, s["id"])
            self._yield_row(surf, 16, yy, yields)
            text(surf, "credits     production     research     defence",
                 16, yy + 25, F(9), DIM)
            yy += 42
            pygame.draw.line(surf, EDGE, (12, yy), (SIDE_RECT.w - 12, yy))
            yy += 6
            text(surf, "CONSTRUCTION", 16, yy, F(11, True), GOLD); yy += 18
            for bid in data.BUILDING_ORDER:
                b = data.BUILDINGS[bid]
                lvl = s["buildings"].get(bid, 0)
                r = pygame.Rect(14, yy, SIDE_RECT.w - 28, 38)
                ok, _ = engine.can_build(self.state, pid, s["id"], bid)
                hover = r.collidepoint((pygame.mouse.get_pos()[0] - SIDE_RECT.x,
                                        pygame.mouse.get_pos()[1] - SIDE_RECT.y))
                pygame.draw.rect(surf, (34, 44, 64) if hover and ok else (22, 29, 44),
                                 r, border_radius=4)
                pygame.draw.rect(surf, (*GOLD_DARK, 255), r, 1, border_radius=4)
                pygame.draw.rect(surf, (58, 70, 92), (r.x + 5, r.y + 5, 27, 27),
                                 border_radius=3)
                text(surf, b["icon"], r.x + 18, r.y + 18, F(13, True), GOLD, "cc", False)
                text(surf, b["name"], r.x + 38, r.y + 4, F(12, True), TEXT)
                text(surf, b["desc"], r.x + 38, r.y + 20, F(10), MUTED)
                text(surf, "L%d" % lvl, r.right - 7, r.y + 4, F(11, True),
                     GOOD if lvl else DIM, "tr")
                text(surf, "%dc" % b["cost"], r.right - 7, r.y + 20, F(10),
                     GOLD, "tr")
                self.clickables.append((r.move(SIDE_RECT.x, SIDE_RECT.y),
                                        "build", bid, ok))
                yy += 40
            # Ship construction.
            yy += 4
            text(surf, "SHIPYARD  (cost: credits / production)", 16, yy,
                 F(10, True), GOLD); yy += 18
            has_yard = s["buildings"].get("shipyard", 0) > 0
            for sid_ in data.SHIP_ORDER:
                d = data.SHIPS[sid_]
                ok, _ = engine.can_produce(self.state, pid, s["id"], sid_)
                r = pygame.Rect(14, yy, SIDE_RECT.w - 28, 30)
                hover = r.collidepoint((pygame.mouse.get_pos()[0] - SIDE_RECT.x,
                                        pygame.mouse.get_pos()[1] - SIDE_RECT.y))
                pygame.draw.rect(surf, (32, 42, 60) if hover and ok else (20, 27, 41),
                                 r, border_radius=3)
                spr = self.ship_sprite(data.FACTIONS[pid]["style"], 4,
                                       engine.faction_color(self.state, pid))
                surf.blit(pygame.transform.rotate(spr, -90), (r.x + 7, r.y + 2))
                text(surf, d["name"], r.x + 32, r.y + 3, F(11, True),
                     TEXT if ok else DIM)
                text(surf, "%dc / %dp" % (d["cost"], d["time"]), r.x + 32,
                     r.y + 17, F(10), GOLD if ok else DIM)
                self.clickables.append((r.move(SIDE_RECT.x, SIDE_RECT.y),
                                        "produce", sid_, ok))
                yy += 32
            # Queue.
            if s["queue"]:
                yy += 8
                text(surf, "PRODUCTION QUEUE", 16, yy, F(11, True), GOLD); yy += 19
                for i, q in enumerate(s["queue"][:4]):
                    nm = (data.BUILDINGS if q["kind"] == "building" else data.SHIPS)[q["id"]]["name"]
                    text(surf, "%d. %s" % (i + 1, nm), 18, yy, F(11), TEXT)
                    self.bar(surf, (148, yy + 2, 110, 9), q["progress"] / q["work"], GOLD)
                    self.button(surf, pygame.Rect(SIDE_RECT.w - 56, yy - 2, 42, 16),
                                "X", "cancel_queue", i, small=True)
                    yy += 22
        else:
            # Neutral / enemy system overview.
            text(surf, "UNCOLONISED SYSTEM" if not s["owner"] else "HOSTILE TERRITORY",
                 16, yy, F(12, True), GOLD if not s["owner"] else BAD)
            yy += 26
            text(surf, "Send a fleet with transports to claim", 16, yy, F(11), MUTED)
            yy += 20
            text(surf, "this system for your empire.", 16, yy, F(11), MUTED)
            yy += 34
            if s["owner"] and s["owner"] != pid:
                text(surf, "Defence rating: %d" % engine.system_yields(
                    self.state, s["id"])["defense"], 16, yy, F(12), BAD)
        # Fleets in system.
        yy = max(yy + 10, SIDE_RECT.bottom - 202)
        pygame.draw.line(surf, EDGE, (12, yy - SIDE_RECT.y - 6),
                         (SIDE_RECT.w - 12, yy - SIDE_RECT.y - 6))
        # NOTE: yy is in screen space from here down; convert for subsurface.
        sy = yy - SIDE_RECT.y
        text(surf, "FLEETS IN SYSTEM", 16, sy, F(11, True), GOLD)
        sy += 19
        fl = engine.system_fleets(self.state, s["id"])
        if not fl:
            text(surf, "No fleets present", 16, sy, F(11), DIM)
            sy += 18
        for f in fl[:3]:
            fc = engine.faction_color(self.state, f["owner"])
            selected = f["id"] == self.selected_fleet
            r = pygame.Rect(14, sy, SIDE_RECT.w - 28, 42)
            pygame.draw.rect(surf, (40, 50, 72) if selected else (21, 28, 42), r,
                             border_radius=4)
            pygame.draw.rect(surf, (*fc, 255), (r.x, r.y, 3, r.height))
            text(surf, f["name"], r.x + 10, r.y + 4, F(11, True), TEXT)
            comp = "  ".join("%s x%d" % (data.SHIPS[k]["name"], v)
                             for k, v in f["ships"].items())
            text(surf, comp[:50], r.x + 10, r.y + 21, F(10), MUTED)
            self.clickables.append((r.move(SIDE_RECT.x, SIDE_RECT.y),
                                    "select_fleet", f["id"], True))
            sy += 46
        if self.selected_fleet in self.state["fleets"]:
            f = self.state["fleets"][self.selected_fleet]
            if f["owner"] == pid:
                by = SIDE_RECT.h - 34
                self.button(surf, pygame.Rect(14, by, 150, 26),
                            "MOVE FLEET", "order_move", accent=True, small=True)
                self.button(surf, pygame.Rect(172, by, 80, 26), "FOCUS", "focus",
                            small=True)
                self.button(surf, pygame.Rect(260, by, 82, 26), "TECH (T)", "tech",
                            small=True)
        else:
            self.button(surf, pygame.Rect(14, SIDE_RECT.h - 34, 150, 26),
                        "TECH TREE (T)", "tech", small=True)
            self.button(surf, pygame.Rect(172, SIDE_RECT.h - 34, 170, 26),
                        "HELP (H)", "help", small=True)

    def _yield_row(self, surf, x, y, yd):
        items = [("C", yd["credits"], (224, 198, 118)),
                 ("P", yd["production"], (180, 194, 212)),
                 ("R", yd["research"], CYAN),
                 ("D", yd["defense"], (208, 128, 112))]
        for i, (c, v, col) in enumerate(items):
            bx = x + i * 76
            pygame.draw.rect(surf, (36, 46, 66), (bx, y, 22, 22), border_radius=3)
            text(surf, c, bx + 11, y + 11, F(11, True), col, "cc", False)
            text(surf, str(v), bx + 28, y + 11, F(13, True), TEXT, "cl", False)

    # ---------------------------------------------------------------- bottom
    def draw_bottom(self):
        surf = self.screen.subsurface(BOTTOM_RECT)
        surf.fill((13, 18, 29))
        pygame.draw.line(surf, GOLD_DARK, (0, 0), (WIN_W, 3))
        logs = self.state["log"][-2:]
        for i, msg in enumerate(logs):
            text(surf, "> " + msg, 16, 6 + i * 17, F(11), MUTED if i == 0 else DIM)
        self.button(surf, pygame.Rect(WIN_W - 196, 7, 180, 34),
                    "END TURN  [SPACE]", "end_turn", accent=True)

    # ------------------------------------------------------------------ tech
    def draw_tech(self):
        overlay = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        overlay.fill((3, 5, 10, 224))
        self.screen.blit(overlay, (0, 0))
        r = pygame.Rect(90, 56, WIN_W - 180, WIN_H - 112)
        panel(self.screen, r, (16, 22, 35), GOLD_DARK, 8)
        text(self.screen, "TECHNOLOGY TREE", r.centerx, r.y + 18,
             F(22, True, True), GOLD, "ct")
        text(self.screen, "Click a discovery to begin research  ·  T or ESC to close",
             r.centerx, r.y + 46, F(12), MUTED, "ct", False)
        self.button(self.screen, pygame.Rect(r.right - 60, r.y + 14, 42, 26),
                    "X", "close", small=True)
        pid = self.state["player"]
        e = engine.get_empire(self.state, pid)
        cw, ch = 248, 118
        gx, gy = r.x + 58, r.y + 96
        centers = {}
        for tid, t in data.TECHS.items():
            centers[tid] = (gx + t["column"] * (cw + 28),
                            gy + t["row"] * (ch + 24))
        # Orthogonal prerequisite links with visible anchors.
        for tid, t in data.TECHS.items():
            for p in t["prereq"]:
                a, b = centers[p], centers[tid]
                known = p in e["techs"]
                col = (156, 124, 60) if known else (62, 72, 92)
                if data.TECHS[p]["column"] == t["column"]:
                    pts = [(a[0] + cw // 2, a[1] + ch),
                           (b[0] + cw // 2, b[1])]
                else:
                    mid = (a[0] + cw + b[0]) // 2
                    pts = [(a[0] + cw, a[1] + ch // 2),
                           (mid, a[1] + ch // 2),
                           (mid, b[1] + ch // 2),
                           (b[0] - 2, b[1] + ch // 2)]
                for u, v in zip(pts, pts[1:]):
                    pygame.draw.line(self.screen, col, u, v, 2)
                pygame.draw.circle(self.screen, col, pts[0], 4)
        mouse = pygame.mouse.get_pos()
        for tid, t in data.TECHS.items():
            x, y = centers[tid]
            known = tid in e["techs"]
            active = e["researching"] == tid
            ok, _ = engine.can_research(self.state, pid, tid)
            box = pygame.Rect(x, y, cw, ch)
            hover = ok and box.collidepoint(mouse)
            fill = (28, 58, 46) if known else (56, 44, 22) if active else \
                   (34, 44, 64) if ok else (21, 27, 39)
            if hover:
                fill = (48, 62, 88)
            pygame.draw.rect(self.screen, fill, box, border_radius=7)
            border = GOOD if known else GOLD if (ok or active) else (52, 62, 80)
            pygame.draw.rect(self.screen, border, box, 2 if active or hover else 1,
                             border_radius=7)
            pygame.draw.line(self.screen, (*border,), (box.x + 8, box.y + 2),
                             (box.right - 8, box.y + 2))
            text(self.screen, t["icon"], x + 13, y + 14, F(21, True, True),
                 GOOD if known else GOLD)
            text(self.screen, t["name"], x + 56, y + 11, F(13, True),
                 TEXT if known or ok else MUTED)
            text(self.screen, t["desc"], x + 56, y + 35, F(11), MUTED)
            # Prereq chips.
            if t["prereq"]:
                text(self.screen, "REQ: " + ", ".join(
                    data.TECHS[q]["name"] for q in t["prereq"]),
                     x + 13, y + ch - 42, F(9), DIM)
            text(self.screen, "%d RP" % t["cost"], x + 13, y + ch - 22,
                 F(12, True), CYAN)
            if known:
                text(self.screen, "RESEARCHED", box.right - 12, y + ch - 22,
                     F(10, True), GOOD, "tr")
            elif active:
                pct = min(1, e["research_progress"] / t["cost"])
                self.bar(self.screen, (x + 70, y + ch - 20, cw - 84, 10), pct, CYAN)
            elif ok:
                text(self.screen, "READY", box.right - 12, y + ch - 22,
                     F(10, True), GOLD, "tr")
            else:
                text(self.screen, "LOCKED", box.right - 12, y + ch - 22,
                     F(10, True), DIM, "tr")
            pygame.draw.circle(self.screen, border, (box.x, box.y + ch // 2), 4)
            self.clickables.append((box, "research" if ok else "noop", tid, ok))

    def draw_help(self):
        overlay = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        overlay.fill((3, 5, 10, 226))
        self.screen.blit(overlay, (0, 0))
        r = pygame.Rect(180, 70, WIN_W - 360, WIN_H - 140)
        panel(self.screen, r, (16, 22, 35), GOLD_DARK, 8)
        text(self.screen, "FIELD MANUAL", r.centerx, r.y + 22,
             F(24, True, True), GOLD, "ct")
        lines = [
            ("WARHAMMER EMPIRE", GOLD, 14, True),
            ("A galaxy of worlds, fleets and ancient grudges.", MUTED, 12, False),
            ("", TEXT, 8, False),
            ("CONTROLS", GOLD, 13, True),
            ("Left-click a system to inspect it.  Right-drag to pan.  Wheel / +/- to zoom.", TEXT, 12, False),
            ("SPACE or N ends the turn.  T opens the tech tree.  H opens this manual.", TEXT, 12, False),
            ("F focuses your selected fleet.  ESC cancels orders or closes windows.", TEXT, 12, False),
            ("", TEXT, 8, False),
            ("EMPIRE BUILDING", GOLD, 13, True),
            ("Each system produces credits, production and research. Build Hive Spires,", TEXT, 12, False),
            ("Forge Worlds and Archives to specialise. An Orbital Shipyard unlocks warships.", TEXT, 12, False),
            ("Research new technologies in the tech tree; progress is automatic each turn.", TEXT, 12, False),
            ("", TEXT, 8, False),
            ("WARFARE", GOLD, 13, True),
            ("Select one of your fleets, press MOVE FLEET, then click a destination.", TEXT, 12, False),
            ("A fleet carrying a Transport colonises neutral worlds. Attacking an enemy", TEXT, 12, False),
            ("world opens a real-time tactical battle: left-click your ships, right-click", TEXT, 12, False),
            ("an enemy to focus fire, or auto-resolve. Captured worlds lose a building level.", TEXT, 12, False),
            ("", TEXT, 8, False),
            ("Victory comes when every rival empire is destroyed. Lose your last world and", TEXT, 12, False),
            ("the darkness takes the galaxy.", MUTED, 12, False),
        ]
        y = r.y + 66
        for s, col, size, bold in lines:
            if s:
                text(self.screen, s, r.x + 36, y, F(size, bold), col, "tl", False)
            y += size + 11
        self.button(self.screen, pygame.Rect(r.centerx - 80, r.bottom - 52, 160, 34),
                    "RETURN TO GALAXY", "close", accent=True)

    def draw_gameover(self):
        overlay = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        overlay.fill((3, 5, 10, 232))
        self.screen.blit(overlay, (0, 0))
        win = self.state["game_over"] == "victory"
        col = GOLD if win else BAD
        title = "THE GALAXY IS YOURS" if win else "THE EMPEROR HAS FALLEN"
        text(self.screen, title, WIN_W // 2, WIN_H // 2 - 60,
             F(38, True, True), col, "ct")
        text(self.screen, "Turn %d" % self.state["turn"], WIN_W // 2,
             WIN_H // 2 - 6, F(16), MUTED, "ct")
        self.button(self.screen, pygame.Rect(WIN_W // 2 - 90, WIN_H // 2 + 40,
                                             180, 40), "NEW GAME", "restart",
                    accent=True)

    def draw_battle(self):
        self.battle.draw(self.screen)


# ------------------------------------------------------------------ battle
class TacticalBattle:
    """Real-time fleet action; pushes casualty counts back into the engine."""

    def __init__(self, ui, event):
        self.ui = ui
        self.st = ui.state
        self.event = event
        self.speed = 1
        self.finished = False
        self.paused = False
        self.result = None
        self.lasers = []
        self.explosions = []
        self.ships = []
        self.original = {}
        rnd = random.Random(event["system"] + 17)
        self.stars = [(rnd.randrange(0, WIN_W),
                       rnd.randrange(TOP_H + 50, WIN_H - 30),
                       rnd.randint(50, 200)) for _ in range(260)]
        self.rect = pygame.Rect(0, TOP_H, WIN_W, WIN_H - TOP_H)
        sid = event["system"]
        self.system_name = engine.get_system(ui.state, sid)["name"]
        for side, ids in ((0, event["attackers"]), (1, event["defenders"])):
            for flid in ids:
                fl = engine.get_fleet(ui.state, flid)
                if not fl:
                    continue
                self.original[flid] = dict(fl["ships"])
                fid = fl["owner"]
                fac = data.FACTIONS[fid]
                for ship_type, count in fl["ships"].items():
                    d = data.SHIPS[ship_type]
                    for k in range(count):
                        idx = len(self.ships)
                        col, row = idx % 3, (idx * 3) % 7
                        x = (385 + col * 92 if side == 0
                             else WIN_W - 385 - col * 92) + random.uniform(-16, 16)
                        y = TOP_H + 118 + row * 88 + random.uniform(-16, 16)
                        hull = d["hull"] * fac["hull"]
                        if "voidshields" in engine.get_empire(ui.state, fid)["techs"]:
                            hull *= 1.25
                        self.ships.append({
                            "side": side, "owner": fid, "fleet": flid,
                            "type": ship_type, "x": x, "y": y,
                            "hull": hull, "max": hull,
                            "shield": hull * 0.35 if "voidshields" in
                            engine.get_empire(ui.state, fid)["techs"] else 0,
                            "maxshield": hull * 0.35 if "voidshields" in
                            engine.get_empire(ui.state, fid)["techs"] else 0,
                            "cd": random.uniform(0, 0.6), "angle": 0 if side == 0 else math.pi,
                            "hit": 0.0, "target": None,
                            "style": fac["style"], "color": fac["color"],
                            "selected": False, "retreat_keep": random.random() < 0.35,
                            "trail": [],
                        })
        self.total_a = sum(1 for s in self.ships if s["side"] == 0)
        self.total_d = sum(1 for s in self.ships if s["side"] == 1)

    def alive(self, side):
        return [s for s in self.ships if s["side"] == side and s["hull"] > 0]

    def right_click(self, pos):
        for s in self.alive(1 - self._selected_side()):
            if math.hypot(s["x"] - pos[0], s["y"] - pos[1]) < 22:
                for own in self.ships:
                    if own["selected"] and own["hull"] > 0:
                        own["target"] = s
                self.ui.notice = "Focus fire ordered"
                return

    def _selected_side(self):
        for s in self.ships:
            if s["selected"]:
                return s["side"]
        return 1

    def update(self, dt):
        if self.finished or self.paused:
            return
        dt = min(dt, 0.05)
        for laser in self.lasers[:]:
            laser["life"] -= dt
            if laser["life"] <= 0:
                self.lasers.remove(laser)
        for ex in self.explosions[:]:
            ex["life"] -= dt
            if ex["life"] <= 0:
                self.explosions.remove(ex)
        pid = self.ui.state["player"]
        for s in self.ships:
            if s["hull"] <= 0:
                continue
            s["hit"] = max(0, s["hit"] - dt * 4)
            enemies = self.alive(1 - s["side"])
            if not enemies:
                break
            if s["target"] is None or s["target"]["hull"] <= 0:
                s["target"] = min(enemies, key=lambda e: math.hypot(
                    e["x"] - s["x"], e["y"] - s["y"]))
            tgt = s["target"]
            dx, dy = tgt["x"] - s["x"], tgt["y"] - s["y"]
            dist = math.hypot(dx, dy)
            s["angle"] = math.atan2(dy, dx)
            d = data.SHIPS[s["type"]]
            fac = data.FACTIONS[s["owner"]]
            spd = d["speed"] * fac["speed"] * 92 * (1.2 if "impulse" in
                  engine.get_empire(self.ui.state, s["owner"])["techs"] else 1)
            rng = d["range"] * 92
            ox, oy = s["x"], s["y"]
            if dist > rng * 0.88 and d["damage"] > 0:
                s["x"] += dx / max(dist, 1) * spd * dt
                s["y"] += dy / max(dist, 1) * spd * dt
            elif d["damage"] > 0:
                s["x"] += -dy / max(dist, 1) * spd * 0.22 * dt
                s["y"] += dx / max(dist, 1) * spd * 0.22 * dt
            if abs(s["x"] - ox) + abs(s["y"] - oy) > 0.1:
                s["trail"].append((ox, oy))
                if len(s["trail"]) > 9:
                    s["trail"].pop(0)
            s["x"] = max(self.rect.x + 20, min(self.rect.right - 20, s["x"]))
            s["y"] = max(self.rect.y + 20, min(self.rect.bottom - 20, s["y"]))
            s["cd"] -= dt
            if d["damage"] > 0 and dist <= rng and s["cd"] <= 0:
                s["cd"] = 0.65 + d["size"] * 0.035
                dmg = d["damage"] * fac["damage"]
                if "plasma" in engine.get_empire(self.ui.state, s["owner"])["techs"]:
                    dmg *= 1.25
                absorbed = min(tgt["shield"], dmg * 0.7)
                tgt["shield"] -= absorbed
                tgt["hull"] -= dmg - absorbed * 0.4
                tgt["hit"] = 1.0
                self.lasers.append({"x1": s["x"], "y1": s["y"],
                                    "x2": tgt["x"], "y2": tgt["y"],
                                    "color": s["color"], "life": 0.13})
                if tgt["hull"] <= 0:
                    self.explosions.append({"x": tgt["x"], "y": tgt["y"],
                                            "life": 0.7, "max": 0.7})
        if not self.alive(0) or not self.alive(1):
            self.finish()

    def finish(self, retreat=False):
        if self.finished:
            return
        self.finished = True
        losses_a, losses_d = {}, {}
        for flid, orig in self.original.items():
            surv = {k: 0 for k in orig}
            for s in self.ships:
                if s["fleet"] != flid or s["hull"] <= 0:
                    continue
                if retreat and s["side"] == 0 and not s["retreat_keep"]:
                    continue
                surv[s["type"]] += 1
            losses = {k: orig[k] - surv.get(k, 0) for k in orig
                      if orig[k] - surv.get(k, 0) > 0}
            if flid in self.event["attackers"]:
                losses_a[flid] = losses
            else:
                losses_d[flid] = losses
        self.result = engine.apply_battle_result(self.st, self.event, losses_a, losses_d)
        self.ui.battle = None
        self.ui.pending_battles = []
        msg = "Victory at %s!" % self.system_name if self.result["captured"] else \
              "Battle of %s concluded" % self.system_name
        if not self.alive(0) and not retreat:
            msg = "Defeat at %s" % self.system_name
        self.ui.show_toast(msg, GOOD if self.result["captured"] else GOLD)
        self.ui._start_next_battle()

    # --------------------------------------------------------------- render
    def draw(self, screen):
        r = self.rect
        bg = pygame.Surface(r.size)
        bg.fill((5, 8, 15))
        # Deep-space gradient tinted by each fleet's colours.
        for side, col in ((0, data.FACTIONS[self.event["attacker"]]["color"]),
                          (1, data.FACTIONS[self.event["defender"]]["color"])):
            tint = tuple(int(v * 0.14) for v in col)
            for i in range(0, WIN_W, 12):
                if side == 1 and i < WIN_W // 2:
                    continue
                if side == 0 and i > WIN_W // 2:
                    continue
                f = 1 - abs(i - (0 if side == 0 else WIN_W)) / WIN_W
                c = tuple(int(v * f + 5) for v in tint)
                pygame.draw.rect(bg, c, (i, 0, 12, r.height))
            g = glow_surface(tuple(int(v * 0.5) for v in col), 430)
            g.set_alpha(95)
            bg.blit(g, ((-430 if side == 0 else WIN_W - 40), 70))
        # Starfield.
        for x, y, b in self.stars:
            pygame.draw.circle(bg, (b, b, min(255, b + 14)),
                               (x, y - TOP_H), 1 if b < 150 else 2)
        # Tactical grid.
        for x in range(0, WIN_W, 100):
            pygame.draw.line(bg, (36, 48, 68), (x, 0), (x, r.height))
        for y in range(0, r.height, 100):
            pygame.draw.line(bg, (36, 48, 68), (0, y), (WIN_W, y))
        pygame.draw.line(bg, (110, 92, 52), (WIN_W // 2, 0), (WIN_W // 2, r.height), 2)
        centre_glow = glow_surface((150, 120, 60), 260)
        centre_glow.set_alpha(38)
        bg.blit(centre_glow, (WIN_W // 2 - 260, r.height // 2 - 260))
        screen.blit(bg, r.topleft)

        ui = self.ui
        # Faction banners.
        for side, fid in ((0, self.event["attacker"]),
                          (1, self.event["defender"])):
            col = data.FACTIONS[fid]["color"]
            bx = 24 if side == 0 else WIN_W - 24
            align = "tl" if side == 0 else "tr"
            bw = 340
            bx0 = 16 if side == 0 else WIN_W - 16 - bw
            panel(screen, pygame.Rect(bx0, TOP_H + 48, bw, 54),
                  (12, 17, 27), tuple(int(v * 0.55) for v in col), 5)
            text(screen, data.FACTIONS[fid]["name"].upper(), bx, TOP_H + 58,
                 F(17, True, True), col, align)
            text(screen, data.FACTIONS[fid]["motto"], bx, TOP_H + 82,
                 F(11), MUTED, align, False)

        # Engine trails.
        for s in self.ships:
            if s["hull"] <= 0 or len(s["trail"]) < 2:
                continue
            trail = s["trail"] + [(s["x"], s["y"])]
            for p, q in zip(trail, trail[1:]):
                idx_ = trail.index(p)
                a = int(90 * idx_ / len(trail))
                dark = tuple(int(v * 0.5) for v in s["color"])
                pygame.draw.line(screen, (*dark, a), p, q, 3)

        # Weapon fire.
        for laser in self.lasers:
            a = int(255 * min(1, laser["life"] / 0.13))
            col = laser["color"]
            pygame.draw.line(screen, (*col, a // 3),
                             (laser["x1"], laser["y1"]),
                             (laser["x2"], laser["y2"]), 7)
            pygame.draw.line(screen, (*col, a),
                             (laser["x1"], laser["y1"]),
                             (laser["x2"], laser["y2"]), 2)
            pygame.draw.circle(screen, (255, 250, 210),
                               (int(laser["x2"]), int(laser["y2"])), 4)

        for s in self.ships:
            if s["hull"] <= 0:
                continue
            size = data.SHIPS[s["type"]]["size"] * 2.4
            if s["selected"]:
                rng = data.SHIPS[s["type"]]["range"] * 92
                ring = pygame.Surface((int(rng * 2), int(rng * 2)), pygame.SRCALPHA)
                pygame.draw.circle(ring, (*GOLD, 40), (int(rng), int(rng)), int(rng), 1)
                screen.blit(ring, (int(s["x"] - rng), int(s["y"] - rng)))
            spr = ui.ship_sprite(s["style"], int(size), s["color"])
            rot = pygame.transform.rotate(spr, -math.degrees(s["angle"]))
            screen.blit(rot, (int(s["x"] - rot.get_width() / 2),
                              int(s["y"] - rot.get_height() / 2)))
            if s["shield"] > 0:
                pygame.draw.circle(screen, (110, 170, 230),
                                   (int(s["x"]), int(s["y"])), int(size * 1.25), 1)
            if s["hit"] > 0:
                pygame.draw.circle(screen, (255, 240, 200),
                                   (int(s["x"]), int(s["y"])), int(size * 1.15), 2)
            bw = max(30, int(size * 1.8))
            bx, by = int(s["x"] - bw / 2), int(s["y"] - size - 14)
            pygame.draw.rect(screen, (10, 14, 22), (bx, by, bw, 5))
            bar_col = (GOOD if s["side"] == 0 else BAD) if \
                      s["hull"] / s["max"] > 0.35 else (224, 150, 70)
            pygame.draw.rect(screen, bar_col,
                             (bx, by, max(1, int(bw * s["hull"] / s["max"])), 5))
            if s["maxshield"] > 0:
                pygame.draw.rect(screen, (10, 14, 22), (bx, by - 6, bw, 3))
                pygame.draw.rect(screen, CYAN,
                                 (bx, by - 6,
                                  max(1, int(bw * s["shield"] / s["maxshield"])), 3))
            if s["selected"]:
                pygame.draw.circle(screen, GOLD, (int(s["x"]), int(s["y"])),
                                   int(size * 1.5), 1)
                text(screen, data.SHIPS[s["type"]]["name"].upper() +
                     "  %d/%d" % (int(s["hull"]), int(s["max"])),
                     int(s["x"]), int(s["y"] + size + 10), F(10, True), GOLD, "ct")

        for ex in self.explosions:
            p = 1 - ex["life"] / ex["max"]
            rad = int(10 + p * 52)
            g = glow_surface((255, 170 - int(p * 120), 60), rad)
            g.set_alpha(int(220 * (1 - p)))
            screen.blit(g, (int(ex["x"] - rad), int(ex["y"] - rad)))

        # Battle HUD.
        panel(screen, pygame.Rect(0, TOP_H, WIN_W, 44), (12, 17, 27), GOLD_DARK, 0)
        text(screen, "TACTICAL ENGAGEMENT", 20, TOP_H + 12, F(15, True, True), GOLD)
        text(screen, self.system_name.upper(), 240, TOP_H + 14, F(12, True), TEXT)
        a, d = len(self.alive(0)), len(self.alive(1))
        text(screen, "YOUR FLEET %d/%d" % (a, self.total_a), 480, TOP_H + 14,
             F(12, True), GOOD)
        text(screen, "ENEMY %d/%d" % (d, self.total_d), 645, TOP_H + 14,
             F(12, True), BAD)
        ui.button(screen, pygame.Rect(WIN_W - 470, TOP_H + 7, 110, 30),
                  "SPEED x%d" % self.speed, "battle_speed", small=True)
        ui.button(screen, pygame.Rect(WIN_W - 350, TOP_H + 7, 110, 30),
                  "AUTO-RESOLVE", "battle_auto", accent=True, small=True)
        ui.button(screen, pygame.Rect(WIN_W - 230, TOP_H + 7, 100, 30),
                  "RETREAT", "battle_retreat", small=True)
        ui.button(screen, pygame.Rect(WIN_W - 120, TOP_H + 7, 105, 30),
                  "PAUSED [ESC]" if self.paused else "PAUSE [ESC]",
                  "battle_pause", small=False)
        text(screen, "Left-click your ships to select  ·  Right-click an enemy to focus fire",
             WIN_W // 2, WIN_H - 24, F(11), MUTED, "ct", False)
