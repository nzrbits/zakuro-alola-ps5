# Credits and licensing

Zakuro Alola is an independent homebrew project. New project code, documentation and original UI artwork are distributed under the [GNU General Public License, version 3 or later](LICENSE). Third-party notices and file-level license identifiers continue to apply to their respective portions.

## Source in this repository

| Origin | Use and attribution |
| --- | --- |
| [Zakuro 0.2.33](https://github.com/fearkov/zakuro/tree/14e5786904727f8438600741e6b74b65be5e9f42) | Changes to the emulator, loader, renderer, sound and input. [MIT notice for fearkov](licenses/Zakuro.txt). |
| [3dsrecomp](https://github.com/fearkov/3dsrecomp/tree/730fbac3b104a904d1a3d2faab8b3c903fad7a09) | Patch for the local dependency path and bounded compiler parallelism. The [tool](https://github.com/fearkov/3dsrecomp/blob/730fbac3b104a904d1a3d2faab8b3c903fad7a09/Cargo.toml) and [ABI crate](https://github.com/fearkov/3dsrecomp/blob/730fbac3b104a904d1a3d2faab8b3c903fad7a09/abi/Cargo.toml) declare MIT. [MIT text and author credit](licenses/Zakuro.txt). |
| [sticker-star-ps5](https://github.com/meandmydawgcoco-collab/sticker-star-ps5/tree/fa8e9a81ab18042b7697f07cceb418798bdfb341/zakuro-patch) | Generic Zakuro PS5 runner, patches, graphics work, empty guest tables and entry-point adaptations. [MIT notice](licenses/sticker-star-ps5.txt). |
| [Kid Icarus Uprising PS5 Port](https://github.com/KongaTime/Kid-Icarus-Uprising-PS5-Port/tree/bbb1f44c655fb0339153a64a900631972c728833) | Foundation for native startup, controller and audio integration. [MIT notice for fearkov and Patrick Mill](licenses/Kid-Icarus-PS5.txt). |

Project-specific changes include a single-title launcher, streamed image reader, first-start and diagnostic screens, controller profile, menu, audio handling, build scripts and tests. The patches are applied during local builds. Complete upstream checkouts are not vendored here.

## Dependencies built on the user's computer

[The public input manifest](dependencies.json) records URLs and SHA-256 checksums. The following projects retain their own licenses and notices.

- [PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan/tree/7f492b4c6f67a4e8c8c67a4272cfeef22abea9cc) by Mihawk-99 supplies the title tools, runtime shim, graphics integration and link recipe. The build adapts its paths for an exported source tree and a private work directory. Its [upstream notice](https://github.com/mihawk-99/PS5_Vulkan/blob/7f492b4c6f67a4e8c8c67a4272cfeef22abea9cc/NOTICE.md) covers the GPL-3.0-or-later components, BlackBearReloaded's original boilerplate and other dependencies.
- [PS5_Mesa](https://github.com/mihawk-99/PS5_Mesa/tree/1ba9874f478657ccf6da72ce55f0260164cc0bd0) provides the RADV graphics driver. Its upstream notices apply per component.
- [PS5_PayloadSDK](https://github.com/mihawk-99/PS5_PayloadSDK/tree/b83202be73e930050e00de0f1b4d9ec46c0391bf) and [community SDK v0.42](https://github.com/ps5-payload-dev/sdk/releases/tag/v0.42) provide the community platform layer and target headers. They are separate downloads. No proprietary console SDK is included.
- [LLVM](https://llvm.org/), [Rust](https://www.rust-lang.org/), [zlib](https://zlib.net/), the respective Cargo lockfiles and Debian build tools supply the remaining compilation dependencies. See [the build guide](docs/BUILD.md) and [Dockerfile](Dockerfile).

## Interface and design references

The controller mapping and TV layout follow the behavior of [PlayTendoh's controls](https://github.com/premohq/PlayTendoh/blob/v5.1.0/port/azahar/controls.cpp#L20-L43), its [title-specific settings](https://github.com/premohq/PlayTendoh/blob/v5.1.0/port/azahar/core.cpp#L414-L430) and [Azahar's layout calculations](https://github.com/mihawk-99/PS5_Azahar/blob/4aef900a1a903d0aa6ea86fdb1e18236fb0d5907/src/core/frontend/framebuffer_layout.cpp#L187-L258). The user interface and input handling are implemented in this project. The [AlolaHawaiCpp](https://github.com/1iokjamfdjoiasd/AlolaHawaiCpp) project inspired the concept. This source release contains no scene detector from that project.

The island illustration, menus, test screen and icon are original vector and generated raster assets. Rendering uses [Lato](https://www.latofonts.com/) by Łukasz Dziedzic with [resvg-js](https://github.com/thx/resvg-js) and [pngjs](https://github.com/pngjs/pngjs). Font files and npm dependencies are excluded from this repository.

## Distribution boundary

This repository provides source and original UI assets only. It includes no retail game code, Nintendo graphics, game audio, keys, personal saves or generated game binaries. The project license does not grant rights to any game or third-party trademark. Product names identify compatibility. The project has no affiliation with Nintendo, Game Freak, The Pokémon Company or Sony Interactive Entertainment.
