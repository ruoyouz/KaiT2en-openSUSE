# SPDX-License-Identifier: GPL-3.0-or-later
"""Check the actual KIWI package staged for OBS, with no network or root."""
import subprocess
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import live


class LiveImage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        live.stage(Path(tmp.name))
        self.package = Path(tmp.name) / live.PACKAGE
        self.image = ET.parse(self.package / "t2-kde-live.kiwi")

    def test_target(self):
        project = ET.parse(live.LIVE / "project.xml")
        self.assertEqual([a.text for a in project.findall("repository/arch")], ["x86_64"])
        self.assertEqual(project.find("repository/path").get("project"), "home:zruoyou:T2")
        self.assertIn("Type: kiwi", (live.LIVE / "prjconf").read_text())
        self.assertEqual(self.image.find("repository/source").get("path"), "obsrepositories:/")
        image = self.image.find("preferences/type")
        self.assertEqual(image.get("image"), "iso")
        self.assertEqual(image.get("firmware"), "uefi")
        self.assertEqual(image.get("flags"), "overlay")
        self.assertEqual(image.get("hybridpersistent"), "false")

    def test_live_packages(self):
        packages = {p.get("name") for p in self.image.findall("packages/package")}
        ignored = {p.get("name") for p in self.image.findall("packages/ignore")}
        self.assertTrue({"kernel-t2", "t2-support", "t2-alsa-ucm", "t2-dsp", "lv2-bankstown",
                         "dracut-kiwi-live", "kernel-firmware-i915", "patterns-kde-kde_plasma",
                         "sddm", "konsole", "bluez", "NetworkManager"} <= packages)
        self.assertTrue({"kernel-default", "live-net-installer"} <= ignored)
        self.assertFalse(packages & ignored)

    def test_payload(self):
        payload = self.image.find("packages/archive").get("name")
        self.assertEqual({p.name for p in self.package.iterdir()},
                         {payload, "COPYING", "_constraints", "config.sh", "live-menu.sh",
                          "t2-kde-live.kiwi"})
        for script in self.package.glob("*.sh"):
            subprocess.run(["bash", "-n", script], check=True)
        with tarfile.open(self.package / payload) as archive:
            self.assertEqual(set(archive.getnames()), {
                "usr/bin/t2-live-check", "usr/bin/t2-live-firmware",
                "usr/bin/t2-boot-report", "usr/lib/systemd/system/t2-boot-report.service",
                "usr/share/t2-live/copy-to-ram.sh", "etc/NetworkManager/conf.d/10-t2-services.conf",
                "usr/lib/systemd/system/t2-live-audio.service",
                "usr/share/t2-live/README.txt", "usr/share/licenses/t2-live/COPYING",
            })
            for member in archive:
                self.assertTrue(member.isfile())
                if member.name.startswith("usr/bin/") or member.name.endswith(".sh"):
                    subprocess.run(["bash", "-n"], input=archive.extractfile(member).read(), check=True)

    def test_usb_initrd(self):
        config = (self.package / "config.sh").read_text()
        dracut = config.split("<<'DRACUT'\n")[1].split("\nDRACUT")[0]
        script = 'kernel=7.3.10-2-t2; source "$1"\n' + dracut + """
        echo "$drivers $add_drivers $force_drivers"
        echo "$omit_dracutmodules"
        """
        output = subprocess.check_output(
            ["bash", "-e", "-c", script, "test", live.HERE / "t2-support/90-t2.conf"],
            text=True)
        modules, omitted = (set(line.split()) for line in output.splitlines())
        self.assertTrue({"xhci_pci", "uas", "sd_mod", "usb_storage", "usbhid", "hid_generic",
                         "isofs", "squashfs", "overlay", "loop", "i915", "apple-t2-bridge",
                         "apple-t2-vhci-hcd", "t2hid", "t2_precision_trackpad"} <= modules)
        self.assertTrue({"drm", "network", "kernel-network-modules"} <= omitted)
        self.assertNotIn("kernel-modules", omitted)

    def test_boot_choices(self):
        root = self.package / "media"
        cfg = root / "boot/grub2/grub.cfg"
        cfg.parent.mkdir(parents=True)
        cfg.write_text('''set default=0
menuentry "T2 Mac KDE Live" --class os {
    linux ($root)/linux ${extra_cmdline} quiet systemd.show_status=yes root=live:CDLABEL=T2_KDE_LIVE rd.live.image
    initrd ($root)/initrd
}
menuentry "Mediacheck" { true; }
''')
        script = self.package / self.image.find("preferences/type").get("editbootconfig")
        subprocess.run(["bash", script, f"iso:{root}", "1"], check=True)
        menu = cfg.read_text()
        lines = [line for line in menu.splitlines() if line.strip().startswith("linux ")]
        self.assertEqual(len(lines), 4)
        for line in lines:
            self.assertIn("root=live:CDLABEL=T2_KDE_LIVE rd.live.image", line)
            self.assertNotIn("mask=polkit.service", line)
        self.assertNotIn("systemd.mask=", lines[0])
        self.assertIn("systemd.mask=NetworkManager.service", lines[1])
        self.assertIn("rd.t2.ram=1", lines[2])
        self.assertIn("t2.diag=1", lines[3])
        self.assertEqual(menu.count("initrd ($root)/initrd"), 4)
        self.assertEqual(menu.count('menuentry "Mediacheck"'), 1)
        cfg.write_text("# Unknown upstream layout")
        self.assertNotEqual(subprocess.run(["bash", script, f"iso:{root}", "1"]).returncode, 0)
        self.assertEqual(cfg.read_text(), "# Unknown upstream layout")

    def test_ram_copy(self):
        # Tiny filesystem fixture and fake stat avoid allocating GiB in tests.
        source = self.package / "usb/LiveOS"
        source.mkdir(parents=True)
        (source / "squashfs.img").write_bytes(b"payload")
        script = (live.LIVE / "copy-to-ram.sh").read_text().replace("/dev/console", "/dev/null")
        functions = """
        getargbool() { return "$enabled"; }
        getOverlayBaseDirectory() { echo "$PWD/ram"; }
        warn() { :; }
        stat() { if [[ $1 == -f ]]; then echo "$blocks 4096"; else echo 7; fi; }
        dd() { cp "${1#if=}" "${2#of=}"; return "$copy_status"; }
        live_dir=LiveOS
        squash_image=squashfs.img
        iso_mount_point="$PWD/usb"
        enabled=$1 blocks=$2 copy_status=$3
        """
        def copy(enabled, blocks, status):
            return subprocess.check_output(
                ["bash", "-c", functions + script + '\necho "$iso_mount_point"', "test",
                 str(enabled), str(blocks), str(status)], cwd=self.package, text=True).strip()

        original = str(source.parent.resolve())
        self.assertEqual(copy(1, 900000, 0), original)
        self.assertEqual(copy(0, 1, 0), original)
        self.assertEqual(copy(0, 900000, 1), original)
        target = self.package / "ram/t2-ram/LiveOS/squashfs.img"
        self.assertFalse(target.exists())
        self.assertEqual(copy(0, 900000, 0), str(target.parents[1].resolve()))
        self.assertEqual(target.read_bytes(), b"payload")

    def test_tumbleweed_autologin(self):
        config = (self.package / "config.sh").read_text()
        self.assertIn('DISPLAYMANAGER_AUTOLOGIN="linux"', config)
        self.assertIn('Session=plasmawayland.desktop', config)
        self.assertIn('systemctl enable --force sddm.service', config)

    def test_firmware(self):
        # Mock privileged actions. The test never accesses devices or firmware.
        script = """
        cat() { echo MacBookPro16,3; }
        uname() { echo 7.3.10-2-t2; }
        sha256sum() { return "$checksum"; }
        sudo() { printf '%s\\n' "$*"; }
        source "$2" "$3"
        """
        folder = self.package / "transfer drive"
        folder.mkdir()

        def run(status):
            return subprocess.run(["bash", "-c", "checksum=$1\n" + script, "test",
                                   str(status), live.LIVE / "t2-live-firmware", folder],
                                  stdout=subprocess.PIPE, text=True)

        failed = run(1)
        self.assertNotEqual(failed.returncode, 0)
        self.assertEqual(failed.stdout, "")
        result = run(0)
        self.assertEqual(result.returncode, 0)
        for radio, module in (("wifi", "brcmfmac"), ("bt", "hci_bcm4377")):
            self.assertIn(f"t2-install-{radio}-firmware --source {folder}", result.stdout)
            self.assertIn(f"modprobe -r {module}\nmodprobe {module}", result.stdout)
        self.assertNotIn("reboot", result.stdout)


if __name__ == "__main__":
    unittest.main()
