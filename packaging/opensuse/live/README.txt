Intel T2 Mac hardware test • KDE on openSUSE Tumbleweed

This is a temporary live desktop. Changes in the live system disappear
at shutdown. Leave internal macOS partitions unmounted while testing.
The local linux account has passwordless sudo. Keep the computer attended.

Open Konsole and run
    t2-live-check

Test keyboard and trackpad first. To try wireless, mount your private
firmware transfer drive in Dolphin. Open the exported t2-firmware folder
in a terminal and run
    t2-live-firmware .
    t2-live-check

Use only your own macOS export. Importing reloads the radio drivers and
can disconnect wireless devices. Keep a USB keyboard handy. Use wired
Ethernet if a radio is unavailable. No firmware is copied to the ISO.
Start audio at low volume. Test suspend last. Shut down before unplugging.
