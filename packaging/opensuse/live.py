#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Stage only public KIWI sources in the Live OBS checkout."""
import argparse
import shutil
from pathlib import Path

from kernel import HERE, archive

LIVE = HERE / "live"
PACKAGE = "t2-kde-live"


def stage(out):
    target = out / PACKAGE
    target.mkdir(parents=True, exist_ok=True)
    for name in ("COPYING", "_constraints", "config.sh", "live-menu.sh", PACKAGE + ".kiwi"):
        shutil.copyfile(LIVE / PACKAGE / name, target / name)
    # Never archive the working tree or a private firmware export.
    archive(target / "t2-live.tar.bz2", {
        "usr/bin/t2-live-check": (LIVE / "t2-live-check").read_bytes(),
        "usr/bin/t2-boot-report": (LIVE / "t2-boot-report").read_bytes(),
        "usr/lib/systemd/system/t2-boot-report.service": (LIVE / "t2-boot-report.service").read_bytes(),
        "usr/share/t2-live/copy-to-ram.sh": (LIVE / "copy-to-ram.sh").read_bytes(),
        "etc/NetworkManager/conf.d/10-t2-services.conf": (
            HERE.parents[1] / "t2-services/shared/integration/NetworkManager/10-t2-services.conf"
        ).read_bytes(),
        "usr/bin/t2-live-firmware": (LIVE / "t2-live-firmware").read_bytes(),
        "usr/lib/systemd/system/t2-live-audio.service": (LIVE / "t2-live-audio.service").read_bytes(),
        "usr/share/t2-live/README.txt": (LIVE / "README.txt").read_bytes(),
        "usr/share/licenses/t2-live/COPYING": (LIVE / PACKAGE / "COPYING").read_bytes(),
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    stage(parser.parse_args().out)
