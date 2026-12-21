#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Apply a minimal text diff to each pinned checkout and rebuild the edited shader."""

import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "build/source"


def patch(name):
    tree = UPSTREAM / name
    changes = ROOT / f"patches/{name}.patch"
    for line in changes.read_text().splitlines():
        if line.startswith("--- a/"):
            relative = Path(line[6:])
            if (
                relative.is_absolute()
                or ".." in relative.parts
                or relative.suffix not in {".rs", ".toml", ".frag"}
            ):
                raise ValueError(f"Unexpected patch target {relative}")
            target = tree / relative
            if not target.resolve().is_relative_to(tree.resolve()):
                raise ValueError(f"Path outside of checkout: {relative}")
            target.write_bytes(target.read_bytes().replace(b"\r\n", b"\n"))
    subprocess.run(
        ["patch", "--batch", "--forward", "--fuzz=0", "-p1", "-i", changes], cwd=tree, check=True
    )
    shutil.copyfile(ROOT / f"patches/{name}.lock", tree / "Cargo.lock")


if __name__ == "__main__":
    for dependency in ("zakuro", "recompiler"):
        patch(dependency)
    shaders = UPSTREAM / "zakuro/crates/zakuro-gpu/shaders"
    subprocess.run(["glslc", "present.frag", "-o", "present.frag.spv"], cwd=shaders, check=True)
    subprocess.run(["spirv-val", "present.frag.spv"], cwd=shaders, check=True)
