#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline tests with in-memory synthetic headers."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import validate  # noqa: E402
from fixture import TEST_ID, cia, partition, put  # noqa: E402
from validate import InputError, check_game  # noqa: E402


class Headers(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "Spiel mit Umlaut ä.3ds"

    def read(self, buf):
        self.path.write_bytes(buf)
        # Test only the layout with a private test ID.
        with patch.object(validate, "TITLE", TEST_ID):
            return check_game(self.path)

    def test_title_guard(self):
        self.path.write_bytes(partition())
        with self.assertRaisesRegex(InputError, "Ultrasonne"):
            check_game(self.path)
        self.assertEqual(self.path.read_bytes(), partition())

    def test_ncch(self):
        self.assertEqual(self.read(partition()), ".cxi")

    def test_cartridge(self):
        buf = bytearray(0x4000)
        buf[0x100:0x104] = b"NCSD"
        put(buf, 0x120, 32)
        put(buf, 0x124, 6)
        self.assertEqual(self.read(buf + partition()), ".3ds")
        self.path = self.path.with_suffix(".cci")
        self.assertEqual(self.read(buf + partition()), ".cci")

    def test_cia(self):
        self.assertEqual(self.read(cia()), ".cia")

    def test_cia_update(self):
        buf = cia()
        put(buf, 0x2180 + 0x4C, 0x0004000E0FF3DE00, 8, "big")
        with self.assertRaisesRegex(InputError, "Update"):
            self.read(buf)

    def test_encrypted_cia(self):
        buf = cia()
        put(buf, 0x2180 + 0xC4 + 64 * 0x24 + 6, 1, 2, "big")
        with self.assertRaisesRegex(InputError, "verschlüsselt"):
            self.read(buf)

    def test_encrypted_ncch(self):
        buf = partition()
        buf[0x18F] = 0
        buf[0x18B] = 1
        with self.assertRaisesRegex(InputError, "verschlüsselt"):
            self.read(buf)

    def test_truncation(self):
        for buf in (partition(), cia()):
            for n in (0, 10, 511, 0x400, 0x800, len(buf) - 1):
                with self.assertRaises(InputError):
                    self.read(buf[:n])

    def test_bad_offset(self):
        buf = partition()
        put(buf, 0x1B0, 0xFFFF_FFFF)
        with self.assertRaises(InputError):
            self.read(buf)

    def test_no_romfs(self):
        buf = partition()
        buf[0xA00:0xA04] = b"\0" * 4
        with self.assertRaises(InputError):
            self.read(buf)

    def test_bad_directory(self):
        for offset, invalid in (
            (0xA04, 0),
            (0xA4C, 32),
            (0xA80, 8),
            (0xA8C, 2**30),
            (0xAA0, 2**30),
        ):
            with self.subTest(offset=offset):
                buf = partition()
                put(buf, offset, invalid)
                with self.assertRaises(InputError):
                    self.read(buf)

    def test_outside_resident_prefix(self):
        with patch.object(validate, "BOOT_WINDOW", 0xA81):
            with self.assertRaisesRegex(InputError, "Startfenster"):
                self.read(partition())

    def test_missing_partition(self):
        buf = bytearray(0x4000)
        buf[0x100:0x104] = b"NCSD"
        put(buf, 0x120, 32)
        with self.assertRaises(InputError):
            self.read(buf + partition())
