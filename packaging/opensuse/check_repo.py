#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Smoke-test a published T2 repository without installing packages."""
import gzip
import hashlib
import io
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from kernel import drivers

URL = "https://download.opensuse.org/repositories/home:/zruoyou:/T2/openSUSE_Tumbleweed/"


def get(path):
    return subprocess.check_output(["curl", "-fsSL", "--max-time", "90", "--retry", "2", URL + path])


def metadata(index, kind):
    entry = index.find(f"{{*}}data[@type='{kind}']")
    path = entry.find("{*}location").get("href")
    checksum = entry.find("{*}checksum")
    raw = get(path)
    if hashlib.new(checksum.get("type"), raw).hexdigest() != checksum.text:
        raise SystemExit(f"Repository changed during check or bad checksum for {path}")
    return io.BytesIO(gzip.decompress(raw))


def check():
    index = ET.fromstring(get("repodata/repomd.xml"))
    packages = {}
    for package in ET.parse(metadata(index, "primary")).getroot():
        name = package.findtext("{*}name")
        arch = package.findtext("{*}arch")
        if arch in ("noarch", "x86_64"):
            packages[name] = package
            print(package.find("{*}location").get("href"), package.find("{*}size").get("package"), "bytes")

    required = {"kernel-t2", "kernel-source-t2", "kernel-t2-devel", "kernel-devel-t2",
                "t2-support", "t2-alsa-ucm", "t2-dsp", "lv2-bankstown"}
    missing = required - packages.keys()
    if missing:
        raise SystemExit(f"Not yet published: {sorted(missing)}")
    kernel = packages["kernel-t2"]
    if kernel.findtext("{*}arch") != "x86_64":
        raise SystemExit("Unexpected kernel architecture")
    pkgid = kernel.findtext("{*}checksum")
    required_modules = set(drivers()[1]) | {"i915", "nvme", "hci_bcm4377", "brcmfmac", "thunderbolt",
                                           "v4l2-mem2mem", "usbhid", "sbshc"}
    for _, package in ET.iterparse(metadata(index, "filelists")):
        if package.get("pkgid") != pkgid:
            continue
        modules = {Path(f.text).name.split(".ko")[0] for f in package.findall("{*}file")
                   if "/kernel/" in f.text and ".ko" in f.text}
        if required_modules - modules:
            raise SystemExit(f"Missing modules: {sorted(required_modules - modules)}")
        print(f"Found all {len(required_modules)} required modules in the published kernel.")
        return
    raise SystemExit("No matching kernel file list")


if __name__ == "__main__":
    check()
