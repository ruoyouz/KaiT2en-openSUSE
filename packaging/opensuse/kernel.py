#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Produce an unexpanded OBS link with a T2 flavor of the Factory kernel."""
import argparse
import hashlib
import io
import re
import subprocess
import tarfile
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REV = "ecdac300bcdf9b7996b5646f81cc14b6"  # openSUSE:Factory/kernel-source r877
MODULES = (
    "apple-t2-bridge", "t2smc", "t2bdrm", "t2touchbar", "hid_t2magicmouse",
    "t2_precision_trackpad", "t2_trackpad_actuator", "t2mfi_fastcharge",
    "t2gmux", "t2smp", "t2sbs", "linux-apfs-rw",
)


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f"Unexpected kernel source, check context for {before!r}")
    return text.replace(before, after)


@lru_cache(maxsize=1)
def tracked_files():
    # Stage the working tree versions of tracked sources. Ignore local build
    # outputs (including generated .mod.c files) and private hardware data.
    paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    return {ROOT / p for p in paths.decode().split("\0") if p}


def archive(path, files):
    with tarfile.open(path, "w:bz2") as out:
        for name, data in sorted(files.items()):
            member = tarfile.TarInfo(name)
            member.size = len(data)
            out.addfile(member, io.BytesIO(data))


def runtime():
    # Linux 7.3.10 added two i915 quirks. Adjust only the patch context
    # so the upstream series can still be applied to Fedora.
    for group in ("i915", "thunderbolt", "wireless"):
        directory = ROOT / "patches/runtime" / group
        seen = set()
        for name in (directory / "series").read_text().splitlines():
            if not name or name.startswith("#"):
                continue
            if name in seen or Path(name).name != name or not name.endswith(".patch"):
                raise ValueError(f"Invalid {group} series entry: {name}")
            seen.add(name)
            patch = (directory / name).read_text()
            if group == "i915" and name.startswith("0003-"):
                patch = replace_once(patch, "PSR2 support not currently available for this setup, applying disable PSR2 quirk",
                                     "Applying allow eDP joiner quirk")
                patch = replace_once(patch, " \tQUIRK_EDP_LIMIT_RATE_HBR2,\n \tQUIRK_DISABLE_EDP_PANEL_REPLAY,\n \tQUIRK_DISABLE_PSR2,",
                                     " \tQUIRK_DISABLE_PSR2,\n \tQUIRK_ENABLE_DPCD_BACKLIGHT,\n \tQUIRK_ALLOW_EDP_JOINER,")
            yield f"{group}-{name}", patch.encode()
        if not seen:
            raise ValueError(f"Empty {group} series")


