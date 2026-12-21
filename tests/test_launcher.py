# SPDX-License-Identifier: GPL-3.0-or-later
"""Local-only boundary tests. No Docker engine, personal files or console."""

import io
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import launcher  # noqa: E402
import transport  # noqa: E402
from validate import TITLE  # noqa: E402
from verify import APP  # noqa: E402


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.parent = self.root / "private output"


class Profile(Sandbox):
    def test_empty_profile(self):
        self.assertEqual(launcher.read_imports(None, None), {})
        launcher.write_imports(self.parent, {})
        self.assertFalse(self.parent.exists())

    def test_copy_only_the_selected_files(self):
        save = self.root / "old main"
        save.write_bytes(bytes(range(256)) * 1740)
        code = self.root / "test.txt"
        code.write_bytes(b"\xef\xbb\xbf[Shape only]\n00000000 00000000\n")
        data = launcher.read_imports(save, code)
        launcher.write_imports(self.parent, data)
        base = self.parent / "zakuro-data"
        self.assertEqual(
            (base / f"user/savedata/{TITLE:016X}/main").read_bytes(), save.read_bytes()
        )
        self.assertEqual((base / f"cheats/{TITLE:016X}.txt").read_bytes(), code.read_bytes()[3:])
        self.assertFalse((base / "user/extdata").exists())
        with self.assertRaises(FileExistsError):
            launcher.write_imports(self.parent, data)

    def test_unrecognized_files(self):
        path = self.root / "broken"
        for payload in [b"", b"invalid", bytes(launcher.SAVE_SIZE)]:
            path.write_bytes(payload)
            with self.assertRaises(RuntimeError):
                launcher.read_imports(path, None)
            with self.assertRaises(RuntimeError):
                launcher.read_imports(None, path)

    def test_symlinks(self):
        path = self.root / "link"
        path.symlink_to(ROOT / "LICENSE")
        with self.assertRaisesRegex(RuntimeError, "symlink"):
            launcher.private_file(path, "input")

    def test_no_in_tree_inputs_or_outputs(self):
        with self.assertRaises(RuntimeError):
            launcher.private_file(ROOT / "LICENSE", "input")
        with self.assertRaises(RuntimeError), launcher.output_folder(ROOT, "test"):
            self.fail("Output inside checkout")
        (self.root / ".git").touch()
        with self.assertRaises(RuntimeError), launcher.output_folder(self.parent, "test"):
            self.fail("Output inside another repository")

    def test_new_directories_and_failure_cleanup(self):
        with launcher.output_folder(self.parent, "test") as first:
            (first / "marker").touch()
        with self.assertRaises(ValueError), launcher.output_folder(self.parent, "test") as second:
            self.assertNotEqual(first, second)
            raise ValueError("simulated failure")
        self.assertFalse(second.exists())
        self.assertTrue((first / "marker").exists())


class Transport(Sandbox):
    def test_no_workspace_mount(self):
        cmd = transport.command("local", "build", ".3ds")
        for flag in [
            "--network=none",
            "--cap-drop=ALL",
            "--log-driver=none",
            "--user=65532:65532",
            "--rm",
            "--pull=never",
        ]:
            self.assertIn(flag, cmd)
        self.assertFalse(any(flag.startswith(("--mount", "--volume", "-v")) for flag in cmd))

    def test_docker_endpoint(self):
        with patch("transport.shutil.which", return_value="docker"):
            for endpoint in ["ssh://example.invalid", "tcp://localhost", "unix:relative", ""]:
                with patch("transport.subprocess.check_output", return_value=endpoint):
                    with self.assertRaises(RuntimeError):
                        transport.docker_local()
            with patch("transport.subprocess.check_output", return_value="unix:///tmp/docker.sock"):
                transport.docker_local()

    def test_context_is_explicit(self):
        (self.root / "Dockerfile").write_bytes(b"FROM scratch\n")
        rules = self.root / ".dockerignore"
        rules.write_bytes(b"**\n!Dockerfile\n!.dockerignore\n")
        a = transport.context(self.root)
        (self.root / "main").touch()
        (self.root / "game.3ds").write_bytes(b"not a game")
        (self.root / "untracked.py").write_text("print(1)")
        self.assertEqual(transport.context(self.root), a)
        for extra in ("!../other", "!game.3ds", "!*.py", "!main", "!Dockerfile"):
            rules.write_text(f"**\n!Dockerfile\n!.dockerignore\n{extra}\n")
            with self.assertRaises(RuntimeError):
                transport.context(self.root)

    def test_context_rejects_replaced_source(self):
        (self.root / "Dockerfile").symlink_to(ROOT / "Dockerfile")
        (self.root / ".dockerignore").write_bytes(b"**\n!Dockerfile\n!.dockerignore\n")
        with self.assertRaises(RuntimeError):
            transport.context(self.root)

    def test_context_uses_neutral_metadata(self):
        with tarfile.open(fileobj=io.BytesIO(transport.context())) as archive:
            members = archive.getmembers()
        self.assertIn("src/entry.c", {item.name for item in members})
        for item in members:
            self.assertTrue(item.isfile())
            self.assertEqual((item.uid, item.gid, item.mtime), (0, 0, 0))
            self.assertEqual((item.uname, item.gname), ("", ""))
            self.assertNotIn(".git/", item.name)

    def rejected(self, *files):
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode="w") as archive:
            for name, kind in files:
                item = tarfile.TarInfo(name)
                item.size = 1
                item.type = kind
                archive.addfile(item, io.BytesIO(b"x"))
        stream.seek(0)
        with launcher.output_folder(self.parent, "test") as folder:
            with self.assertRaises(RuntimeError):
                transport.unpack(stream, folder / APP)

    def test_archive_rejects_unknown_incomplete_or_duplicate_members(self):
        one = ("eboot.bin", tarfile.REGTYPE)
        self.rejected(one)
        self.rejected(one, one)
        self.rejected(("../other", tarfile.REGTYPE))
        self.rejected(("/absolute", tarfile.REGTYPE))
        self.rejected(("sce_module/libc.prx", tarfile.SYMTYPE))
        self.rejected(("eboot.bin", tarfile.LNKTYPE))
        self.rejected(("game.3ds", tarfile.REGTYPE))
