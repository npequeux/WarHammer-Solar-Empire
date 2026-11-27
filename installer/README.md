# Warhammer Empire 3D — Windows installer

## Build the installer

Requirements: Unity 2022.3 LTS and [Inno Setup 6](https://jrsoftware.org/isinfo.php).

```bash
# 1. Build the standalone player (from this repository root)
"/c/Users/npequ/AppData/Local/Unity/bin/unity.exe" build \
  --target StandaloneWindows64 \
  --execute-method WarhammerEmpire.EditorTools.BuildPlayer.BuildWindows \
  unity/WarhammerEmpire3D

# 2. Compile the installer
"C:/Users/npequ/AppData/Local/Programs/Inno Setup 6/ISCC.exe" installer/WarhammerEmpire3D.iss
```

The setup executable is written to `Installer/WarhammerEmpire3D-Setup-v0.2.0.exe`.

## Install

Run the setup executable. It installs per-user to
`%LOCALAPPDATA%\Warhammer Empire 3D`, adds a Start Menu entry, and optionally
a desktop shortcut. No administrator rights are required. Launch the game from
the Start Menu, desktop shortcut, or the final page of the installer.
