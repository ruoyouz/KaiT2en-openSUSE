#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# KIWI passes iso:/path/to/media as argument 1. Preserve the generated
# search, kernel, root= and initrd arguments, including its failsafe entry.
set -eu
[[ $1 == iso:* ]]
cfg="${1#iso:}/boot/grub2/grub.cfg"
awk '
    function variant(title, extra,    entry) {
        entry = normal
        sub(/menuentry "T2 Mac KDE Live"/, "menuentry \"" title "\"", entry)
        if (!sub(/quiet systemd.show_status=yes/, extra, entry)) exit 1
        printf "%s", entry
    }
    { print }
    /^menuentry "T2 Mac KDE Live"/ { capture=1 }
    capture { normal = normal $0 "\n" }
    capture && /^}/ {
        capture=0
        count++
        variant("T2 Mac KDE - offline (no NetworkManager)", "quiet systemd.show_status=yes systemd.mask=NetworkManager.service systemd.mask=ModemManager.service systemd.mask=bluetooth.service modprobe.blacklist=cdc_ncm")
        variant("T2 Mac KDE - copy to RAM (12 GiB or more)", "systemd.show_status=yes rd.t2.ram=1")
        variant("T2 Mac - boot diagnostics (text)", "systemd.show_status=no plymouth.enable=0 systemd.unit=multi-user.target t2.diag=1")
    }
    END { if (count != 1) exit 1 }
' "$cfg" >"$cfg.new"
mv "$cfg.new" "$cfg"
