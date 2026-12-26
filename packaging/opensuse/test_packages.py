# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline checks for generated sources, including the stock-kernel fallback."""
import subprocess
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import kernel


class Packaging(unittest.TestCase):
    def test_target(self):
        project = ET.parse(kernel.HERE / "project.xml")
        self.assertEqual([a.text for a in project.findall("repository/arch")], ["x86_64"])
        self.assertEqual(project.find("repository/path").attrib,
                         {"project": "openSUSE:Factory", "repository": "snapshot"})
        config = (kernel.HERE / "cmdline.config").read_text()
        self.assertIn("# CONFIG_CMDLINE_OVERRIDE is not set", config)
        self.assertIn("intel_iommu=on", config)
        self.assertNotIn("pcie_aspm=force", config)

    def test_series(self):
        names = [name for name, _ in kernel.runtime()]
        expected = []
        for group in ("i915", "thunderbolt", "wireless"):
            source = kernel.ROOT / "patches/runtime" / group
            expected.extend(f"{group}-{p}" for p in (source / "series").read_text().splitlines()
                            if p and not p.startswith("#"))
        self.assertEqual(names, expected)
        self.assertEqual(len(names), len(set(names)))

    def test_drivers(self):
        patch, modules = kernel.drivers()
        self.assertEqual(set(modules), {
            "apple-t2-bridge", "apple-t2-vhci-hcd", "snd-apple-t2", "t2-ave",
            "t2-sidecar", "t2smc", "t2bdrm", "t2hid", "t2touchbar_bl",
            "t2touchbar_kbd", "hid_t2magicmouse", "t2_precision_trackpad",
            "t2_trackpad_actuator", "t2mfi_fastcharge", "t2gmux", "t2smp",
            "t2sbs", "apfs",
        })
        self.assertNotIn(b"+++ b/drivers/t2/t2sep", patch)
        apfs = patch.split(b"+++ b/drivers/t2/linux-apfs-rw/Makefile")[1]
        self.assertNotIn(b"CONFIG_APFS_RW_ALWAYS", apfs.split(b"--- /dev/null")[0])
        for name in kernel.MODULES:
            self.assertIn(f"+obj-y += {name}/\n".encode(), patch)
        self.assertEqual(len(modules), len(set(modules)))

    def test_encoder_dependencies(self):
        patch, _ = kernel.drivers()
        config = (kernel.HERE / "bridge.config").read_text().splitlines()
        self.assertIn("CONFIG_V4L2_MEM2MEM_DEV=m", config)
        for name in ("t2-ave", "t2-sidecar"):
            rel = f"drivers/t2/apple-t2-bridge/{name}/Kconfig"
            self.assertIn(f'+source "{rel}"'.encode(), patch)
            kconfig = patch.split(f"+++ b/{rel}".encode())[1].split(b"--- /dev/null")[0]
            self.assertIn(b"+\tselect V4L2_MEM2MEM_DEV", kconfig)
            symbol = name.upper().replace("-", "_")
            self.assertIn(f"CONFIG_{symbol}=m", config)

    def test_early_input(self):
        conf = kernel.HERE / "t2-support/90-t2.conf"
        script = 'kernel=$1; force_drivers=; add_drivers=; source "$2"; echo "$force_drivers $add_drivers"'

        def drivers(flavor):
            return subprocess.check_output(["bash", "-eu", "-c", script, "test",
                                            f"7.3.10-1-{flavor}", conf], text=True).split()

        self.assertEqual(drivers("default"), [])
        early = drivers("t2")
        self.assertLess(early.index("t2smc"), early.index("t2sbs"))
        self.assertTrue({"apple-t2-bridge", "apple-t2-vhci-hcd", "usbhid", "t2hid", "nvme"} <= set(early))

    def test_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["python3", kernel.HERE / "support.py", tmp], check=True)
            for package in ("t2-support", "t2-dsp"):
                path = next((Path(tmp) / package).glob("*.tar.bz2"))
                with tarfile.open(path) as tar:
                    for member in tar.getmembers():
                        self.assertTrue(member.isfile())
                        self.assertNotRegex(member.name, r"\.(trx|ptb|clmb|txcb|bin)$")
                    if package == "t2-dsp":
                        self.assertIn("dsp/profiles/16_3/graph.json", "\n".join(tar.getnames()))


if __name__ == "__main__":
    unittest.main()