def drivers():
    """Stage just the build inputs. Use Kbuild instead of standalone make targets."""
    files = {}
    expected = []
    for name in MODULES:
        src = ROOT / ("third-party" if name == "linux-apfs-rw" else "modules") / name
        conf = (src / "dkms.conf").read_text()
        modules = re.findall(r'^BUILT_MODULE_NAME\[\d+\]="([^"]+)"', conf, re.M)
        if not modules:
            raise ValueError(f"No module names in {src}/dkms.conf")
        expected.extend(modules)
        for path in sorted(src.rglob("*")):
            rel = path.relative_to(src)
            if path not in tracked_files() or path.suffix not in (".c", ".h"):
                continue
            if {"tests", "tools"}.intersection(rel.parts):
                continue
            files[f"{name}/{rel}"] = path.read_bytes()
        if name == "apple-t2-bridge":
            for path in src.rglob("Makefile"):
                if path.parent != src and path in tracked_files():
                    files[f"{name}/{path.relative_to(src)}"] = path.read_bytes()
            files[f"{name}/Kbuild"] = (HERE / "bridge.Kbuild").read_bytes()
            for path in src.rglob("Kconfig"):
                if path in tracked_files():
                    files[f"{name}/{path.relative_to(src)}"] = path.read_bytes()
            for component in ("t2-ave", "t2-sidecar"):
                subdir = ROOT / "t2-services/t2-ave/kernel" / component
                for path in set(subdir.glob("*.[ch]")) & tracked_files():
                    files[f"{name}/{component}/{path.name}"] = path.read_bytes()
                files[f"{name}/{component}/Kconfig"] = (subdir / "Kconfig").read_bytes()
                source = (subdir / "Makefile").read_text()
                make = source.split("\n\n")[0]
                objects = next(line for line in source.splitlines()
                               if line.startswith(component + "-objs"))
                files[f"{name}/{component}/Makefile"] = f"{make}\n{objects}\n".encode()
        elif name == "linux-apfs-rw":
            version = re.search(r'^PACKAGE_VERSION="([^"]+)"', conf, re.M)[1]
            files[f"{name}/version.h"] = f'#define GIT_COMMIT "{version}"\n'.encode()
            make = (src / "Makefile").read_text()
            files[f"{name}/Makefile"] = make[make.index("obj-m"):make.index("# If you want")].encode()
        else:
            lines = (src / "Makefile").read_text().splitlines()
            files[f"{name}/Makefile"] = "".join(line + "\n" for line in lines
                                                 if line.startswith(("obj-m ", "ccflags-y "))).encode()
    files["Makefile"] = "".join(f"obj-y += {name}/\n" for name in MODULES).encode()
    patch = [b"""Subject: Build the T2 Mac modules with the kernel
Based on KAIT2EN (https://github.com/kaiT2en/KaiT2en-Fedora).

--- a/drivers/Kconfig
+++ b/drivers/Kconfig
@@ -1,6 +1,12 @@
 # SPDX-License-Identifier: GPL-2.0
 menu "Device Drivers"
 
+source "drivers/t2/apple-t2-bridge/drivers/platform/x86/apple/Kconfig"
+source "drivers/t2/apple-t2-bridge/drivers/usb/host/Kconfig"
+source "drivers/t2/apple-t2-bridge/sound/pci/apple-t2/Kconfig"
+source "drivers/t2/apple-t2-bridge/t2-ave/Kconfig"
+source "drivers/t2/apple-t2-bridge/t2-sidecar/Kconfig"
+
 # Keep I/O buses first
 
 source "drivers/amba/Kconfig"
--- a/drivers/Makefile
+++ b/drivers/Makefile
@@ -1,4 +1,5 @@
 # SPDX-License-Identifier: GPL-2.0
+obj-y += t2/
 #
 # Makefile for the Linux kernel device drivers.
 #
"""]
    for name, data in sorted(files.items()):
        lines = data.rstrip(b"\n").split(b"\n")
        patch.append(f"--- /dev/null\n+++ b/drivers/t2/{name}\n@@ -0,0 +1,{len(lines)} @@\n".encode())
        patch.extend(b"+" + line + b"\n" for line in lines)
    return b"".join(patch), expected


