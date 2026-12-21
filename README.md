<p align="center">
  <img src="assets/icon.png" width="112" alt="Island at sunset">
</p>

<h1 align="center">Zakuro Alola</h1>
<p align="center">
  A PS5 homebrew runner for your own copy of <em>Pokémon Ultra Sun</em><br>
  <a href="README.de.md">Deutsch</a> · <a href="#quick-start">Quick start</a> · <a href="#dualsense">DualSense</a> · <a href="docs/BUILD.md">Build details</a> · <a href="NOTICE.md">Credits</a>
</p>

## Why I built Zakuro Alola

I wanted to play **Pokémon Ultra Sun** on my TV, use the DualSense touchpad for the lower screen and hold R1 to speed through familiar stretches of the game. With my previous setup, the audio would stutter when I sped things up.

Version 0.4 already feels much smoother on my **standard PS5**, even when I’m running through big cities. I can hold R1 without hearing the audio glitches I used to get. That’s what made me want to share this project.

*This is my experience with my own 0.4 build. The public build’s built-in fast-forward fades the audio out while you hold R1 and brings it back when you let go.*

<p align="center">
  <img src="assets/start.png" width="60%" alt="German first-start prompt with the island illustration">
  <img src="docs/pause.png" width="35%" alt="German pause menu with layout, performance and graphics settings">
</p>

**0.4.0 · Source release · Experimental.** A large main screen, touchpad control of the lower screen, a German pause menu and hold-to-speed-up on R1. The default profile uses 3× internal resolution and CPU vertex processing.

The PS5 runs a native x86-64 application. [3dsrecomp](https://github.com/fearkov/3dsrecomp) translates supported ARM code on your computer. [Zakuro](https://github.com/fearkov/zakuro) handles the remaining instructions, 3DS hardware and system services. [PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan) provides the graphics layer. Game timing is unchanged at normal speed. There is no forced 60 FPS patch.

> [!IMPORTANT]
> This repository contains source code and original interface graphics. Bring your own already decrypted base game, title ID `00040000001B5000`. Keep game images, generated code, completed apps, saves, keys, cheats and logs private. No game download, decryption or console modification is provided.

## Quick start

Use a computer with Python 3.10+ and a **local Linux Docker engine** accessible through a Unix socket. You also need a PS5 environment that can already run compatible native homebrew folders. A standard retail console configuration cannot launch this project directly.

1. Extract the source archive or clone the repository. Open a terminal in its root. Keep all personal inputs outside that directory.
2. Check your base game. This only reads container metadata and works without Docker. Replace the example path with your own.

```sh
./alola check "/path/to/your/game.3ds"
```

3. Prepare the public tools once. This step uses the network and can take several minutes. The offline test builds a diagnostic app and translates a tiny arithmetic program. No game is needed for either command.

```sh
./alola prepare
./alola test
```

4. Build locally. The container runs without networking. Your image is supplied at run time, after the public tools have been built.

```sh
./alola build "/path/to/your/game.3ds"
```

The launcher prints a new private folder under `~/Zakuro-Alola-builds/`. Use `python3 alola` in place of `./alola` if your ZIP tool dropped the executable bit. See [build details](docs/BUILD.md) for storage, input formats, tests and troubleshooting.

### First launch

- **Optional hardware check** — `./alola demo` produces a separate diagnostic build. R1, L2 and R3 light their indicators. Cross plays a tone. Hold the touchpad click and press Options to exit.
- **Back up first.** Both modes use `PPSA97861`. Close the app and back up any existing folder, including its `zakuro-data`. Never merge a demo, an old build and a new build.
- Transfer only the complete new `PPSA97861` folder using your existing homebrew setup. For an environment using `/data/homebrew`, the resulting path is `/data/homebrew/PPSA97861/eboot.bin`. Refresh the library if the tile is missing. The build tool has no console connection.
- On the first game launch, release Cross after opening the tile, then press it again at the German prompt. Circle cancels. The prompt exits after a minute of inactivity and is normally skipped on later starts.

## DualSense

| Input | Action |
| --- | --- |
| Cross / Circle | A / B · confirm / back |
| Square / Triangle | X / Y |
| Left stick / right stick | Circle Pad / C-Stick |
| Options / Create | Start / Select |
| Touchpad surface / click | Position the lower-screen cursor / tap or hold |
| Hold touchpad click + Options | Open or close the pause menu |
| Hold touchpad click + R1 / L1 | Cycle layouts / swap screens |
| Hold R1 | Request 2× speed while forwarding the 3DS R button |
| L1 / L2 / R2 | 3DS L / ZL / ZR |

Use the D-pad and Cross in the pause menu. Circle resumes. Confirm **Zur PS5 zurück** twice to exit. Layout and vertex preferences are saved. Vertex changes apply at next launch. Interpolation and counters can be tried during a session.

Actual fast-forward speed depends on the scene. When a user cheat is enabled, the extra speed multiplier is disabled to avoid stacking speed changes. R1 and L1 still reach the game and your own codes. No encounter modifier is bundled.

## Bring a save

To copy a normal in-game `main` file into a fresh output folder, use the optional import switches. You can omit either one.

```sh
./alola build "/path/to/your/game.3ds" \
  --save "/path/to/your/main" \
  --cheats "/path/to/your/codes.txt"
```

The launcher checks the save's size and the text file's shape. It cannot confirm your progress or the safety of a code. Keep the originals and check **Continue** before saving. Stop if the game unexpectedly offers a new game or asks to delete a save. [Save locations, updates and troubleshooting](docs/PLAY.md) cover profile backups and extra data.

## What has been tested

An earlier private 0.4 build ran on a standard PS5 with a compatible homebrew environment. The source release uses a new container build, original UI assets and a cheat-free R1 fallback. Its checks use synthetic data. **This exact public build still needs a hardware play test.** The images above are UI previews.

See [verification](docs/BUILD.md#verification), [contributing](CONTRIBUTING.md) and [security](SECURITY.md). New project work is released under [GPL-3.0-or-later](LICENSE). Third-party work retains its own [notices](NOTICE.md).

Independent fan project. No affiliation with or endorsement by Nintendo, Game Freak, The Pokémon Company or Sony Interactive Entertainment.
