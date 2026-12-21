# SPDX-License-Identifier: GPL-3.0-or-later
"""Negative tests for the source-release boundary, using only invented fixtures."""

import struct
import sys
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from release_check import check_png, check_text  # noqa: E402


class PublicSources(unittest.TestCase):
    def test_ui_images_reject_damage(self):
        path = "assets/icon.png"
        data = bytearray((ROOT / path).read_bytes())
        check_png(path, data)
        data[len(data) // 2] ^= 1
        with self.assertRaisesRegex(RuntimeError, "Corrupt PNG"):
            check_png(path, data)

    def test_ui_images_reject_extra_chunks(self):
        path = "assets/icon.png"
        data = (ROOT / path).read_bytes()
        body = b"tEXt" + b"Comment\0synthetic"
        chunk = struct.pack(">I", len(body) - 4) + body + struct.pack(">I", zlib.crc32(body))
        with self.assertRaisesRegex(RuntimeError, "metadata"):
            check_png(path, data[:-12] + chunk + data[-12:])

    def test_private_examples_are_blocked(self):
        for text in [
            "/".join(("", "Users", "fictional-example", "file")),
            ".".join(("192", "168", "123", "255")),
            "-----BEGIN " + "PRIVATE KEY-----",
        ]:
            with self.assertRaisesRegex(RuntimeError, "private value"):
                check_text("note.md", text.encode(), set())

    def test_bad_documentation_links(self):
        with self.assertRaisesRegex(RuntimeError, "Broken local link"):
            check_text("README.md", b"[example](missing.md)", set())

    def test_active_svg_is_blocked(self):
        with self.assertRaisesRegex(RuntimeError, "SVG"):
            check_text("test.svg", b"<svg><script/></svg>", set())

    def test_binary_masquerading_as_source(self):
        with self.assertRaisesRegex(RuntimeError, "text"):
            check_text("name.rs", bytes(64), set())
