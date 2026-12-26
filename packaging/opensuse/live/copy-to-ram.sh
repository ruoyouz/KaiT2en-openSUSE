# SPDX-License-Identifier: GPL-3.0-or-later
# Inserted in KIWI's kiwi-live-root after mounting the read-only USB stick.
# Change the mount source only after the whole image was copied successfully.
if getargbool 0 rd.t2.ram; then
    t2_tmpfs=$(getOverlayBaseDirectory)
    t2_src="$iso_mount_point/LiveOS/squashfs.img"
    t2_dest="$t2_tmpfs/t2-ram/LiveOS"
    # The overlay tmpfs is normally half the physical RAM. Reserve 1 GiB
    # for writes, in addition to the memory outside this tmpfs for Plasma.
    read -r t2_blocks t2_size < <(stat -f -c '%a %S' "$t2_tmpfs")
    t2_bytes=$(stat -c %s "$t2_src")
    if [[ $live_dir != LiveOS || $squash_image != squashfs.img || -z $t2_bytes ]] ||
       (( t2_blocks * t2_size < t2_bytes + 1073741824 )); then
        warn 'T2 Live: insufficient overlay space or unexpected layout, continuing from USB'
    else
        echo 'T2 Live: copying the live filesystem to RAM. Keep the USB stick connected.' >/dev/console
        if mkdir -p "$t2_dest" &&
           dd if="$t2_src" of="$t2_dest/squashfs.img" bs=4M status=progress 2>/dev/console &&
           [[ $(stat -c %s "$t2_dest/squashfs.img") == "$t2_bytes" ]]; then
            iso_mount_point="$t2_tmpfs/t2-ram"
            echo 'T2 Live: using RAM copy' >/dev/console
        else
            rm -f "$t2_dest/squashfs.img"
            warn 'T2 Live: copy failed, continuing from USB'
        fi
    fi
fi
