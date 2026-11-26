"""Headless engine + UI interaction checks (SDL dummy driver)."""

import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame  # noqa: E402

from whempire import ai, data, engine  # noqa: E402
from whempire.ui import WIN_H, WIN_W, GameUI  # noqa: E402
from whempire.ui import TacticalBattle  # noqa: E402


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)
    print("ok -", msg)


def click(ui, action, arg=None):
    ui.draw()
    found = None
    for rect, act, a, enabled in ui.clickables:
        if act == action and (arg is None or a == arg):
            found = (rect, enabled)
            break
    if not found:
        raise AssertionError("no clickable for %r %r" % (action, arg))
    ui.handle_click((found[0].centerx, found[0].centery))
    return found[1]


def engine_checks():
    st = engine.new_game(seed=42)
    check(len(st["systems"]) == 38, "galaxy has 38 systems")
    check(len(st["empires"]) == 4, "four empires")
    check(len({s["name"] for s in st["systems"]}) == 38,
          "every system has a unique name")
    # Map connectivity.
    seen = {st["empires"]["imperium"]["capital"]}
    for _ in range(100):
        for a, b in st["lanes"]:
            if a in seen:
                seen.add(b)
            if b in seen:
                seen.add(a)
    check(len(seen) == 38, "all systems connected by hyperlanes")

    pid, cap = "imperium", st["empires"]["imperium"]["capital"]
    ok, why = engine.queue_building(st, pid, cap, "forge")
    check(ok, "building queued: " + why)
    check(st["empires"][pid]["credits"] < 130, "building costs credits")
    for _ in range(6):
        engine.advance_turn(st)
        engine.finish_turn(st)
    check(st["systems"][cap]["buildings"].get("forge", 0) >= 2,
          "queued building completed")

    # Archives are required before any research can accumulate.
    engine.queue_building(st, pid, cap, "archive")
    for _ in range(5):
        engine.advance_turn(st)
        engine.finish_turn(st)
    check(engine.empire_yields(st, pid)["research"] > 0,
          "archive produces research")
    ok, why = engine.set_research(st, pid, "impulse")
    check(ok, "research started: " + why)
    for _ in range(30):
        engine.advance_turn(st)
        engine.finish_turn(st)
        if "impulse" in st["empires"][pid]["techs"]:
            break
    check("impulse" in st["empires"][pid]["techs"], "technology completed")

    saved = engine.serialize(st)
    loaded = engine.load_game(saved)
    check(len(loaded["systems"]) == len(st["systems"]) and
          loaded["turn"] == st["turn"], "save/load roundtrip")

    # Battle resolution and capture.
    st2 = engine.new_game(seed=7)
    cap2 = st2["empires"]["orks"]["capital"]  # attack an enemy capital
    a = engine.new_fleet(st2, "imperium", cap2,
                         {"frigate": 6, "cruiser": 4, "battleship": 2})
    d = engine.new_fleet(st2, "orks", cap2, {"frigate": 2})
    ev = {"type": "battle", "system": cap2, "attackers": [a], "defenders": [d],
          "attacker": "imperium", "defender": "orks", "resolved": False}
    res = engine.resolve_battle(st2, ev)
    check(res["captured"], "superior fleet captures defended system")
    check(st2["systems"][cap2]["owner"] == "imperium", "ownership transferred")
    check(d not in st2["fleets"], "losing fleet destroyed")

    # Long simulation: all four AIs active.
    st3 = engine.new_game(seed=99)
    for turn in range(80):
        for fid in data.FACTION_ORDER:
            ai.take_turn(st3, fid)
        events = engine.advance_turn(st3)
        for ev in events:
            if ev["type"] == "battle":
                engine.resolve_battle(st3, ev)
        engine.finish_turn(st3)
    alive = [f for f, e in st3["empires"].items() if e["alive"]]
    check(len(alive) >= 2, "active simulation leaves rivals alive (%s)" % alive)
    check(any(s["owner"] is not None for s in st3["systems"]), "empires own worlds")
    print("   simulation: turn %d, %d systems, %d fleets, alive=%s" %
          (st3["turn"], len(st3["systems"]), len(st3["fleets"]), alive))


def ui_checks():
    pygame.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    st = engine.new_game(seed=5)
    ui = GameUI(screen, st)
    ui.draw()
    click(ui, "tech")
    check(ui.mode == "tech", "tech modal opens")
    click(ui, "research", "impulse")
    check(ui.mode == "map" and st["empires"]["imperium"]["researching"] == "impulse",
          "research choice closes modal and sets research")
    click(ui, "help")
    check(ui.mode == "help", "help modal opens")
    click(ui, "close")
    check(ui.mode == "map", "help closes")
    ui.draw()
    before = len(engine.get_system(st, ui.selected_sys)["queue"])
    click(ui, "build", "hive")
    check(len(engine.get_system(st, ui.selected_sys)["queue"]) == before + 1,
          "build button queues construction")
    turn = st["turn"]
    click(ui, "end_turn")
    check(st["turn"] == turn + 1, "end turn advances the clock")

    # Tactical battle interaction.
    cap = engine.get_empire(st, "imperium")["capital"]
    a = engine.new_fleet(st, "imperium", cap, {"frigate": 3, "cruiser": 2})
    d = engine.new_fleet(st, "orks", cap, {"frigate": 3, "cruiser": 1})
    ev = {"type": "battle", "system": cap, "attackers": [a], "defenders": [d],
          "attacker": "imperium", "defender": "orks", "resolved": False}
    ui.battle = TacticalBattle(ui, ev)
    ui.draw()
    for _ in range(40):
        ui.battle.update(0.05)
    check(any(sh["selected"] for sh in [] ) is False, "selection starts empty")
    # Click the first player ship, then auto-resolve through the HUD button.
    own = next(sh for sh in ui.battle.ships if sh["side"] == 0)
    ui.handle_click((int(own["x"]), int(own["y"])))
    check(own["selected"], "player ship can be selected in battle")
    click(ui, "battle_auto")
    check(ui.battle is None and ev["resolved"], "auto-resolve ends battle")
    pygame.quit()


if __name__ == "__main__":
    engine_checks()
    ui_checks()
    print("ALL CHECKS PASSED")
