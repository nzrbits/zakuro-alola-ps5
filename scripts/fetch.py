#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Fetch the pinned public build inputs. Never accepts game data or credentials."""

import argparse
import hashlib
import json
import shutil
import subprocess
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEPS = json.loads((ROOT / "dependencies.json").read_text())
BUILD = ROOT / "build"
SOURCES = BUILD / "source"
CACHE = BUILD / "archives"


def download(name):
    info = DEPS[name]
    cache = CACHE / name
    # Always verify cache hits too. Only a matching blob is promoted.
    if not cache.is_file() or digest(cache) != info["sha256"]:
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            stage = Path(tmp) / "download"
            subprocess.run(
                [
                    "curl",
                    "-q",
                    "--fail",
                    "--location",
                    "--proto",
                    "=https",
                    "--silent",
                    "--show-error",
                    "--retry",
                    "4",
                    "--connect-timeout",
                    "25",
                    "--max-time",
                    "1200",
                    "--output",
                    stage,
                    info["url"],
                ],
                check=True,
            )
            if digest(stage) != info["sha256"]:
                raise RuntimeError(f"Unexpected SHA-256 for {name}. Check the upstream revision.")
            stage.replace(cache)
    print(f"Verified {name}", flush=True)
    return cache


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def unpack(name, dest):
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(f"Refusing to overwrite {dest}. Use a fresh build directory.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        with tarfile.open(CACHE / name, "r:gz") as archive:
            archive.extractall(tmp, filter="data")
        children = list(Path(tmp).iterdir())
        expected = DEPS[name]["url"].split("/")[-1]
        if (
            len(children) != 1
            or children[0].is_symlink()
            or not children[0].is_dir()
            or not children[0].name.endswith("-" + expected)
        ):
            raise ValueError(f"Unexpected archive root in {name}")
        children[0].rename(dest)


def prepare(component):
    CACHE.mkdir(parents=True, exist_ok=True)
    names = (
        ["vulkan", "sdk", "mesa", "sdk-release", "zlib-host", "zlib-target", "zlib-wrap"]
        if component == "driver"
        else ["zakuro", "recompiler"]
    )
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(download, names))
    if component == "driver":
        vk = SOURCES / "vulkan"
        unpack("vulkan", vk)
        unpack("sdk", SOURCES / "sdk")
        mesa = vk / ".deps/work/radv-src"
        unpack("mesa", mesa)
        (mesa / ".revision").write_text(DEPS["mesa"]["url"].split("/")[-1] + "\n")
        native = vk / ".deps/native"
        packages = mesa / "subprojects/packagecache"
        for name, target in [
            ("sdk-release", native / "ps5-payload-sdk.zip"),
            ("zlib-host", native / "zlib/zlib-1.3.2.tar.gz"),
            ("zlib-target", packages / "zlib-1.3.1.tar.gz"),
            ("zlib-wrap", packages / "zlib_1.3.1-1_patch.zip"),
        ]:
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(CACHE / name, target)
    else:
        for name in names:
            unpack(name, SOURCES / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component", choices=("driver", "core"))
    prepare(parser.parse_args().component)
