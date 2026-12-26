#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Fetch the pinned crate and stage an offline Rust build for OBS."""
import argparse
import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

from kernel import HERE, archive

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("out", type=Path)
target = parser.parse_args().out.resolve() / "lv2-bankstown"
shutil.copytree(HERE / "lv2-bankstown", target, dirs_exist_ok=True)
crate = target / "bankstown-lv2-1.1.0.crate"
if not crate.exists():
    subprocess.run(["curl", "-fsSL", f"https://static.crates.io/crates/bankstown-lv2/{crate.name}",
                    "-o", crate], check=True)
if hashlib.sha256(crate.read_bytes()).hexdigest() != "8bd5868331745ff6c8755476cc5da39c6266cd6a1936aaf4ac61a74516b099ad":
    parser.error("Bankstown crate checksum mismatch")
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["tar", "xf", crate], cwd=tmp, check=True)
    src = Path(tmp) / crate.stem
    shutil.copyfile(target / "Cargo.lock", src / "Cargo.lock")
    config = subprocess.check_output(["cargo", "vendor", "--locked", "--versioned-dirs", "vendor"], cwd=src)
    files = {str(p.relative_to(src)): p.read_bytes() for p in (src / "vendor").rglob("*") if p.is_file()}
    files[".cargo/config.toml"] = config
    archive(target / "vendor.tar.bz2", files)
