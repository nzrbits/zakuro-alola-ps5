#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Run only in the build environment. Every file and clock is synthetic.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
src="$root/build/source/zakuro"
core="$src/crates/zakuro-core/src"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
for module in first_start controls testscreen; do
    rustc --edition 2021 --test "$core/$module.rs" -o "$work/$module"
    "$work/$module"
done
python3 -B tests/profile_audio.py
(
    cd "$src"
    cargo test --locked --lib -p zakuro-common -p zakuro-core -p zakuro-cpu -p zakuro-fs -p zakuro-gpu
)
deps="$src/target/debug/deps"
gpu=("$deps"/libzakuro_gpu-*.rlib)
[[ -f "${gpu[0]}" && ${#gpu[@]} == 1 ]]
rustc --edition 2021 --test tests/ecam_ui.rs -L "dependency=$deps" \
    --extern "zakuro_gpu=${gpu[0]}" -o "$work/overlay"
"$work/overlay"
fs=("$deps"/libzakuro_fs-*.rlib)
[[ -f "${fs[0]}" && ${#fs[@]} == 1 ]]
python3 -B tests/fixture.py "$work"
rustc --edition 2021 --test tests/reader.rs -L "dependency=$deps" \
    --extern "zakuro_fs=${fs[0]}" -o "$work/reader"
ALOLA_FIXTURES="$work" "$work/reader"
(
    cd "$src"
    cargo test --locked --tests -p zakuro-cpu
    cargo test --locked --lib -p zakuro-gpu -- --ignored
)
