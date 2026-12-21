#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Review the Git index or a clean source extraction without accessing a remote."""

import hashlib
import io
import json
import re
import struct
import subprocess
import sys
import tarfile
import zlib
from pathlib import PurePosixPath

from transport import ROOT, context
from verify import require

PNG = {
    "assets/icon.png": (512, 512, 2),
    "assets/loading.png": (1280, 720, 2),
    "assets/menu.png": (1024, 1336, 6),
    "assets/start.png": (1280, 720, 2),
    "assets/test.png": (1280, 720, 2),
    "docs/pause.png": (900, 878, 2),
}
PRIVATE = re.compile(
    r"(?i)(?:/(?:Users|home)/[\w.-]+/|[A-Z]:[\\/]Users[\\/][^\\/\s]+[\\/]|"
    r"\b(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b|"
    r"\b(?:gh[pousr]_[A-Za-z0-9]{28,}|github_pat_[A-Za-z0-9_]{40,}|AKIA[A-Z0-9]{16})|"
    r"-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----|"
    r"(?<![\w+])(?:ssh|ftp|https?)://[^/\s@]+:[^/\s@]+@)"
)
SAFE_TYPES = {
    ".py",
    ".md",
    ".rs",
    ".sh",
    ".json",
    ".toml",
    ".c",
    ".cjs",
    ".svg",
    ".lock",
    ".txt",
    ".patch",
    ".png",
}
PLAIN = {"alola", "LICENSE", "Dockerfile", ".dockerignore", ".gitignore", ".gitattributes"}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def inventory():
    if (ROOT / ".git").exists():
        # Check the bytes that would actually be committed, including ignored
        # files someone may have forced into the index.
        for record in git("ls-files", "-s", "-z").split(b"\0"):
            if not record:
                continue
            meta, name = record.split(b"\t", 1)
            mode, oid, stage = meta.decode().split()
            path = name.decode("utf-8")
            require(stage == "0" and mode in {"100644", "100755"}, f"Invalid Git entry: {path}")
            if path == "alola" or path.endswith(".sh"):
                require(mode == "100755", f"Missing executable mode: {path}")
            yield path, oid
    else:
        for path in ROOT.rglob("*"):
            if path.is_file() or path.is_symlink():
                yield path.relative_to(ROOT).as_posix(), None


def check_png(name, data):
    require(data.startswith(b"\x89PNG\r\n\x1a\n"), f"Invalid PNG: {name}")
    offset = 8
    types = []
    while offset < len(data):
        size, kind = struct.unpack_from(">I4s", data, offset)
        end = offset + 8 + size
        require(end + 4 <= len(data), f"Truncated image: {name}")
        expected = struct.unpack_from(">I", data, end)[0]
        require(zlib.crc32(data[offset + 4 : end]) == expected, f"Corrupt PNG chunk: {name}")
        types.append(kind)
        offset = end + 4
    require(
        len(types) >= 3
        and types[0] == b"IHDR"
        and types[-1] == b"IEND"
        and set(types[1:-1]) == {b"IDAT"},
        f"Unexpected metadata in {name}",
    )
    width, height, bits, color = struct.unpack_from(">IIBB", data, 16)
    require(bits == 8 and (width, height, color) == PNG[name], f"Image mismatch: {name}")


def check_links(relative, body, names):
    targets = re.findall(r"\]\(([^)]+)\)", body)
    targets.extend(re.findall(r'(?:src|href)="([^"]+)"', body))
    for target in targets:
        link = target.split("#", 1)[0]
        if not link or link.startswith("https://"):
            continue
        path = (ROOT / relative).parent / link
        require(
            path.resolve().relative_to(ROOT).as_posix() in names,
            f"Broken local link in {relative}: {link}",
        )


def check_text(name, data, names):
    require(b"\x00" not in data and b"\r" not in data, f"Expected LF text in {name}")
    body = data.decode("utf-8")
    require(not PRIVATE.search(body), f"Possible private value in {name}. Review it locally.")
    if name.endswith(".md"):
        check_links(name, body, names)
    elif name.endswith(".json"):
        json.loads(body)
    elif name.endswith(".svg"):
        require(
            not re.search(r"(?i)<(?:script|image|foreignObject)|\son\w+=|href=|<!DOCTYPE", body),
            f"Unexpected active or external SVG content: {name}",
        )


def main():
    allow = (ROOT / "release-files.txt").read_text(encoding="utf-8").splitlines()
    require(allow == sorted(set(allow)), "The release list must be sorted and unique")
    names = set(allow)
    files = dict(inventory())
    require(
        names == set(files),
        f"Review release-files.txt or staged files: {sorted(names ^ set(files))}",
    )
    require(set(PNG) <= names and PLAIN <= names, "Missing public assets or launcher")
    for name in allow:
        relative = PurePosixPath(name)
        path = ROOT / relative
        require(
            not relative.is_absolute()
            and ".." not in relative.parts
            and path.resolve() == path
            and path.is_file(),
            f"Not a regular source file: {name}",
        )
        require(name in PLAIN or relative.suffix in SAFE_TYPES, f"Unexpected file type: {name}")
        require(0 < path.stat().st_size <= 2**21, f"Unexpected size: {name}")
        data = path.read_bytes()
        if files[name] is not None:
            require(data == git("cat-file", "blob", files[name]), f"Unstaged changes: {name}")
        if relative.suffix == ".png":
            require(name in PNG, f"Unreviewed image: {name}")
            check_png(name, data)
        else:
            check_text(name, data, names)

    deps = json.loads((ROOT / "dependencies.json").read_bytes())
    for name, info in deps.items():
        require(
            info["url"].startswith("https://") and re.fullmatch("[0-9a-f]{64}", info["sha256"]),
            f"Missing source URL or digest: {name}",
        )
    public = context()
    with tarfile.open(fileobj=io.BytesIO(public)) as bundle:
        inputs = set(bundle.getnames())
    require(inputs <= names, "Unreviewed build context entry")
    print(f"PASS   {len(names)} reviewed paths, {len(PNG)} UI images, {len(inputs)} build inputs")
    print(f"Public context SHA-256  {hashlib.sha256(public).hexdigest()}")


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        ValueError,
        RuntimeError,
        struct.error,
        subprocess.CalledProcessError,
    ) as error:
        print(f"Source review failed: {error}", file=sys.stderr)
        sys.exit(1)
