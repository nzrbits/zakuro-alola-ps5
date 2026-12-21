# SPDX-License-Identifier: GPL-3.0-or-later
"""Host-side validation and private, never-overwriting output folders."""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from contextlib import contextmanager, nullcontext
from datetime import datetime
from pathlib import Path

import transport
from transport import ROOT
from validate import TITLE, check_game
from verify import APP, digest, require

DEFAULT_OUTPUT = Path.home() / "Zakuro-Alola-builds"
SAVE_SIZE = 0x6CC00


def outside(path, what):
    raw = Path(path).expanduser()
    require(not raw.is_symlink(), f"{what} must not be a symlink")
    resolved = raw.resolve()
    require(not resolved.is_relative_to(ROOT), f"Keep {what} outside the source checkout")
    return resolved


def private_file(path, what):
    result = outside(path, what)
    require(result.is_file(), f"{what} must be a regular file")
    return result


def read_imports(save, cheats):
    data = {}
    if save:
        path = private_file(save, "save")
        require(path.stat().st_size == SAVE_SIZE, "Expected a 445440-byte in-game main save")
        payload = path.read_bytes()
        require(len(payload) == SAVE_SIZE and len(set(payload)) > 1, "Empty or incomplete save")
        data[f"user/savedata/{TITLE:016X}/main"] = payload
    if cheats:
        path = private_file(cheats, "cheat file")
        require(0 < path.stat().st_size <= 1024**2, "Expected a small Citra-format text file")
        payload = path.read_bytes()
        contents = payload.decode("utf-8-sig")
        require(
            "\0" not in contents
            and re.search(r"(?m)^\[[^\]\r\n]+\]", contents)
            and re.search(r"(?im)^[\da-f]{8} [\da-f]{8}\s*$", contents),
            "Expected a UTF-8 Citra-format file with a name and a code line",
        )
        data[f"cheats/{TITLE:016X}.txt"] = contents.encode("utf-8")
    return data


def write_imports(app, data):
    for name, payload in data.items():
        path = app / "zakuro-data" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as out:
            out.write(payload)
        require(path.read_bytes() == payload, "Could not verify local profile copy")


@contextmanager
def output_folder(destination, kind):
    parent = outside(destination, "output folder")
    for folder in (parent, *parent.parents):
        require(not (folder / ".git").exists(), "Choose a private output folder outside Git")
    parent.mkdir(parents=True, exist_ok=True)
    require(parent.is_dir(), "Output root must be a directory")
    prefix = f"{kind}-{datetime.now():%Y%m%d-%H%M%S}-"
    result = Path(tempfile.mkdtemp(prefix=prefix, dir=parent))
    try:
        yield result
    except BaseException:
        # Only the brand-new folder belongs to this invocation.
        shutil.rmtree(result)
        raise


def package(identity, folder, source=None, suffix=None):
    app = folder / APP
    app.mkdir()
    args = ["demo"]
    private = None
    if source is not None:
        private = app / ("game" + suffix)
        with source.open("rb") as src, private.open("xb") as dst:
            shutil.copyfileobj(src, dst, 2**20)
        require(check_game(private) == suffix, "Input changed while copying")
        args = ["build", suffix]
    cmd = transport.command(identity, *args)
    with private.open("rb") if private else nullcontext(subprocess.DEVNULL) as stream:
        with subprocess.Popen(cmd, stdin=stream, stdout=subprocess.PIPE) as proc:
            try:
                info = transport.unpack(proc.stdout, app, suffix)
                # Consume the final tar block before waiting for Docker to exit.
                require(not proc.stdout.read(10240).strip(b"\0"), "Trailing output")
                require(proc.wait() == 0, "Container did not finish successfully")
            except BaseException:
                if proc.poll() is None:
                    proc.terminate()
                raise
            finally:
                proc.stdout.close()
    if private:
        require(info.get("image_sha256") == digest(private), "Local and compiled inputs differ")
    return app, info


def execute(args):
    source, suffix, imports = None, None, {}
    if args.command in ("check", "build"):
        source = private_file(args.game, "game image")
        suffix = check_game(source)
        imports = read_imports(args.save, args.cheats)
        print(f"Base title {TITLE:016X} ({suffix}) passed structural checks.", flush=True)
        if args.command == "check":
            return
    transport.docker_local()
    if args.command == "prepare":
        transport.prepare()
        print("Prepared local tools. Run ./alola test or ./alola demo.")
        return
    identity = transport.image_id()
    if args.command == "test":
        subprocess.run(transport.command(identity, "test"), stdin=subprocess.DEVNULL, check=True)
        return
    with output_folder(args.output, args.command) as folder:
        app, info = package(identity, folder, source, suffix)
        write_imports(app, imports)
    if source:
        count = info["guest_functions"]
        print(f"Verified {count} compiled function{'s' if count != 1 else ''}.")
    else:
        print("Verified the standalone diagnostic.")
    print(
        f"Private local app folder\n{app}\nDo not publish this output. No console files were changed."
    )


def parser():
    command = argparse.ArgumentParser(prog="alola", description=__doc__)
    commands = command.add_subparsers(dest="command", required=True)
    commands.add_parser("prepare", help="build the public toolchain and run tests (online)")
    commands.add_parser("test", help="verify diagnostic + synthetic PS5 apps (offline)")
    for name, hint in (
        ("demo", "create the private diagnostic app without a game"),
        ("check", "validate your input headers without Docker or writes"),
        ("build", "compile your own readable base game in the local container"),
    ):
        sub = commands.add_parser(name, help=hint)
        if name != "demo":
            sub.add_argument("game", type=Path, help="already decrypted .3ds/.cci/.cxi/.cia")
            sub.add_argument("--save", type=Path, help="optional copy of the in-game main save")
            sub.add_argument("--cheats", type=Path, help="optional UTF-8 Citra-format text")
        if name != "check":
            sub.add_argument(
                "--output",
                type=Path,
                default=DEFAULT_OUTPUT,
                help="parent for a new private folder (default ~/Zakuro-Alola-builds)",
            )
    return command


def cli():
    os.umask(0o077)
    try:
        execute(parser().parse_args())
        return 0
    except KeyboardInterrupt:
        print("Cancelled.", file=sys.stderr)
        return 130
    except (
        OSError,
        ValueError,
        RuntimeError,
        tarfile.TarError,
        subprocess.CalledProcessError,
    ) as error:
        print(f"alola: {error}", file=sys.stderr)
        return 1
