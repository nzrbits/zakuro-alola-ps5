#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Cross-compile the patched emulator and prepare the local linker inputs.
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")/.." && pwd -P)
src="$here/build/source/zakuro"
llvm=/usr/lib/llvm-19/bin
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$here/build/work/core}"
export CARGO_HOME="${CARGO_HOME:-$HOME/.cargo}"
export CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=4 CARGO_TERM_COLOR=never
export RUSTC_BOOTSTRAP=1
sysroot=$(rustc --print sysroot)
export CARGO_TARGET_X86_64_UNKNOWN_FREEBSD_RUSTFLAGS="-Zhas-thread-local=no --remap-path-prefix=$CARGO_HOME=/cargo --remap-path-prefix=$here=/src --remap-path-prefix=$CARGO_TARGET_DIR=/build --remap-path-prefix=$sysroot=/rust --remap-path-prefix=$HOME=/home"
export CC_x86_64_unknown_freebsd="$llvm/clang"
export AR_x86_64_unknown_freebsd="$llvm/llvm-ar"
export CFLAGS_x86_64_unknown_freebsd="--target=x86_64-unknown-freebsd -ffile-prefix-map=$CARGO_HOME=/cargo -ffile-prefix-map=$here=/src -ffile-prefix-map=$CARGO_TARGET_DIR=/build -ffile-prefix-map=$HOME=/home"
export CARGO_PROFILE_RELEASE_LTO=thin CARGO_PROFILE_RELEASE_DEBUG=0 CARGO_PROFILE_RELEASE_CODEGEN_UNITS=4 CARGO_PROFILE_RELEASE_OPT_LEVEL=3
python3 -B "$here/scripts/overlay.py"
cd "$src"
cargo rustc -Zbuild-std=std,panic_unwind --target x86_64-unknown-freebsd --release --locked -p zakuro-core --lib --crate-type staticlib --features ps5
bash "$here/scripts/objects.sh" "$CARGO_TARGET_DIR/x86_64-unknown-freebsd/release/libzakuro_core.a"
