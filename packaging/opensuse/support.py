#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Stage redistributable support package sources only."""
import argparse
import shutil
from pathlib import Path

from kernel import HERE, ROOT, archive, tracked_files


def stage(name, out, patterns):
    target = out / name
    target.mkdir(parents=True, exist_ok=True)
    for path in (HERE / name).iterdir():
        if path.suffix in (".spec", ".changes", ".conf"):
            shutil.copyfile(path, target / path.name)
    version = next(line.split()[1] for line in (target / f"{name}.spec").read_text().splitlines()
                   if line.startswith("Version:"))
    source = f"{name}-{version}"
    files = {}
    for pattern in ["LICENSE", "LICENSING.md", "LICENSES/GPL-3.0-or-later.txt", "AUTHORS", *patterns]:
        matches = [p for p in ROOT.glob(pattern) if p in tracked_files()]
        if not matches:
            raise ValueError(f"Missing package source: {pattern}")
        for path in matches:
            files[f"{source}/{path.relative_to(ROOT)}"] = path.read_bytes()
    archive(target / f"{source}.tar.bz2", files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    stage("t2-support", args.out, [
        "auto-installer/runtime/install-bt-firmware.sh",
        "auto-installer/runtime/install-wifi-firmware.sh",
        "scripts/tests/bt-firmware.sh", "scripts/tests/wifi-firmware.sh",
        "modules/apple-t2-alsa-ucm-conf/ucm2/**/*.conf",
    ])
    stage("t2-dsp", args.out, [
        "dsp/Makefile", "dsp/README.md", "dsp/config/models.json",
        "dsp/tools/build.py", "dsp/tests/test_packaging.py",
        "dsp/integration/libexec/package-actions", "dsp/integration/wireplumber/*.lua",
        "dsp/profiles/*/*.json", "dsp/profiles/*/*.wav", "dsp/profiles/*/README.md",
        "packaging/lifecycle/kait2en-lifecycle.py", "packaging/lifecycle/test_lifecycle.py",
    ])
