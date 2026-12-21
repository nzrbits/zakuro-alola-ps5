#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Use the shipping PS5 settings reader, resampler and audio FIFO with a synthetic clock.

This never starts an emulator or opens a title, log, save or audio device. The
optional argument names a settings file, always copied into a temporary folder.
"""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "build/source/zakuro/crates/zakuro-core/src"
PROFILE = dict(
    ecam_profile=1,
    vertex_cpu=1,
    layout=4,
    filter=0,
    integer=0,
    resolution=2,
    interpolate=0,
    texture_packs=0,
    romfs_mods=0,
    language=2,
    volume=10,
    buttons=1,
    invert_x=0,
    invert_y=0,
    show_fps=0,
)


def section(data, start, end):
    a = data.index(start)
    return data[a : data.index(end, a)]


def generate(work):
    ps5 = (CORE / "ps5.rs").read_text()
    c = (ROOT / "src/entry.c").read_text()
    fifo = (
        r"""
#include <assert.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <string.h>
"""
        + section(c, "enum { GRAIN =", "static void *audio_worker")
        + """
int zakuro_ps5_audio_start(void) { head = count_ = primed = 0; return 0; }
void zakuro_ps5_audio_stop(void) {}
unsigned quantum(void) { return GRAIN; }
unsigned capacity(void) { return QUEUE; }
unsigned consume(void) {
    _Alignas(64) struct stereo grain[GRAIN];
"""
        + section(c, "        memset(grain,", "        int result = sceAudioOutOutput")
        + """
    for (unsigned i = 0; i < take; ++i) {
        assert(grain[i].left == 1200 && grain[i].right == -1200);
    }
    return take;
}
"""
        + section(c, "void zakuro_ps5_audio_push(const", "void zakuro_ps5_audio_stop(void)")
    )
    (work / "fifo.c").write_text(fifo)
    checks = "".join(f'assert_eq!(app("{key}"), {val}, "{key}");\n' for key, val in PROFILE.items())
    rust = (
        r"""
#![allow(dead_code)]
use std::path::{Path, PathBuf};
fn report(message: &str) { panic!("{}", message); }
extern "C" {
    fn quantum() -> u32;
    fn consume() -> u32;
    fn capacity() -> u32;
"""
        + "\n".join(re.findall(r"^    fn zakuro_ps5_audio_.*?;$", ps5, re.M))
        + "\n}\n"
    )
    rust += section(ps5, "pub struct AppRow", "/// the app's Circle and Cross")
    rust += section(ps5, "struct Sound {", "/// a screen as the presenter")
    for src, name in [
        (CORE / "kernel/thread.rs", "CPU_CLOCK_HZ"),
        (CORE / "lib.rs", "CYCLES_PER_FRAME"),
        (CORE / "lib.rs", "CYCLES_PER_AUDIO_FRAME"),
    ]:
        rust += re.search(r"pub const " + name + r": u64 = [0-9_ *]+;", src.read_text())[0] + "\n"
    rust += (
        "fn check_profile() {\n" + checks + "}\n" + (ROOT / "tests/profile_audio.rs").read_text()
    )
    (work / "audio.rs").write_text(rust)


def run(settings=None):
    with tempfile.TemporaryDirectory(prefix="alola-sound-") as tmp:
        work = Path(tmp).resolve()
        original = (
            Path(settings).read_bytes()
            if settings
            else "".join(f"{k} = {v}\n" for k, v in PROFILE.items()).encode()
        )
        (work / "ps5-settings.txt").write_bytes(original)
        generate(work)
        for cmd in [
            ["clang", "-O2", "-std=c11", "-c", "fifo.c", "-o", "fifo.o"],
            ["rustc", "--edition=2021", "-O", "audio.rs", "-C", "link-arg=fifo.o", "-o", "audio"],
            [str(work / "audio")],
        ]:
            subprocess.run(cmd, check=True, cwd=work)
        assert (work / "ps5-settings.txt").read_bytes() == original


if __name__ == "__main__":
    os.umask(0o077)
    run(*sys.argv[1:])
