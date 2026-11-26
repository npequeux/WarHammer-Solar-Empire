# Warhammer Empire

A galactic 4X strategy game inspired by *Sins of a Solar Empire* and *Civilization*,
dressed in Warhammer 40,000 faction colours and iconography.

Build a stellar empire, develop worlds, research ancient technology, and command
fleets in real-time tactical battles. There are four factions: the Imperium of Man,
the Ork Waaagh!, the Aeldari and the Chaos Legion.

## Features

- **Civilization-style strategy layer** — 38 connected star systems, per-system
  production queues, six building types, a 12-node technology tree with
  prerequisites, credits/production/research economies, and colonization.
- **Sins-style warfare** — fleets travel along hyperlanes; combat opens a
  real-time tactical battle with ship classes, shields, hull bars, engine trails,
  laser fire, focus-fire orders, speed controls, auto-resolve and retreat.
  Capturing a world destroys a level of its buildings.
- **Four AI empires** that expand, colonise, build fleets, research, and attack.
- **Procedural vector art** — no image assets: starfields, nebulae, shaded planets,
  faction-specific ship silhouettes, gothic HUD and tech tree are all drawn at runtime.
- **Pure-Python engine** with JSON save/load, fully drivable headlessly.

## Requirements

Python 3.12+ and [uv](https://docs.astral.sh/uv/). Dependencies are declared in
`pyproject.toml` (only `pygame-ce`). No JavaScript or Java is used anywhere.

## Run

```bash
uv sync
uv run python main.py
```

Optional arguments:

```bash
uv run python main.py --seed 1337        # reproducible galaxy
uv run python main.py --load save.json   # resume a saved game
```

On Windows filesystems where uv cannot hardlink into its cache, use
`UV_LINK_MODE=copy uv sync`.

## Controls

| Input | Action |
| --- | --- |
| Left-click system | Inspect it / set fleet destination when ordering a move |
| Left-click fleet in sidebar | Select fleet (then **MOVE FLEET**) |
| Right-drag | Pan the galaxy |
| Mouse wheel / `+` `-` | Zoom |
| Arrow keys / WASD | Pan |
| `Space` or `N` | End turn |
| `T` | Technology tree |
| `H` | Field manual |
| `F` | Focus selected fleet |
| `Esc` | Cancel order / close modal / pause battle |
| Battle: left-click own ship | Select it |
| Battle: right-click enemy | Focus fire |

## Project layout

```
main.py                 entry point
whempire/data.py        factions, ships, buildings, technologies, names
whempire/engine.py      headless game rules, turn loop, combat, save/load
whempire/ai.py          opponent decisions (uses only engine actions)
whempire/ui.py          pygame renderer, HUD, tech tree, tactical battle
tools/render_test.py    renders screenshot set to shots/
tools/interact_test.py  headless engine + UI interaction checks
```

## Tests

```bash
uv run python tools/interact_test.py
uv run python tools/render_test.py
```

Both use SDL's dummy video driver, so they run without a display. The render test
writes screenshots to `shots/` for visual review.
