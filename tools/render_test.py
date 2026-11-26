"""Headless render checks: draw key screens to PNG with SDL's dummy driver."""

import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame  # noqa: E402

from whempire import data, engine  # noqa: E402
from whempire.ui import WIN_H, WIN_W, GameUI  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "shots")
os.makedirs(OUT, exist_ok=True)


def shot(ui, name):
    ui.draw()
    path = os.path.join(OUT, name + ".png")
    pygame.image.save(ui.screen, path)
    print("saved", path)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    st = engine.new_game(seed=1337)
    ui = GameUI(screen, st)
    shot(ui, "01_galaxy")

    # Give the player a developed empire so the sidebar has content.
    pid = st["player"]
    cap = engine.get_empire(st, pid)["capital"]
    st["empires"][pid]["credits"] = 600
    for b in data.BUILDING_ORDER:
        engine.queue_building(st, pid, cap, b)
    engine.set_research(st, pid, "cruisers")
    for _ in range(8):
        engine.advance_turn(st)
        engine.finish_turn(st)
    ui.selected_sys = cap
    shot(ui, "02_developed")

    ui.mode = "tech"
    shot(ui, "03_tech")
    ui.mode = "help"
    shot(ui, "04_help")
    ui.mode = "map"

    # Synthetic battle: two neighbouring fleets of mixed classes.
    a = engine.new_fleet(st, "imperium", cap,
                         {"frigate": 3, "cruiser": 2, "battleship": 1},
                         "Imperial Strike Fleet")
    d = engine.new_fleet(st, "orks", cap,
                         {"frigate": 4, "cruiser": 2}, "Ork Waaagh! Flotilla")
    ev = {"type": "battle", "system": cap, "attackers": [a], "defenders": [d],
          "attacker": "imperium", "defender": "orks", "resolved": False}
    ui.battle = type("B", (), {})()  # placeholder replaced below
    from whempire.ui import TacticalBattle
    ui.battle = TacticalBattle(ui, ev)
    ui.draw()
    pygame.image.save(ui.screen, os.path.join(OUT, "05_battle.png"))
    print("saved", os.path.join(OUT, "05_battle.png"))
    for _ in range(30):
        if ui.battle is None:
            break
        ui.battle.update(0.05)
    if ui.battle is not None:
        ui.draw()
        pygame.image.save(ui.screen, os.path.join(OUT, "05b_battle_action.png"))
        print("saved", os.path.join(OUT, "05b_battle_action.png"))
    for _ in range(120):
        if ui.battle is None:
            break
        ui.battle.update(0.05)
    print("battle finished:", ui.battle is None or ui.battle.finished)
    shot(ui, "06_after_battle")
    pygame.quit()


if __name__ == "__main__":
    main()
