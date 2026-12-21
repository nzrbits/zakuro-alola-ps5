# SPDX-License-Identifier: GPL-3.0-or-later
"""Tiny original, non-game ARM test. No retail title data, no network."""

import struct
from pathlib import Path

TEST_ID = 0x000400000FF3DE00


def image():
    # return (23 + 19). The surrounding mock header follows the documented
    # 3dsrecomp test layout. Its reserved ID intentionally fails game checks.
    arm = struct.pack("<III", 0xE3A00017, 0xE2800013, 0xE12FFF1E)
    buf = bytearray(0x800)
    buf[0x100:0x104] = b"NCCH"
    struct.pack_into("<Q", buf, 0x118, TEST_ID)
    buf[0x18F] = 4
    struct.pack_into("<II", buf, 0x1A0, 3, 2)
    buf[0x200:0x208] = b"AddProbe"
    struct.pack_into("<III", buf, 0x210, 0x100000, 1, len(arm))
    buf[0x600:0x605] = b".code"
    struct.pack_into("<I", buf, 0x60C, len(arm))
    return bytes(buf) + arm


def put(buf, at, v, n=4, end="little"):
    buf[at : at + n] = v.to_bytes(n, end)


def partition():
    out = bytearray(image())
    out.extend(bytes(0xC00 - len(out)))
    put(out, 0x1B0, 5)
    put(out, 0x1B4, 1)
    out[0xA00:0xA04] = b"IVFC"
    put(out, 0xA04, 0x10000)
    put(out, 0xA4C, 7)
    put(out, 0xA80, 0x28)
    return out


def cia():
    head = bytearray(0x3000)
    put(head, 0, 0x2020)
    put(head, 16, 0xFC0)
    head[0x20] = 0x80
    put(head, 0x2040, 0x10004, 4, "big")
    data = 0x2180
    put(head, data + 0x4C, TEST_ID, 8, "big")
    put(head, data + 0x9E, 1, 2, "big")
    put(head, data + 0xC4 + 64 * 0x24 + 8, 0xC00, 8, "big")
    return head + partition()


def cartridge():
    head = bytearray(0x4000)
    head[0x100:0x104] = b"NCSD"
    put(head, 0x120, 32)
    put(head, 0x124, 6)
    return head + partition()


def write_cases(folder):
    short = partition()[:0x240]
    oversize = partition()
    put(oversize, 0x1B4, 0xFFFFFFFF)
    outside = cartridge()
    put(outside, 0x124, 1)
    for name, body in {
        "3ds": cartridge(),
        "cci": cartridge(),
        "cxi": partition(),
        "cia": cia(),
        "short": short,
        "oversize": oversize,
        "outside": outside,
        "invalid": b"x",
    }.items():
        with (folder / f"probe.{name}").open("xb") as file:
            file.write(body)


if __name__ == "__main__":
    import sys

    write_cases(Path(sys.argv[1]))
