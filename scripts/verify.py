#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline structural checks. Not a substitute for a boot on the console."""

import hashlib
import json
import mmap
import struct
import subprocess
from pathlib import Path

APP = "PPSA97861"
LIBC = "e6ff45d16adf687855cc3b33b0c8a4132b6504360b221e0a34c7e99fb3ba0036"
LLVM = Path("/usr/lib/llvm-19/bin")
BASE = {"eboot.bin", "sce_sys/param.json", "sce_sys/icon0.png", "sce_module/libc.prx"}


def require(condition, msg):
    if not condition:
        raise RuntimeError(msg)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for buf in iter(lambda: f.read(2 * 1024 * 1024), b""):
            h.update(buf)
    return h.hexdigest()


def get(tool, *args):
    return subprocess.check_output([LLVM / tool, *args], text=True, errors="replace")


def check_elf(path, guest):
    with path.open("rb") as f:
        header = f.read(64)
        require(
            header[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<HH", header, 16) == (3, 62),
            "Kein ausführbares ELF für x86-64.",
        )
        entry, at = struct.unpack_from("<QQ", header, 24)
        stride, count = struct.unpack_from("<HH", header, 54)
        regions = []
        for i in range(count):
            f.seek(at + i * stride)
            kind, _, offset, va, _, size, _, _ = struct.unpack("<IIQQQQQQ", f.read(56))
            if kind == 1:
                regions.append((va, offset, size))

        def word(address):
            for start, off, n in regions:
                if start <= address and address + 4 <= start + n:
                    f.seek(off + address - start)
                    return struct.unpack("<I", f.read(4))[0]
            raise RuntimeError("Kein zugehöriges ELF-Segment.")

        expected = {
            "_start",
            "zakuro_ps5_main",
            "zakuro_ps5_audio_start",
            "zakuro_ps5_pad_poll",
            "zakuro_ps5_vulkan_resolver",
            "radv_CreateInstance",
            "recomp_abi",
            "recomp_entry_count",
            "recomp_modules",
            "recomp_generation",
            "recomp_module_count",
            "vk_icdGetInstanceProcAddr",
        }
        symbols = {}
        for line in get("llvm-nm", "--defined-only", path).splitlines():
            parts = line.split(maxsplit=2)
            if len(parts) == 3 and parts[2] in expected:
                symbols[parts[2]] = int(parts[0], 16)
        require(
            set(symbols) == expected,
            "Fehlende Funktionen im Build: " + str(sorted(expected - set(symbols))),
        )
        require(entry == symbols["_start"] and entry != 0, "Ungültiger Einstiegspunkt.")
        abi, functions = word(symbols["recomp_abi"]), word(symbols["recomp_entry_count"])
        generation = word(symbols["recomp_generation"])
        modules = word(symbols["recomp_module_count"])
        # Match the locally built ABI and generator in build/source/recompiler/abi/src/lib.rs.
        require(
            (abi == 8 and generation == 6 and functions > 0)
            if guest
            else (abi == 0 and functions == 0 and generation == 0 and modules == 0),
            "Unerwartete Tabellen für vorab übersetzten Code.",
        )
    require(
        not get("llvm-nm", "-D", "--defined-only", path).strip(), "Unerwartete dynamische Exporte."
    )
    deps = get("llvm-readelf", "-d", path)
    for name in [
        "libSceAgc.prx",
        "libSceAgcDriver.prx",
        "libScePad.sprx",
        "libSceVideoOut.sprx",
        "libSceAudioOut.sprx",
        "libkernel.sprx",
    ]:
        require(name in deps, "Fehlende Laufzeitbibliothek " + name)
    require(
        "libkernel_sys.sprx" not in deps and "libScePosixForWebKit.sprx" not in deps,
        "Ungeeignete Systemmodule.",
    )
    return {
        "architecture": "x86_64",
        "guest_abi": abi,
        "guest_functions": functions,
        "guest_generation": generation,
        "guest_modules": modules,
        "imports": [
            line.split("[")[1].split("]")[0] for line in deps.splitlines() if "(NEEDED)" in line
        ],
    }


def verify_app(folder, suffix=None):
    require(folder.name == APP, "Falsche App-ID.")
    expected = BASE | ({"game" + suffix} if suffix else set())
    files = {
        p.relative_to(folder).as_posix()
        for p in folder.rglob("*")
        if p.is_file() and p.name != ".DS_Store"
    }
    require(
        files == expected and not any(p.is_symlink() for p in folder.rglob("*")),
        "Unvollständiger oder veränderter App-Ordner.",
    )
    meta = json.loads((folder / "sce_sys/param.json").read_text())
    require(
        meta["titleId"] == APP
        and meta["contentId"].split("-")[1] == APP + "_00"
        and len(meta["contentId"]) == 36,
        "Kennung im Startmenü stimmt nicht.",
    )
    icon = (folder / "sce_sys/icon0.png").read_bytes()[:26]
    require(
        icon[:8] == b"\x89PNG\r\n\x1a\n"
        and struct.unpack_from(">IIBB", icon, 16) == (512, 512, 8, 2),
        "Das App-Symbol hat ein falsches Format.",
    )
    require(digest(folder / "sce_module/libc.prx") == LIBC, "Unbekannte Laufzeitbibliothek.")
    app = folder / "eboot.bin"
    with app.open("rb") as fd:
        head = fd.read(32)
        require(head[:4] == bytes.fromhex("4f153d1d"), "Falsches Format der Startdatei.")
        declared, entries = struct.unpack_from("<QH", head, 16)
        require(
            0 < declared <= app.stat().st_size and 0 < entries < 2048, "Abgeschnittene Startdatei."
        )
        for _ in range(entries):
            flags, offset, size, _ = struct.unpack("<QQQQ", fd.read(32))
            require(offset + size <= declared, "Ungültiges Segment der Startdatei.")
        with mmap.mmap(fd.fileno(), 0, access=mmap.ACCESS_READ) as data:
            for marker in (b"/Users/", b"/private/var/folders/", b"/root/.cargo/"):
                require(
                    data.find(marker) < 0,
                    "Lokaler Entwicklungspfad in der Startdatei. Bitte Build-Optionen prüfen.",
                )
    return {f: digest(folder / f) for f in sorted(BASE)}
