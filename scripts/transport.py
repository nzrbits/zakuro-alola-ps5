# SPDX-License-Identifier: GPL-3.0-or-later
"""Strict public build context, local Docker endpoint and result stream."""

import hashlib
import io
import json
import re
import shutil
import subprocess
import tarfile
from pathlib import Path

from verify import BASE, require, verify_app

ROOT = Path(__file__).resolve().parents[1]
IMAGE = "zakuro-alola:0.4.0"
LABEL = "org.zakuro-alola.context"
RESULT_LIMITS = {
    "eboot.bin": 1024**3,
    "sce_sys/icon0.png": 1024**2,
    "sce_sys/param.json": 65536,
    "sce_module/libc.prx": 16 * 1024**2,
    "receipt.json": 65536,
}


def docker_local():
    if not shutil.which("docker"):
        raise RuntimeError("Docker CLI not found. Start a local Linux Docker engine first.")
    endpoint = subprocess.check_output(
        ["docker", "context", "inspect", "--format", '{{(index .Endpoints "docker").Host}}'],
        text=True,
    ).strip()
    require(
        endpoint.startswith("unix:///") and "\n" not in endpoint,
        "This launcher needs a local Docker Unix socket. Remote engines are refused.",
    )


def context(root=ROOT):
    # Never tar the working directory. Source ZIPs and git clones produce the
    # same bytes regardless of timestamps, umask, owners and directory names.
    rules = (root / ".dockerignore").read_text(encoding="utf-8").splitlines()
    rules = [line for line in rules if line and not line.startswith("#")]
    require(rules and rules[0] == "**", "Missing default-deny build context")
    entries = {}
    for rule in rules[1:]:
        require(re.fullmatch(r"![A-Za-z0-9._/-]+", rule), "Expected an exact public file name")
        name = rule[1:]
        path = root / name
        require(
            not name.startswith("/")
            and name not in entries
            and ".." not in name
            and path.resolve() == path
            and path.is_file()
            and path.stat().st_size <= 2**21,
            f"Invalid or missing build input: {name}",
        )
        require(
            name == "Dockerfile"
            or name == ".dockerignore"
            or path.suffix in {".sh", ".py", ".rs", ".c", ".png", ".lock", ".patch", ".json"},
            f"Refusing unexpected build file type: {name}",
        )
        data = path.read_bytes()
        if path.suffix == ".png":
            require(data.startswith(b"\x89PNG\r\n\x1a\n"), "Bad UI image")
        else:
            require(b"\x00" not in data, f"Unexpected binary in {name}")
            data = data.decode("utf-8").replace("\r\n", "\n").encode()
        entries[name] = data
    require("Dockerfile" in entries and ".dockerignore" in entries, "Incomplete build context")
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name, data in sorted(entries.items()):
            item = tarfile.TarInfo(name)
            item.size, item.mode = len(data), 0o644
            archive.addfile(item, io.BytesIO(data))
    return buffer.getvalue()


def prepare():
    data = context()
    digest = hashlib.sha256(data).hexdigest()
    subprocess.run(
        ["docker", "build", "--label", f"{LABEL}={digest}", "--tag", IMAGE, "-"],
        input=data,
        check=True,
    )


def image_id():
    cfg = subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True, text=True)
    require(not cfg.returncode, "Build environment missing. Run ./alola prepare first.")
    image = json.loads(cfg.stdout)[0]
    label = (image["Config"].get("Labels") or {}).get(LABEL)
    require(
        label == hashlib.sha256(context()).hexdigest(),
        "Sources or environment changed. Run ./alola prepare again.",
    )
    # Run the local image by ID, even if a different process retags it.
    identity = image["Id"]
    require(re.fullmatch(r"sha256:[a-f0-9]{64}", identity), "Invalid local image ID")
    return identity


def command(identity, *args):
    return [
        "docker",
        "run",
        "--rm",
        "--pull=never",
        "--network=none",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--log-driver=none",
        "--user=65532:65532",
        "-i",
        identity,
        *args,
    ]


def unpack(stream, app, suffix=None):
    """Read exactly four known files and a private receipt. No extractall."""
    remaining = set(RESULT_LIMITS)
    with tarfile.open(fileobj=stream, mode="r|") as archive:
        for member in archive:
            name = member.name
            require(
                name in remaining
                and member.type in (tarfile.REGTYPE, tarfile.AREGTYPE)
                and not member.issparse()
                and 0 < member.size <= RESULT_LIMITS[name],
                "Unexpected, repeated or oversized output from container",
            )
            remaining.remove(name)
            destination = (app.parent / name) if name == "receipt.json" else (app / name)
            destination.parent.mkdir(exist_ok=True, parents=True)
            with archive.extractfile(member) as src, destination.open("xb") as dst:
                shutil.copyfileobj(src, dst, 2**20)
            require(destination.stat().st_size == member.size, "Truncated result")
    require(not remaining, "Container did not return every required file")
    receipt = json.loads((app.parent / "receipt.json").read_bytes())
    require(
        isinstance(receipt, dict)
        and receipt.get("architecture") == "x86_64"
        and set(receipt.get("files", {})) == BASE
        and receipt["files"] == verify_app(app, suffix),
        "Package integrity check failed",
    )
    require((receipt.get("guest_functions", 0) > 0) == bool(suffix), "Wrong package mode")
    return receipt
