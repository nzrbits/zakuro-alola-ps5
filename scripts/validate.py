#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Read only structural metadata from a locally supplied, readable title."""

import struct
from pathlib import Path

MAX_IMAGE = 8 * 1024**3
BOOT_WINDOW = 8 * 1024**2
TITLE = 0x00040000001B5000
INVALID = "Die Datei ist unvollständig oder kein unterstütztes 3DS-Abbild."
ENCRYPTED = "Die Datei ist als verschlüsselt markiert. Hier wird eine bereits entschlüsselte eigene Kopie benötigt."
WRONG = "Diese Datei ist nicht das Ultrasonne-Basisspiel (00040000001B5000)."


class InputError(ValueError):
    pass


def align(n):
    return (n + 63) & ~63


def positive(condition, msg=INVALID):
    if not condition:
        raise InputError(msg)


def check_game(filename):
    path = Path(filename)
    positive(path.is_file(), "Es wird eine lokale Datei benötigt.")
    length = path.stat().st_size
    positive(length <= MAX_IMAGE, "Das Abbild ist größer als 8 GiB.")
    with path.open("rb") as source:

        def read(off, n):
            positive(0 <= off <= length and 0 <= n <= length - off)
            source.seek(off)
            data = source.read(n)
            positive(len(data) == n)
            return data

        def le32(off):
            return struct.unpack("<I", read(off, 4))[0]

        def be(off, n):
            return int.from_bytes(read(off, n), "big")

        def cia():
            bitmap = read(0x20, 0x2000)
            meta = align(align(align(0x2020) + le32(8)) + le32(12))
            meta_size = le32(16)
            positive(4 <= meta_size <= length - meta)
            base = align(meta + meta_size)
            sigsize = {0: 0x240, 1: 0x140, 2: 0x80, 3: 0x240, 4: 0x140, 5: 0x80}.get(
                be(meta, 4) & 65535
            )
            positive(sigsize is not None and sigsize + 0xA0 <= meta_size)
            block = meta + sigsize
            positive(be(block + 0x4C, 8) == TITLE, WRONG + " Eine Update-Datei reicht nicht.")
            count = be(block + 0x9E, 2)
            records = block + 0xC4 + 64 * 0x24
            positive(0 < count <= 65535 and records + count * 0x30 <= meta + meta_size)
            for i in range(count):
                record = records + i * 0x30
                index = be(record + 4, 2)
                if not (bitmap[index // 8] & (0x80 >> (index % 8))):
                    continue
                size = be(record + 8, 8)
                positive(0 < size <= length - base)
                if index == 0:
                    positive(not (be(record + 6, 2) & 1), ENCRYPTED)
                    return base, base + size
                base = align(base + size)
            raise InputError(INVALID)

        kind = read(0x100, 4)
        limit = length
        if kind == b"NCSD":
            offset = le32(0x120) * 512
            positive(offset >= 512)
            amount = le32(0x124) * 512
            positive(amount > 0)
            limit = offset + amount
            positive(limit <= length)
            suffix = ".cci" if path.suffix.lower() == ".cci" else ".3ds"
        elif kind == b"NCCH":
            offset = 0
            suffix = ".cxi"
        elif le32(0) == 0x2020:
            offset, limit = cia()
            suffix = ".cia"
        else:
            raise InputError(
                "Bitte eine eigene entpackte .3ds-, .cci-, .cxi- oder .cia-Datei auswählen."
            )
        positive(offset + 0x600 <= limit and read(offset + 0x100, 4) == b"NCCH")
        positive(int.from_bytes(read(offset + 0x118, 8), "little") == TITLE, WRONG)
        flags = read(offset + 0x188, 8)
        positive(flags[7] & 4 or flags[3] == 0, ENCRYPTED)
        exefs = offset + 512 * le32(offset + 0x1A0)
        exelen = 512 * le32(offset + 0x1A4)
        content = offset + 512 * le32(offset + 0x1B0)
        size = 512 * le32(offset + 0x1B4)
        positive(exefs >= offset + 0x600 and 512 <= exelen <= limit - exefs)
        positive(
            not flags[7] & 2 and content >= exefs + exelen and 0 < size <= limit - content,
            "Die Spieldaten fehlen oder sind abgeschnitten. Eine vollständige eigene Kopie wird benötigt.",
        )
        for slot in range(exefs, exefs + 160, 16):
            if read(slot, 8).rstrip(b"\0") == b".code":
                start = 512 + le32(slot + 8)
                positive(0 < le32(slot + 12) <= exelen - start)
                break
        else:
            raise InputError(INVALID if flags[7] & 4 else ENCRYPTED)
        positive(
            read(content, 4) == b"IVFC",
            "Der Datenbereich ist nicht lesbar. Bitte eine vollständige, bereits entschlüsselte Kopie verwenden.",
        )
        # Match the bounded reader. Reject images the console cannot open
        # before investing time in a translation or touching any output.
        positive(size >= 0x60 and le32(content + 4) == 0x10000)
        exponent = le32(content + 0x4C)
        positive(exponent <= 31)
        block = 1 << exponent
        level3 = content + ((0x60 + le32(content + 8) + block - 1) & -block)
        end = min(BOOT_WINDOW, content + size)
        window_error = "Das Dateiverzeichnis passt nicht in das 8-MiB-Startfenster."
        positive(level3 + 0x28 <= end, window_error)
        positive(le32(level3) == 0x28)
        for field in (0x0C, 0x1C):
            start = level3 + le32(level3 + field)
            positive(start + le32(level3 + field + 4) <= end, window_error)
    return suffix
