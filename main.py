"""Entry point for Warhammer Empire."""

import os
import random
import sys

import pygame

from whempire import engine
from whempire.ui import WIN_H, WIN_W, GameUI


def main():
    seed = None
    load_path = None
    if "--seed" in sys.argv:
        try:
            seed = int(sys.argv[sys.argv.index("--seed") + 1])
        except (ValueError, IndexError):
            pass
    if "--load" in sys.argv:
        try:
            load_path = sys.argv[sys.argv.index("--load") + 1]
        except IndexError:
            pass

    pygame.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption("Warhammer Empire - Galactic Conquest")
    try:
        icon = pygame.Surface((32, 32), pygame.SRCALPHA)
        pygame.draw.polygon(icon, (222, 183, 104),
                            [(16, 2), (28, 26), (16, 20), (4, 26)])
        pygame.display.set_icon(icon)
    except Exception:
        pass

    if load_path and os.path.exists(load_path):
        with open(load_path, encoding="utf-8") as fh:
            state = engine.load_game(fh.read())
    else:
        state = engine.new_game(seed=seed)
    if "--2d" not in sys.argv:
        try:
            from whempire.view3d import run_3d
            run_3d(state, demo_battle="--battle-demo" in sys.argv,
                   closeup="--closeup" in sys.argv)
            return
        except Exception as exc:  # pragma: no cover - depends on GPU/driver
            print("3D renderer unavailable (%s); falling back to 2D." % exc)
            pygame.display.set_mode((WIN_W, WIN_H))
            screen = pygame.display.get_surface()

    ui = GameUI(screen, state)

    clock = pygame.time.Clock()
    running = True
    while running:
        dt = min(0.1, clock.tick(60) / 1000.0)
        for event in pygame.event.get():
            if ui.handle_event(event) == "quit":
                running = False
        ui.update(dt)
        ui.draw()
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
