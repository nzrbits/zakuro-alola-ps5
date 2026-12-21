#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")/.." && pwd -P)
root="$here/build/kit"
sdk_root="$root/sdk"
export LLVM_CONFIG="${LLVM_CONFIG:-/usr/lib/llvm-19/bin/llvm-config}"
llvm="$("$LLVM_CONFIG" --bindir)"
export PATH="$llvm:$PATH"
native="$root/tooling/native"
mkdir -p "$root"/{obj,stubs}
cxx(){ "$sdk_root/bin/prospero-clang++" -std=c++20 -O2 -fno-exceptions -fno-rtti "-ffile-prefix-map=$here=/src" "$@"; }
cc_ps5(){ "$sdk_root/bin/prospero-clang" -std=c11 -O2 "-ffile-prefix-map=$here=/src" "$@"; }
cc_ps5 -DZAKURO_PS5_RADV_SDK -DZAKURO_PS5_TITLE_ID='"PPSA97861"' -c "$here/src/entry.c" -o "$root/obj/entry.o"
cc_ps5 -fPIC -c "$here/src/no-game-code.c" -o "$root/obj/no-game-code.o"
cxx -c "$native/app_crt.cpp" -o "$root/obj/app_crt.o"
cxx -c "$native/app_cpp_runtime.cpp" -o "$root/obj/app_cpp_runtime.o"
stub(){
    cc_ps5 -fPIC -c "$root/source/$2" -o "$root/obj/$1-stub.o"
    "$sdk_root/bin/prospero-lld" --shared -soname "$1.prx" -o "$root/stubs/$1.so" "$root/obj/$1-stub.o"
}
stub libSceAgc agc_canary_link_stub.c
stub libSceAgcDriver agc_driver_canary_link_stub.c
"$llvm/llvm-objcopy" --strip-debug --redefine-sym stat=zakuro_stat12_stat --redefine-sym lstat=zakuro_stat12_lstat \
 --redefine-sym fstat=zakuro_stat12_fstat --redefine-sym readdir=zakuro_dirent12_readdir "$1" "$root/lib/core.a"
file "$root/obj/entry.o" "$root/lib/core.a"