def generate(base, out):
    out.mkdir(parents=True, exist_ok=True)
    (out / "_link").write_text(f'<link project="openSUSE:Factory" package="kernel-source" rev="{REV}"/>\n')
    (out / "_multibuild").write_text("<multibuild><package>kernel-t2</package></multibuild>\n")
    (out / "_constraints").write_bytes((HERE / "constraints.xml").read_bytes())
    (out / "config.conf").write_text("+x86_64  x86_64/t2\n")
    with tarfile.open(base / "config.tar.bz2") as tar:
        config = tar.extractfile("config/x86_64/default").read().decode()
    for required in (
        "X86_64=y", "CPU_SUP_INTEL=y", "INTEL_IOMMU=y", "USB_HID=m", "ACPI_SBS=m",
        "BLK_DEV_NVME=m", "DRM_I915=m", "USB4=m", "BT_HCIBCM4377=m", "BRCMFMAC_PCIE=y",
        "BRCMFMAC=m", "SND_PCM=m", "VIDEO_DEV=m", "KALLSYMS=y",
        "MEDIA_SUPPORT=m", "VIDEOBUF2_CORE=m", "VIDEOBUF2_VMALLOC=m",
    ):
        if f"CONFIG_{required}\n" not in config:
            raise ValueError(f"Review T2 kernel prerequisite CONFIG_{required}")
    config = replace_once(config, 'CONFIG_LOCALVERSION="-default"', 'CONFIG_LOCALVERSION="-t2"')
    config = replace_once(config, "# CONFIG_CMDLINE_BOOL is not set", (HERE / "cmdline.config").read_text().strip())
    config += "\n" + (HERE / "bridge.config").read_text()
    archive(out / "config.tar.bz2", {"config/x86_64/t2": config.encode()})

    driver_patch, expected = drivers()
    patches = dict(runtime())
    patches["drivers-t2.patch"] = driver_patch
    patches["series"] = ("\n".join(patches) + "\n").encode()
    archive(out / "patches.addon.tar.bz2", {"patches.addon/" + k: v for k, v in patches.items()})
    for original, package in (("kernel-source", "kernel-source-t2"), ("kernel-default", "kernel-t2")):
        spec = (base / (original + ".spec")).read_text()
        spec = replace_once(spec, "Name:           " + original + "\n", "Name:           " + package + "\n")
        spec = replace_once(spec, "%define variant %{nil}", "%define variant -t2")
        spec = spec.replace("# spec file for package " + original, "# spec file for package " + package)
        if package == "kernel-t2":
            spec = re.sub(r"^ExclusiveArch:.*$", "ExclusiveArch:  x86_64", spec, flags=re.M)
            spec = replace_once(spec, "%define build_flavor default", "%define build_flavor t2")
            spec = replace_once(spec, "Summary:        The Standard Kernel\n",
                                "Summary:        Kernel for Intel Macs with Apple T2\nRequires(post): t2-support\nRequires:       t2-support\n")
            spec = spec.replace("The standard kernel for both uniprocessor and multiprocessor systems.",
                                "Tumbleweed kernel with T2 Mac drivers and runtime fixes based on KAIT2EN.")
            check = "for module in " + " ".join(expected) + "; do\n" \
                    '    find drivers/t2 -name "$module.ko" -print -quit | grep -q . || exit 1\ndone\n'
            # Fail before the full build if a hidden media dependency was lost.
            spec = replace_once(spec, "make all $MAKE_ARGS",
                                "grep -qx CONFIG_V4L2_MEM2MEM_DEV=m .config\n"
                                "make drivers/t2/ drivers/media/v4l2-core/ $MAKE_ARGS\n"
                                "test -s drivers/media/v4l2-core/v4l2-mem2mem.o\n"
                                "make all $MAKE_ARGS")
            spec = replace_once(spec, "\n%install\n", "\n" + check + "\n%install\n")
        (out / (package + ".spec")).write_text(spec)
        (out / (package + ".changes")).write_bytes((HERE / "kernel.changes").read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="Cache for the pinned OBS inputs")
    parser.add_argument("out", type=Path, help="Unexpanded kernel-source-t2 working copy")
    args = parser.parse_args()
    args.base.mkdir(parents=True, exist_ok=True)
    inputs = {
        "kernel-source.spec": "b1944f42dee792dffa511a5b18b4a31c331ce0ee3e3e800b697658b0c00d20a1",
        "kernel-default.spec": "639deb531527e14860d18bd261f0112ee4ac5526d616901fee72c3fcf198cf8f",
        "config.tar.bz2": "68e2672dc93e311dc09ddbfda7528ccebbc384247bc7282ea26265da973bccba",
    }
    for filename, digest in inputs.items():
        path = args.base / filename
        if not path.exists():
            url = f"/source/openSUSE:Factory/kernel-source/{filename}?rev={REV}"
            path.write_bytes(subprocess.check_output(["osc", "api", url]))
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            parser.error(f"Wrong Factory input: {path}. Use an empty cache or update the pin.")
    generate(args.base, args.out)
