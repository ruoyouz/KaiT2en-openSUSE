#!/bin/bash
# SPDX-License-Identifier: BSD-3-Clause
# Adapted from openSUSE:Factory/livecd-openSUSE r278, see COPYING.
# Copyright (c) 2006,2007,2008,2017 SUSE Linux GmbH.
set -euxo pipefail

# A second kernel can silently become the live boot kernel.
kernels=(/usr/lib/modules/*/vmlinuz)
[[ ${#kernels[@]} == 1 && ${kernels[0]} == *-t2/vmlinuz && -s ${kernels[0]} ]]
kver=$(basename "$(dirname "${kernels[0]}")")
depmod "$kver"
for driver in apple-t2-bridge apple-t2-vhci-hcd t2hid t2smc t2sbs t2_precision_trackpad \
              snd-apple-t2 brcmfmac hci_bcm4377 i915 xhci_pci usb_storage uas sd_mod \
              loop isofs overlay squashfs; do
    modinfo -k "$kver" -F filename "$driver"
done
test -s /usr/lib/dracut/dracut.conf.d/90-t2.conf
# KIWI's generic hook pulls in network boot and every NIC. Use the local
# USB path only. Match the upstream hook explicitly so changes fail the build.
kiwi=(/usr/lib/dracut/modules.d/*kiwi-live)
[[ ${#kiwi[@]} == 1 ]]
grep -q 'echo network rootfs-block dm' "$kiwi/module-setup.sh"
sed -i -e 's/echo network rootfs-block dm/echo rootfs-block dm/' \
       -e 's/curl dolly dd/dd/' "$kiwi/module-setup.sh"
grep -Fxq 'iso_mount_point=$(mountIso)' "$kiwi/kiwi-live-root.sh"
sed -i '/^iso_mount_point=$(mountIso)$/r /usr/share/t2-live/copy-to-ram.sh' "$kiwi/kiwi-live-root.sh"
grep -q 'rd.t2.ram' "$kiwi/kiwi-live-root.sh"
bash -n "$kiwi/kiwi-live-root.sh"
mkdir -p /etc/dracut.conf.d
cat >/etc/dracut.conf.d/91-live-usb.conf <<'DRACUT'
# Preserve 90-t2.conf's force_drivers and add_drivers. The regular live
# filesystem still carries all the signed drivers. Don't use hostonly on OBS.
drivers+=" xhci_pci xhci_hcd usb_storage uas sd_mod sr_mod sg hid_generic usbhid hid_multitouch "
drivers+=" loop isofs squashfs overlay nls_utf8 nls_cp437 nls_iso8859_1 vfat ext4 "
drivers+=" thunderbolt typec i915 virtio_gpu virtio_blk virtio_scsi virtio_input virtio_rng "
omit_dracutmodules+=" drm plymouth network network-manager kernel-network-modules qemu-net "
omit_dracutmodules+=" multipath nvdimm mdraid lvm crypt systemd-cryptsetup cifs resume "
install_items+=" /usr/bin/stat /usr/bin/dd "
DRACUT

# The live image has no Apple radio firmware. Let t2-live-firmware request
# these modules explicitly. A kernel module_blacklist would prevent that.
mkdir -p /etc/modprobe.d
printf 'blacklist brcmfmac\nblacklist hci_bcm4377\n' >/etc/modprobe.d/91-t2-live.conf

# A local USB boot needs neither connectivity nor indefinitely repeated
# startup attempts. Keep polkit and NetworkManager enabled on normal boots.
mkdir -p /etc/systemd/system/{polkit,NetworkManager}.service.d
for unit in polkit NetworkManager; do
    printf '[Service]\nTimeoutStartSec=60s\nTimeoutStopSec=15s\n' \
        >"/etc/systemd/system/$unit.service.d/90-t2-live.conf"
done
cat >/etc/systemd/system/NetworkManager.service.d/91-t2-live.conf <<'UNIT'
[Unit]
StartLimitIntervalSec=5min
StartLimitBurst=2
UNIT

# Single local console user. Do not enable remote login or set a root password.
useradd -m -u 1000 -c 'T2 Live' linux
passwd -l root
install -d /etc/sudoers.d /etc/sddm.conf.d /etc/systemd/journald.conf.d
echo 'linux ALL=(ALL) NOPASSWD: ALL' >/etc/sudoers.d/50-t2-live
chmod 0440 /etc/sudoers.d/50-t2-live
test -s /usr/share/wayland-sessions/plasmawayland.desktop
# openSUSE's SDDM overrides Autologin.User with this sysconfig setting.
install -d /etc/sysconfig
touch /etc/sysconfig/displaymanager
sed -i '/^DISPLAYMANAGER_AUTOLOGIN=/d' /etc/sysconfig/displaymanager
echo 'DISPLAYMANAGER_AUTOLOGIN="linux"' >>/etc/sysconfig/displaymanager
cat >/etc/sddm.conf.d/90-t2-live.conf <<'SDDM'
[Autologin]
User=linux
Session=plasmawayland.desktop
SDDM
printf '[Journal]\nStorage=volatile\n' >/etc/systemd/journald.conf.d/90-t2-live.conf
touch /etc/fstab
systemctl set-default graphical.target
systemctl enable --force sddm.service
systemctl enable NetworkManager.service firewalld.service bluetooth.service t2-live-audio.service
systemctl enable t2-boot-report.service
systemctl mask sshd.service sshd.socket NetworkManager-wait-online.service
chmod 0755 /usr/bin/t2-live-check /usr/bin/t2-live-firmware /usr/bin/t2-boot-report
install -D -m0644 /usr/share/t2-live/README.txt /home/linux/Desktop/T2-Live.txt
# A passwordless live session can't unlock a password-protected screen.
mkdir -p /home/linux/.config
printf '[Daemon]\nAutolock=false\nLockOnResume=false\n' >/home/linux/.config/kscreenlockerrc
chown -R linux: /home/linux
