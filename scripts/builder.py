#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Private, network-free packaging inside the local, unprivileged container."""

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from validate import MAX_IMAGE, WRONG, InputError, check_game
from verify import APP, BASE, LLVM, check_elf, require, verify_app

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "build/kit"


def status(message):
    print(message, file=sys.stderr, flush=True)


def run(work, *args):
    env = {
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "HOME": str(work),
        "TMPDIR": str(work),
        "PATH": f"{LLVM}:/usr/bin:/bin",
        "AR": str(LLVM / "llvm-ar"),
        "CC": str(KIT / "sdk/bin/prospero-clang"),
        "LLVM_CONFIG": str(LLVM / "llvm-config"),
        "ALOLA_JOBS": str(min(4, os.cpu_count() or 2)),
    }
    # stdout is exclusively the result stream. The generated desktop project
    # is never launched. Only the arithmetic fixture is executed in test().
    with subprocess.Popen(
        args,
        cwd=work,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    ) as proc:
        for line in proc.stdout:
            # The upstream desktop launcher instructions do not apply on PS5.
            if line.startswith(("wrote the project for ", "then run target/")):
                continue
            status(line.rstrip())
        if proc.wait():
            raise subprocess.CalledProcessError(proc.returncode, args)


def recompile(work, source):
    out = work / "port"
    run(work, KIT / "bin/3dsrecomp", "port", source, out, "--name", "alola-local")
    archive = out / "code/librecomp.a"
    require(archive.is_file() and archive.stat().st_size > 8, "Missing compiled archive")
    return archive


def package(work, archive=None):
    target = work / "link"
    run(work, "/bin/bash", ROOT / "scripts/link.sh", target, *([archive] if archive else []))
    info = check_elf(target / "llvm-pie.elf", archive is not None)
    app = work / APP
    for name, path in {
        "sce_sys/icon0.png": ROOT / "assets/icon.png",
        "sce_sys/param.json": ROOT / "template/sce_sys/param.json",
        "sce_module/libc.prx": KIT / "lib/libc.prx",
        "eboot.bin": target / "eboot.bin",
    }.items():
        dst = app / name
        dst.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(path, dst)
    info["files"] = verify_app(app)
    return app, info


def test(work):
    sys.path.insert(0, str(ROOT / "tests"))
    from fixture import image

    status("1/3  Checking the diagnostic application.")
    demo = work / "diagnostic"
    demo.mkdir()
    _, plain = package(demo)
    status("2/3  Checking rejection of an unrelated title ID.")
    probe = work / "add.cxi"
    probe.write_bytes(image())
    try:
        check_game(probe)
    except InputError as error:
        require(str(error) == WRONG, "Unexpected error in ID check")
    else:
        raise RuntimeError("The mock program passed the game filter")
    status("3/3  Cross-compiling a three-instruction arithmetic fixture.")
    archive = recompile(work, probe)
    code = archive.parent
    exe = work / "arithmetic"
    run(
        work,
        LLVM / "clang",
        "-O2",
        "-ffp-contract=off",
        "-fno-math-errno",
        "-I",
        code,
        ROOT / "tests/guest.c",
        *sorted(code.glob("*.c")),
        "-o",
        exe,
        "-lm",
    )
    run(work, exe)
    _, info = package(work, archive)
    require(info["guest_functions"] == 1, "The fixture must have one function")
    require(info["files"]["eboot.bin"] != plain["files"]["eboot.bin"], "Missing guest")
    status("PASS   Diagnostic and compiled PS5 applications verified offline.")


def receive(source):
    digest = hashlib.sha256()
    size = 0
    with source.open("xb") as out:
        for chunk in iter(lambda: sys.stdin.buffer.read(2 << 20), b""):
            size += len(chunk)
            require(size <= MAX_IMAGE, "Input exceeds the size limit")
            digest.update(chunk)
            out.write(chunk)
    require(check_game(source) == source.suffix, "Input type does not match the header")
    return digest.hexdigest()


def emit(app, info):
    # The source image and any user profile stay out of this stream.
    receipt = json.dumps(info, sort_keys=True, indent=2).encode("ascii") + b"\n"
    with tarfile.open(fileobj=sys.stdout.buffer, mode="w|", format=tarfile.USTAR_FORMAT) as tar:
        item = tarfile.TarInfo("receipt.json")
        item.size = len(receipt)
        tar.addfile(item, io.BytesIO(receipt))
        for name in sorted(BASE):
            tar.add(app / name, arcname=name, recursive=False)


def main(args):
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="alola-") as directory:
        work = Path(directory)
        if args == ["test"]:
            test(work)
            return
        if args == ["demo"]:
            app, info = package(work)
        elif len(args) == 2 and args[0] == "build" and args[1] in (".3ds", ".cci", ".cxi", ".cia"):
            source = work / ("game" + args[1])
            status("Validating private input in the offline container.")
            fingerprint = receive(source)
            app, info = package(work, recompile(work, source))
            info["image_sha256"] = fingerprint
        else:
            raise ValueError("Use the alola launcher on the host")
        emit(app, info)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        status(f"Build failed: {error}")
        sys.exit(1)
