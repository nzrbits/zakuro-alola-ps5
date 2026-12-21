# Building Zakuro Alola

[Home](../README.md) · [Deutsch](../README.de.md) · [Playing and updating](PLAY.md) · [Provenance](../NOTICE.md)

## Requirements

- Python 3.10+ and the local Docker CLI. The launcher uses the Python standard library. Git is optional when using an extracted source ZIP.
- Linux containers with a local Unix socket. The tested host was an Apple Silicon Mac with an isolated Linux ARM64 VM. The Dockerfile also handles Linux AMD64 build hosts. AMD64, other Docker engines and Windows via WSL have not been independently validated for this release.
- The verification VM had seven virtual CPUs, 12 GiB of RAM and a 38 GiB disk. As a starting point, allow 12 GiB RAM and 30 GiB of free disk space for Docker. Leave separate host space for a full copy of your game and the resulting application. Repeated builds can accumulate additional Docker cache.
- A supported PS5 homebrew environment is needed only to play or to run the controller test on a TV. The build host never connects to it.

## Commands

Run these in the repository root. You can substitute `python3 alola` for `./alola`.

| Command | Network | Result |
| --- | --- | --- |
| `./alola check IMAGE` | None | Reads title metadata and rejects unsupported layouts. Docker is optional. |
| `./alola prepare` | Public dependencies | Builds a local tool image, checks the cross-compiler, and runs tests. |
| `./alola test` | None | Translates three original ARM instructions, checks the result and links two temporary PS5 apps. |
| `./alola demo` | None | Writes a diagnostic app for the TV, audio and controller. |
| `./alola build IMAGE` | None | Compiles and packages your own copy into a new private directory. |

`check` and `build` accept `--save FILE` and `--cheats FILE`. For `demo` and `build`, `--output DIRECTORY` selects the parent of a new output directory. Never run these commands against files in an open application. Use a private local folder outside source control and cloud-synced locations.

```sh
./alola prepare
./alola test
./alola demo --output "$HOME/Alola-local"
./alola build "$HOME/MyDumps/game.3ds" --output "$HOME/Alola-local"
```

If a command fails, read the first compiler or validation error above the final exit code. Some validation and console messages are in German. Re-run `prepare` after changing public build inputs. If the local Docker image is missing or stale, the launcher stops before accepting private data into a container.

## Supported inputs

The supported target is **Pokémon Ultra Sun**, base title `00040000001B5000`. Use a trusted, complete, already decrypted local image you have permission to use. Compressed files, standalone updates, DLC, other editions, modified executables and encrypted content are outside the supported scope. There is no key handling.

| Format | Container | Test coverage |
| --- | --- | --- |
| `.3ds` / `.cci` | NCSD cartridge | Synthetic header, reader and compilation checks. A private earlier build also ran a cartridge image on hardware. |
| `.cxi` | Standalone executable NCCH | Synthetic checks only |
| `.cia` | Base application archive | Synthetic checks only |

The input limit is 8 GiB. Headers, executable and relevant directory metadata must fit in the first 8 MiB. The reader serves later data through eight 64 KiB cache slots. The host checks container bounds, title ID, ExeFS, the code entry and RomFS metadata. A structural check cannot prove the identity, integrity or safety of every contained byte.

## How it works

1. [The launcher](../scripts/transport.py) builds a small tar stream from the exact list in [`.dockerignore`](../.dockerignore). It normalizes owners, modes, line endings and timestamps. Untracked files are excluded unless explicitly listed. Docker receives no general home-directory bind mount.
2. [The Dockerfile](../Dockerfile) pins the Rust and Debian base images by digest. [`dependencies.json`](../dependencies.json) records the source revisions and SHA-256 digests of the project archives, SDK and support packages. Cargo runs with lockfiles. Debian package repositories and the availability of upstream archives can change. This is a pinned source recipe with local verification, without a guarantee of byte-identical entire builds.
3. [The driver stage](../scripts/driver.sh) builds Mesa RADV for PS5 and regenerates the PS5_Vulkan runtime. The runtime build compares two builds with its reference digest. [The compiler stage](../scripts/core.sh) applies the source overlays, generates UI textures, compiles the shaders and cross-compiles Zakuro using the x86-64 FreeBSD Rust target and the community PS5 tools.
4. The launcher binds the local image to the public context digest. Private builds run that image by ID with networking disabled, dropped capabilities, an unprivileged user and no project mount. The selected game image travels through standard input. The personal save and cheats stay on the host.
5. [The builder](../scripts/builder.py) links the locally generated code with the PS5 runner. It checks the entry point, architecture, expected imports, recompilation tables and the packaged files. The host accepts four named app files and a private receipt. It compares digests to the local game copy and verifies the result before adding selected profile files.

A build creates an app folder and a sibling `receipt.json`. The receipt contains local hashes and compilation metadata. Keep it private. The game image and its matching `eboot.bin` belong together. Rebuilding is required when the game image changes. Never publish generated C files, object archives, runtime binaries, Docker images or a populated app directory.

## Verification

These commands need no game, account or console.

```sh
python3 -B -m unittest discover -s tests
./alola prepare
./alola test
```

- Python tests cover malformed headers, other titles, invalid offsets, incomplete saves, unsafe output paths, Docker context selection and unexpected package entries.
- [Host tests](../tests/host.sh) exercise the patched Zakuro crates, ARM, Thumb and VFP integration tests, the two normally ignored GPU benchmarks, a sparse file across the 4 GiB boundary, and the same PS5 title loader with four synthetic inputs.
- The pad and UI tests cover shortcuts, touch input, the menu and screen geometry. [The synthetic audio test](../tests/profile_audio.rs) checks the real FIFO and resampler against three simulated display rates for ten minutes each. It measures queue behavior, without a TV or hardware latency measurement.
- The final self-test builds an app with empty guest tables, rejects a synthetic title ID, executes a fixed arithmetic fixture on the build host and verifies the linked PS5 version. The expected result is 42. The PS5 executables themselves are inspected offline.

Before describing a build as tested on hardware, record the source revision, console model, homebrew environment, launch outcome, menu controls, ordinary in-game saving and a restart. Avoid uploading any personal files. See [the play-test checklist](PLAY.md#hardware-checklist).

## Artwork

All images required for the build are checked in. Optional regeneration uses Node.js, npm and the Lato Regular, Medium, Semibold and Bold TTF files. The reference render used Debian's `fonts-lato` package. Set `LATO_DIR` to the directory containing the four fonts on other hosts.

```sh
npm --prefix art ci --ignore-scripts --no-audit --no-fund
npm --prefix art run render
```

## Common build failures

| Symptom | Next step |
| --- | --- |
| No local Unix socket | Start the local Docker engine and select its local context. Remote contexts are refused. |
| Network or dependency checksum error | Check the named dependency and rerun `prepare`. Keep the recorded checksums intact. |
| Container exits with code 137 | Check VM memory, available disk space and other running builds. |
| Missing `IVFC`, invalid title or boot window | Check the original base image and its container. Renaming a file cannot repair it. |
| Image label or digest mismatch | Rebuild the public tool image with `./alola prepare` from an unmodified checkout. |
| Full disk | Inspect `docker system df` and the private output directory before deciding which local files to keep. |
