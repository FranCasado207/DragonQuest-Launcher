# Dragon Quest Launcher

One window to download, build and play the native PC versions of the Nintendo DS
Dragon Quest games.

| Game | Windows | Linux |
| --- | --- | --- |
| Dragon Quest IV | [GoldieLeGenie/DQIV-Recompiled](https://github.com/GoldieLeGenie/DQIV-Recompiled) | [FranCasado207/DQIV-Recompiled-linux](https://github.com/FranCasado207/DQIV-Recompiled-linux) |
| Dragon Quest V | [GoldieLeGenie/DQV-Recompiled](https://github.com/GoldieLeGenie/DQV-Recompiled) | [FranCasado207/DQV-Recompiled-linux](https://github.com/FranCasado207/DQV-Recompiled-linux) |

The game ports are the work of [GoldieLeGenie](https://github.com/GoldieLeGenie)
([support them on Ko-fi](https://ko-fi.com/goldiie)). **No game data is included**: you need your own
European ROMs. This is a fan project, not affiliated with Square Enix.

## Running

**Linux** (experimental): install Python 3.10+, PySide6, git, CMake, Ninja, g++ and the 32-bit
development libraries (Arch: the `multilib` repository's `lib32-gcc-libs`, `lib32-glibc`,
`lib32-libx11`, `lib32-libglvnd`, `lib32-pipewire`, `lib32-wayland`), then run `./run.sh`.

**Windows**: install Python 3.10+, then double-click `run.bat`. Dragon Quest V uses the project's
official installer. Dragon Quest IV is built from source: it needs git and Visual Studio with the
**Desktop development with C++** workload.

## Using it

1. Pick a game in the left bar and press **Download**.
2. **Choose ROM** (`.nds`, or a `.zip` holding it): `YIVP` for IV, `YV5P` for V.
3. Optionally **Add HD sound** with the Android version's `.obb` files.
4. Press **Install**, then **Play**.

Already have a copy of a project? **Use existing folder** points the launcher at it.
Downloads go to `~/.local/share/dq-launcher` (Windows: `%LOCALAPPDATA%\DQLauncher`).

## Artwork

The backdrops are original and drawn by the launcher. Game icons and screenshots are read on your
computer from your ROM or from the downloaded project; none are part of this repository.
