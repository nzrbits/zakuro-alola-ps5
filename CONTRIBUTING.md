# Contributing

Keep changes reviewable and independent of retail files. Describe the affected behavior, the before/after result and how someone can reproduce it with synthetic inputs. Include a short test with changes to the reader, package handling, controls, timings or first-start flow.

## Working locally

1. Keep input images and private output folders outside the repository. No game is needed for the test suite.
2. Run the lightweight checks below. The Python tests use only the standard library.
3. For code, compiler, asset or dependency changes, run `./alola prepare` and `./alola test`. See the [build guide](docs/BUILD.md) for the architecture and optional artwork tools.
4. Distinguish offline checks from on-console results. Describe the homebrew environment and source revision if you ran a hardware test.

```sh
python3 -B -m unittest discover -s tests
python3 -B scripts/release_check.py
git diff --check
```

Optional developer tools are Ruff, ShellCheck, rustfmt and Gitleaks.

```sh
ruff check alola scripts tests
ruff format --check alola scripts tests
shellcheck scripts/*.sh tests/*.sh
rustfmt --edition 2021 --config skip_children=true --check src/*.rs tests/*.rs
gitleaks git --redact
```

## Repository layout

| Directory | Purpose |
| --- | --- |
| `src/` | PS5 entry point, Rust overlays, streamed reader, input, menus and diagnostic |
| `patches/` | Text diffs and locked Rust dependency graphs for exact upstream revisions |
| `scripts/` | Source fetching, local build, packaging and integrity checks |
| `art/` and `assets/` | Original vector sources, generators and pre-rendered interface images |
| `tests/` | Synthetic headers, ARM fixture, loader, controller, audio and host tests |
| `template/` | Public tile metadata only |

When adding a file, review it and add its exact path to [`release-files.txt`](release-files.txt). Only add it to [`.dockerignore`](.dockerignore) when the container needs it. Both lists are explicit. Stage the reviewed paths before running the release check in a Git clone. New upstream components need a source revision, a checksum and a notice.

Contributions must be yours to share under the [project license](LICENSE) or accompanied by a compatible license and attribution. Do not submit game code, assets, launch-ready binaries, keys, personal profiles or instructions for bypassing security protections.

For a proposed release, check a clean extraction of the source archive, rerun the tests there and compare the file list against the tag. Publish only source. Keep all play tests, console transfers and signing decisions separate from public packaging.
