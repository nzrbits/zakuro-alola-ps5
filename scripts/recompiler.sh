#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")/.." && pwd -P)
tree="$here/build/source/recompiler"
kit="$here/build/kit"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$here/build/work/compiler}"
export CARGO_HOME="${CARGO_HOME:-$HOME/.cargo}"
sysroot=$(rustc --print sysroot)
export RUSTFLAGS="--remap-path-prefix=$tree=/3dsrecomp --remap-path-prefix=$here=/src --remap-path-prefix=$CARGO_HOME=/cargo --remap-path-prefix=$sysroot=/rust --remap-path-prefix=$HOME=/home"
mkdir -p "$kit/bin"
cd "$tree"
cargo build --locked --release --bin 3dsrecomp
cargo test --locked --release --lib
cp "$CARGO_TARGET_DIR/release/3dsrecomp" "$kit/bin/3dsrecomp"
llvm-strip "$kit/bin/3dsrecomp"
