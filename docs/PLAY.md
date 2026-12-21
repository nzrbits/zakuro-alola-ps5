# Playing and updating

[Home](../README.md) · [Deutsch](../README.de.md) · [Build guide](BUILD.md)

## Before transferring

Both the standalone diagnostic and full game build use the local homebrew ID `PPSA97861`. Treat the ID as shared. If something else already uses it, stop and identify that installation first. Back up the entire current app with the app closed. Avoid merging two releases under one mount.

The diagnostic is optional. Its **R1**, **L2** and **R3** indicators should react, and **Cross** should play a tone. Hold the touchpad click and press **Options** to exit. The diagnostic remains in that mode even if it finds an image. Use `./alola build` for a playable app.

The private build folder has this structure.

```text
build-…/
├── receipt.json
└── PPSA97861/
    ├── eboot.bin
    ├── game.3ds
    ├── sce_module/libc.prx
    ├── sce_sys/icon0.png
    ├── sce_sys/param.json
    └── zakuro-data/           optional on first launch
```

Transfer the `PPSA97861` directory only. Other supported image names are `game.cci`, `game.cxi` and `game.cia`. There must be exactly one base image. Keep the matching executable and image from the same build. The private receipt remains on the computer.

Use your existing compatible native homebrew setup. For example, an environment using `/data/homebrew` expects the directory directly under that path. Refresh the library after changing the mounted folder if needed. Normal launches from an existing tile do not require a rebuild.

## First launch

Release the button that opened the tile. The first-start screen accepts **Cross** to continue and **Circle** to return. It exits after one minute with no confirmation. The app records a local marker after 61 submitted frames. A successful frame submission alone does not confirm visible gameplay.

Move a finger across the DualSense touchpad to position the pointer. Click briefly to tap. Hold the click to keep pressing. A touchpad shortcut consumes the button combination. Release both buttons before using R1 again. The lower screen must be visible to use touch input.

| German menu item | Meaning |
| --- | --- |
| Weiter | Resume the game. Circle works too. |
| Bildschirmlayout | Cycle stacked, single, large and side-by-side layouts. Saved to the profile. |
| Bildschirme tauschen | Exchange top and bottom positions for this session. |
| Zwischenbilder | Try interpolated frames if the renderer supports them. |
| FPS-Anzeige | Show changes of the top-screen image, extra frames and translated instruction share. |
| Vertex-Shader | CPU is the default. Changing the selection affects the next start. |
| Zur PS5 zurück | Confirm twice to exit. Save in the game before leaving. |

At 1920 × 1080 the default main screen is 1600 × 960 at (0, 60). The 320 × 240 touch screen starts at (1600, 780). The 3× setting controls internal rendering resolution independently of these display rectangles. The optional native percentage estimates a share of guest instructions, separate from CPU load and game frame rate.

## Saves and settings

Prefer a separate backup before every change. The normal data root is `PPSA97861/zakuro-data/`. When creating that directory fails on a read-only mount, the runner tries `/download0/zakuro-alola-97861` instead. Check the active location before moving anything.

| Path relative to the data root | Purpose |
| --- | --- |
| `user/savedata/00040000001B5000/main` | Normal 445,440-byte save. Use an in-game save, never an emulator save state. |
| `user/extdata/` | Extra data with its own directories and metadata |
| `cheats/00040000001B5000.txt` | Optional UTF-8 Citra-format user cheats |
| `ps5-settings.txt` | Saved menu preferences, created when a preference is written |
| `cache/` | Local renderer cache |
| `display-ok-03` | First-start prompt marker |

**Coming from another emulator** — Export or copy the regular `main` save with both apps closed. Use `--save` when building a new folder. The import does not copy an old emulator's extra data, settings or temporary files. Check your trainer and progress under **Continue** before saving. Keep the previous installation intact until you have verified a save and reload.

**Updating Zakuro Alola** — Close the app. Make an independent backup of the current data root. Place a copy of that entire profile in the fresh app folder if you want to continue the same installation. Choose between a complete profile and a selective import so you do not overwrite newer progress. Keep the old binary and game image together in their own backup.

**Optional codes** — A trusted text file can contain named Citra sections with `*citra_enabled` on enabled entries. The launcher checks the format only. Any enabled code suppresses built-in R1 acceleration for the session. A code can change saved data. Leave cheats out of the first launch and keep a clean backup.

**Defaults** — The active profile enables New 3DS mode and uses FIFO presentation. The display, controller and UI settings are listed in [`src/ps5.rs`](../src/ps5.rs). If you edit a backup copy of `ps5-settings.txt`, do so with the app closed. The file uses zero-based choices. For instance, `resolution = 2` selects 3× and `layout = 4` selects the large main screen.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Only the diagnostic appears | Verify the app came from `build` and contains exactly one matching base image. |
| Black screen or PS menu stops responding | Stop testing that build. If the system responds, close the app normally. Keep the previous backup and follow the console manufacturer's recovery guidance if needed. |
| Unexpected new game or missing save | Exit without saving. Confirm the active profile and exact title directory. Restore from a separate verified backup. |
| microSD or extra-data warning | Back up the whole profile. Check whether the prompt explicitly names extra data or a save. Try a separate fresh profile with just a copy of `main`. Preserve the original extra data. |
| Distorted characters or trainers | Choose CPU under **Vertex-Shader** and restart the app. |
| Audio fades while R1 is held | Expected with the built-in speed-up. Release R1 to return to normal sound. |
| R1 only sends R | Check the profile and enabled cheat entries. Active entries suppress extra acceleration. |
| Touch input disappears | Show the lower display again. Release shortcut buttons, then move and click the touchpad. |

## Hardware checklist

Use a separate test folder and a backup. Record the source revision, app mode, console model and display mode. Do not share personal data.

- [ ] The launcher tile opens and exits cleanly.
- [ ] The diagnostic shows all three inputs and plays a tone.
- [ ] A full build reaches the first-start confirmation and the game menu.
- [ ] Normal play and a wild encounter show intact models with CPU vertex processing.
- [ ] Touchpad mapping, screen swap and pause/resume work.
- [ ] R1 accelerates a clean profile. Audio returns after release.
- [ ] A separate test save remains readable after closing and reopening the app.
