# Warhammer Empire

A 3D galactic 4X strategy game inspired by *Sins of a Solar Empire* and
*Civilization*, dressed in Warhammer 40,000 faction colours and iconography.
The default renderer is a hardware-accelerated 3D galaxy and 3D tactical battle;
the original 2D renderer is still available with `--2d`.

Build a stellar empire, develop worlds, research ancient technology, and command
fleets in real-time tactical battles. There are four factions: the Imperium of Man,
the Ork Waaagh!, the Aeldari and the Chaos Legion.

## Features

- **Civilization-style strategy layer** — 38 connected star systems, per-system
  production queues, six building types, a 12-node technology tree with
  prerequisites, credits/production/research economies, and colonization.
- **Hardware 3D renderer** — orbitable galaxy of lit stars, orbital rings,
  procedurally textured planets (fBm terrain, ice caps, clouds, rings, atmosphere)
  and detailed 3D ship hulls, with starfield and nebulae.
- **Sins-style warfare** — fleets travel along hyperlanes; combat opens a
  real-time top-down 3D fleet action with engine wakes, laser fire, hull bars,
  focus-fire orders, speed controls, auto-resolve and retreat. Capturing a world
  destroys a level of its buildings.
- **Four AI empires** that expand, colonise, build fleets, research, and attack.
- **Procedural assets** — planet textures, nebulae, fonts and 3D meshes are
  generated at runtime; no downloaded art assets are required.
- **Pure-Python engine** with JSON save/load, fully drivable headlessly.

## Requirements

Python 3.12+ and [uv](https://docs.astral.sh/uv/). Dependencies are declared in
`pyproject.toml` (`pygame-ce`, `moderngl`, `numpy`, `Pillow`).
No JavaScript or Java is used anywhere.

## Run

```bash
uv sync
uv run python main.py
```

Optional arguments:

```bash
uv run python main.py --seed 1337        # reproducible galaxy
uv run python main.py --load save.json   # resume a saved game
uv run python main.py --2d               # original 2D renderer
uv run python main.py --battle-demo      # stage a paused 3D fleet action
uv run python main.py --closeup          # start zoomed into your home system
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
| 3D: right-drag | Orbit camera |
| 3D: middle-drag | Pan camera |
| 3D: `Q`/`E`, `R`/`F` | Rotate / change camera elevation |
| 3D: wheel | Zoom in to planets and ships |
| `Esc` | Cancel order / close modal / pause battle |
| Battle: left-click own ship | Select it |
| Battle: right-click enemy | Focus fire |

## Project layout

```
main.py                 entry point
whempire/data.py        factions, ships, buildings, technologies, names
whempire/engine.py      headless game rules, turn loop, combat, save/load
whempire/ai.py          opponent decisions (uses only engine actions)
whempire/ui.py          pygame HUD, tech tree, tactical simulation
whempire/assets3d.py    procedural HD planet textures and 3D ship meshes
whempire/view3d.py      ModernGL 3D renderer and camera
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
