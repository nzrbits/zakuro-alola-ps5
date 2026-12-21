#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Materialize the PS5 sources and losslessly unpack the original UI surfaces."""

import shutil
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CRATES = ROOT / "build/source/zakuro/crates"
CORE = CRATES / "zakuro-core/src"


def pixels(name, width=1280, height=720):
    with Image.open(ROOT / "assets" / f"{name}.png") as image:
        if image.size != (width, height) or image.format != "PNG":
            raise ValueError(f"Bad dimensions or format for {name}")
        # The menu atlas already uses premultiplied RGBA. No gamma adjustment.
        return image.convert("RGBA").tobytes()


def stage():
    for source in (ROOT / "src").glob("*.rs"):
        parent = {"card": "zakuro-fs", "widescreen": "zakuro-gpu"}.get(source.stem, "zakuro-core")
        shutil.copyfile(source, CRATES / parent / "src" / source.name)
    base = pixels("loading")
    intro = pixels("start")
    start, stop = 280 * 1280 * 4, 680 * 1280 * 4
    if intro[:start] != base[:start] or intro[stop:] != base[stop:]:
        raise ValueError("First-start overlay extends outside its reserved area")
    for filename, image in [
        ("laden.rgba", base),
        ("start.rgba", intro[start:stop]),
        ("testbild.rgba", pixels("test")),
        ("pause.rgba", pixels("menu", 1024, 1336)),
    ]:
        (CORE / filename).write_bytes(image)


if __name__ == "__main__":
    stage()
