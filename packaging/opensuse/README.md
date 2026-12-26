# Introduction

To test on a USB stick first, use the [KIWI KDE Live image](live/README.md).
It boots a temporary desktop with the T2 kernel already installed.

The steps below are for an installed system.

## Install

1. Follow T2Linux's [guide](https://wiki.t2linux.org/guides/wifi-bluetooth/) on exporting BT and WIFI firmware. 

2. On Tumbleweed, check the [OBS results](https://build.opensuse.org/project/show/home:zruoyou:T2).
   Wait for `kernel-source-t2:kernel-t2` to succeed and for the repository
   to publish. Check the repository signing key against the key shown by
   [OBS key information](https://api.opensuse.org/source/home:zruoyou:T2/_keyinfo) before accepting it.
   At setup the project used the parent key with fingerprint
   `D597 FFE8 4422 74D2 3EAD 9C49 9095 A36B BAE6 07B3`.
   An OBS repository signature alone does not
   establish bootloader trust in a custom kernel.

   ```sh
   uname -m
   cat /sys/class/dmi/id/product_name
   sudo zypper addrepo --refresh https://download.opensuse.org/repositories/home:/zruoyou:/T2/openSUSE_Tumbleweed/ t2-mac
   sudo zypper refresh t2-mac
   sudo zypper install --from t2-mac kernel-t2 t2-support t2-alsa-ucm t2-dsp lv2-bankstown
   ```

   Check that the existing kernel remains installed and the new initramfs
   includes the bridge, virtual USB controller and keyboard before rebooting.

   ```sh
   rpm -q kernel-default kernel-t2
   kver=$(ls /usr/lib/modules | grep -- '-t2$' | sort -V | tail -1)
   test -n "$kver" && sudo lsinitrd "/boot/initrd-$kver" | grep -E 'apple[-_]t2[-_](bridge|vhci)|t2hid|t2smc|t2sbs'
   ```

   Select the entry ending in `-t2` in the boot menu. Use the stock entry
   again if the new kernel fails to boot. Do not run the Fedora grubby,
   DKMS or initramfs scripts on openSUSE.

3. After booting, import the firmware exported earlier. Check built-in input and the Touch Bar, then
   verify wireless connectivity and audio routing before testing suspend.

   ```sh
   lsmod | grep -E 'apple_t2|t2hid|t2smc|t2sbs|t2touchbar|t2_precision|brcmfmac|hci_bcm4377|i915'
   nmcli device
   bluetoothctl list
   wpctl status
   sudo journalctl -b -k -g 'apple.t2|brcm|bcm4377|t2smc|i915'
   ```

To roll back, boot `kernel-default` first, verify `uname -r`, then remove
the port's packages and repository. Review the zypper transaction before
confirming. Imported firmware is local data and stays in place.

```sh
sudo zypper remove kernel-t2 t2-support t2-alsa-ucm t2-dsp lv2-bankstown
sudo zypper removerepo t2-mac
```

## Package layout

| OBS package | Purpose |
| --- | --- |
| kernel-source-t2 | Pinned Factory source link, producing kernel-source-t2 and kernel-devel-t2 |
| kernel-source-t2:kernel-t2 | Separate kernel and matching kernel-t2-devel with in-tree T2 modules |
| t2-support | Dracut configuration and firmware import tools, plus t2-alsa-ucm |
| t2-dsp | PipeWire graphs, WirePlumber policy and DMI selection, including profile 16_3 |
| lv2-bankstown | Offline build of the [Bankstown LV2 plugin](https://crates.io/crates/bankstown-lv2) required by the speaker graph |

The kernel uses Factory's x86_64 default configuration and packaging.
The T2 command line is compiled into this flavor with bootloader arguments
still enabled. It keeps the Intel IOMMU, sleep and driver selection settings
local to the new kernel. No global GRUB changes or forced PCIe ASPM are
applied. Dracut loads the bridge and input drivers early only for `*-t2`.
The kernel build checks for all 18 expected modules, including the Apple
audio, AVE, Sidecar and APFS modules. The APFS default remains read-only.