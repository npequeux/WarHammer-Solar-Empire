# Warhammer Empire 3D

A real-time 3D galactic strategy game inspired by *Sins of a Solar Empire* and
*Civilization*, with Warhammer 40K factions. Built in Unity (C# only).

The project lives in [`unity/WarhammerEmpire3D`](unity/WarhammerEmpire3D).
Open that folder with Unity Hub (Unity 2022.3 LTS) and press Play — the game
bootstraps itself, so there is no scene to configure.

## Features

- Orbitable 3D galaxy with 38 hyperlane-connected star systems and four AI empires.
- Procedurally generated 2048×1024 planet textures, atmosphere shells, rings,
  starfield, nebulae and lit 3D ship meshes — no downloaded art assets.
- Civilization-style layer: buildings, production queues, research tree, economy,
  colonization and fleet movement.
- Real-time 3D fleet battles with lasers, shields, engine wakes, explosions and
  auto-resolve.

The previous Python implementation was removed from the repository; it remains
available in git history if needed.

## Controls

Left-click selects systems. Right-drag orbits the camera, middle-drag pans,
wheel zooms. `Space` ends the turn, `T` opens the tech tree, `H` opens the
field manual, `Esc` cancels or toggles battle speed.
