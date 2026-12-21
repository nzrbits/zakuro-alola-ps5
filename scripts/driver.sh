#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Build the public PS5_Vulkan dependencies from the verified source exports.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
kit="$root/build/kit"
sdk="$kit/sdk"
vk="$root/build/source/vulkan"
pin=$(python3 -c 'import json; print(json.load(open("dependencies.json"))["sdk"]["url"].split("/")[-1])')
mkdir -p "$kit"/{bin,lib,source,tools,tooling}
export BUILD_JOBS=4
bash build/source/sdk/platform/tools/setup-sdk.sh "$sdk" "$pin" "$vk/.deps/native"
cd "$vk"
ln -s "$sdk" .deps/native/ps5-payload-sdk
bash tools/rebuild-libc.sh
cp runtime/libc.prx "$kit/lib/"
cp build/runtime-shim/ps5-native-tool "$kit/bin/"
cp -a tooling/{native,psbc} "$kit/tooling/"
cp vendor/ps5/sdk/stubs/{agc_canary_link_stub,agc_driver_canary_link_stub}.c "$kit/source/"
cp /opt/libclang_rt.builtins-x86_64.a "$kit/lib/"

# The published archives do not contain .git. Trust the checked revision marker
# only after the download has passed the pinned digest and root-name checks.
python3 - "$kit" <<'PY'
from pathlib import Path
import sys
kit = Path(sys.argv[1])
src = Path("tools/build-radv.sh").read_text()
a = src.index('git -C "$mesa_fork" cat-file')
b = src.index("# poly's kernels", a)
src = src[:a] + 'test "$(cat "$source_tree/.revision")" = "$mesa_revision"\n' + src[b:]
Path("tools/build-export.sh").write_text(src)
flags = Path("tools/radv-link.sh").read_text()
flags = flags.replace('builtins="$("$compiler" --print-resource-dir)/lib/linux/libclang_rt.builtins-x86_64.a"',
                      'builtins="$root/lib/libclang_rt.builtins-x86_64.a"')
flags = flags.replace('local map="$root/build/radv-platform-local.map"', 'local map="$work/radv-platform-local.map"')
flags = flags.replace('mkdir -p "$root/build"', 'mkdir -p "$work"')
assert 'builtins="$root/lib/' in flags and 'local map="$work/' in flags
(kit / "tools/radv-link.sh").write_text(flags)
symbols = kit / "tooling/native/app-symbols.map"
original = symbols.read_text()
assert original.count("_Zd*;") == 1
extra = "mkstemp readlink fork setsid setpgid chroot linkat pthread_setname_np".split()
symbols.write_text(original.replace("_Zd*;", "_Zd*;" + "".join(f"\n        {s};" for s in extra)))
PY
printf '%s\n' '#!/bin/sh' 'exec /usr/bin/ninja -j 4 "$@"' > .deps/work/ninja
chmod +x .deps/work/ninja
export NINJA="$PWD/.deps/work/ninja"
bash tools/build-export.sh release || {
    for log in .deps/work/radv*.log; do
        [[ ! -f $log ]] || tail -n 12 "$log" >&2
    done
    exit 1
}
dest=.deps/native/radv-release
cp "$dest/lib/libvulkan_radeon.ps5.a" "$kit/lib/radv.a"
llvm-strip --strip-debug "$kit/lib/radv.a"
llvm-ranlib "$kit/lib/radv.a"
cat "$dest/PROVENANCE.txt"
