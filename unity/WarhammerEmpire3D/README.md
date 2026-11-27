# Warhammer Empire 3D (Unity)

A real Unity 3D version of the game. C# only — no JavaScript or Java.

## Open it

1. Install **Unity Hub** and Unity **2022.3 LTS** (any 2022.3 patch works).
2. In Unity Hub: **Add** → select `unity/WarhammerEmpire3D` from this repository.
3. Open the project. Unity will import it and generate `Library/` on first open (a few minutes).
   A Unity account sign-in is required once to activate the free Personal license.
4. The project auto-enters Play mode via `Assets/Editor/AutoPlay.cs`; `Bootstrap`
   creates the scene at runtime, so there is no scene to wire up. Remove that
   editor script if you prefer starting Play manually.

No asset store packages, URP setup or imported art are needed. The built-in render
pipeline is used, and every visual is generated procedurally at runtime.

## What you get

- Orbitable 3D galaxy: 38 star systems, hyperlanes, ownership rings, animated orbits.
- **2048×1024 procedural planet textures** with layered terrain noise, polar ice,
  cloud cover, atmosphere shells, halos and rings for large worlds.
- **Indexed 3D ship meshes** for Frigates, Cruisers, Battleships, Carriers,
  Transports and Titans, tinted by faction with emissive engine/accent parts.
- Starfield, nebula billboards, corona glows and lit ship/planet shaders
  (`Assets/Shaders`).
- Civilization layer: building queues, technology tree, production, research, AI.
- Sins-style warfare: fleets move along lanes; entering an occupied world opens a
  real-time 3D fleet battle with engine wakes, shield bubbles, double-layer laser
  beams, impact flashes, explosions, dynamic camera framing, selectable ships,
  right-click focus fire and auto-resolve.
  auto-resolve.

## Controls

| Input | Action |
| --- | --- |
| Left-click system | Inspect / confirm fleet destination |
| Right-drag | Orbit camera |
| Middle-drag | Pan camera |
| Wheel | Zoom (down to planets and ships) |
| `Space` | End turn |
| `T` / `H` | Tech tree / field manual |
| `Esc` | Cancel order, close modal, toggle battle speed |

## Layout

```
Assets/Scripts/Core/     data tables, game state, rules, AI, controller
Assets/Scripts/World/    procedural textures/meshes, 3D galaxy view
Assets/Scripts/Combat/   real-time 3D battle
Assets/Scripts/UI/       immediate-mode HUD
Assets/Shaders/          ship, planet, atmosphere and unlit glow shaders
```

The Python implementation in the repository root remains the playable reference
build; this Unity project is the high-resolution 3D edition. See also the root
`README.md` for the Python desktop build.
