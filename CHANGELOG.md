# Changelog

## 0.4.0 · First public source candidate

This version packages the console profile as a local build from pinned public inputs. The earlier private 0.4 application and this source candidate are separate builds.

### Player features

- Large top screen and touchpad-controlled lower screen, four layouts and screen swapping.
- German pause menu, Cross to confirm and Circle to return.
- 3× internal resolution, CPU vertex processing and synchronized output by default.
- Hold R1 for built-in acceleration with an audio fade. Enabled user codes take priority.
- Optional local import of a normal save and Citra-format cheats.
- Standalone video, controller and audio diagnostic.

### Build and checks

- Containerized toolchain and local Python launcher with an explicit public build context.
- Bounded reads for cartridge, NCCH and base CIA images. First-start confirmation and a local return path.
- Offline arithmetic fixture, structural checks of PS5 build output, synthetic input and profile tests.
- Private output directories, source-only release checks and original, reproducible UI assets.

### Known limits

This release targets only the Ultra Sun base application. Native execution covers translated instructions and the PS5 host application. The remaining 3DS systems are emulated. No forced frame rate, retail assets, bundled cheats, automatic scene detector or console installer is included. This exact build still needs on-console testing.
