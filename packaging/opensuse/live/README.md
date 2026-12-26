# Intel T2 Mac Live USB

This is a temporary KDE Plasma desktop for testing an Intel MacBookPro16,3.
The image boots `kernel-t2` with early input drivers, Intel graphics firmware,
PipeWire and the T2 audio profiles. The live system uses a RAM overlay.
Changes to the live system disappear at shutdown. Writes to mounted disks
survive, so leave the internal macOS partitions unmounted.

Follow T2Linux's [guide](https://wiki.t2linux.org/guides/wifi-bluetooth/) on exporting BT and WIFI firmware. 

## Boot the image

1. Download the x86_64 ISO and matching `.iso.sha256` file from the
   [published images](https://download.opensuse.org/repositories/home:/zruoyou:/T2:/Live/images/iso/).
   Run `shasum -a 256 -c T2-KDE-Live*.iso.sha256` in that directory and
   check for `OK`. Use an 8 GB or larger USB stick and a raw
   image writer such as `dd`.
2. In macOS Recovery (Command-R), open Utilities → Startup Security Utility.
   Set Secure Boot to **No Security** and allow booting from external media.
   This lowers the Mac's startup protection. See
   [Apple's explanation](https://support.apple.com/en-us/102522) and the
   [T2 Linux boot guide](https://wiki.t2linux.org/guides/preinstall/#disable-secure-boot).
   No partitioning is needed. Keep a USB keyboard and mouse handy.
3. Start with Option held down, choose the USB **EFI Boot** entry, then
   start the live session. The local user `linux` signs in automatically
   and has passwordless sudo. Keep the machine attended. SSH is disabled.
4. In Konsole, run `t2-live-check`. Check that the release ends in `-t2`.
   Test the keyboard, trackpad, Touch Bar and display. Check audio routing
   before testing sound at low volume. Try sleep last. Save any notes
   off the live system before shutdown.

## If startup stalls

Use the 1.1.0 or later image. Select a mode with the arrow keys and Enter.
Keep the stick connected through shutdown in every mode. These choices
last for one boot.

| GRUB entry | What to check |
| --- | --- |
| T2 Mac KDE Live | Boot normally with wired networking and polkit enabled. If the desktop has not started, watch for a report about 35 seconds after the services begin starting. |
| T2 Mac KDE - offline | Try this first for an Authorization Manager or Network Manager stall. It skips NetworkManager, ModemManager, Bluetooth and automatic CDC-NCM loading. Polkit stays enabled. |
| T2 Mac KDE - copy to RAM *(recommended)* | On machines with at least 12 GiB, read the compressed system sequentially into memory before starting the desktop. During the `dracut initqueue` job, watch for the increasing byte count and then `T2 Live: using RAM copy`. This tests whether reads from USB during desktop startup are a factor. |
| T2 Mac - boot diagnostics (text) | Starts the normal network services without the graphical desktop.  |

If media errors appear, try the GRUB **Mediacheck** entry.

Boot log is available to root at `/run/t2-boot.log` until shutdown. Check status using
 `sudo t2-boot-report` and `t2-live-check`.