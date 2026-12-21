#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Local PS5 homebrew application build using the public PS5_Vulkan title tools.
set -euo pipefail
umask 077
# Keep the SDK provider order stable regardless of the host locale.
export LC_ALL=C
here=$(cd "$(dirname "$0")/.." && pwd -P)
root="$here/build/kit"
work="${1:?please give an output folder}"
mkdir -p "$work"
work=$(cd "$work" && pwd -P)
sdk_root="$root/sdk"
export LLVM_CONFIG="${LLVM_CONFIG:-/usr/lib/llvm-19/bin/llvm-config}"
llvm="$("$LLVM_CONFIG" --bindir)"
export PATH="$llvm:$PATH"
declare -a radv_linker_script radv_link_flags radv_link_inputs
# shellcheck source=/dev/null
source "$root/tools/radv-link.sh"
radv_link_recipe "$root" "$sdk_root" "$root/lib/radv.a"
tool="$root/bin/ps5-native-tool"
if [ "$#" -eq 1 ]; then
    guest="$root/obj/no-game-code.o"
    echo "Interpreter build without game data."
else
    guest=$2
    test -s "$guest"
    echo "Linking locally compiled code."
fi
"$sdk_root/bin/prospero-lld" "${radv_linker_script[@]}" --eh-frame-hdr "${radv_link_flags[@]}" \
    --version-script "$root/tooling/native/app-symbols.map" --gc-sections --exclude-libs=ALL -e _start -o "$work/llvm-pie.elf" \
    "$root/obj/app_crt.o" "$root/obj/app_cpp_runtime.o" "$root/obj/entry.o" \
    "$root/lib/core.a" "$guest" \
    "$root/stubs/libSceAgc.so" "$root/stubs/libSceAgcDriver.so" "${radv_link_inputs[@]}" \
    --as-needed "$sdk_root"/target/lib/*.so
"$llvm/llvm-strip" --strip-debug "$work/llvm-pie.elf"
"$tool" link --in "$work/llvm-pie.elf" --out "$work/eboot.elf" --stub-dir "$sdk_root/target/lib" \
    --stub "$root/stubs/libSceAgc.so" --stub "$root/stubs/libSceAgcDriver.so" \
    --module-sdk 0x02000009 --companion-sdk 0x08050001 --file-name eboot.elf
"$tool" self --sign --in "$work/eboot.elf" --out "$work/eboot.bin" --magic 0x1D3D154F
test -s "$work/eboot.bin"
