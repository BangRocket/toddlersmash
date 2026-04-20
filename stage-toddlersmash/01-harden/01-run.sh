#!/bin/bash -e

# Mask any remaining interactive TTYs to keep toddlers out
on_chroot << EOF
for tty in 2 3 4 5 6; do
    systemctl mask getty@tty\${tty}.service || true
done

# Disable Ctrl+Alt+Del triggering reboot (a toddler could find this combo)
systemctl mask ctrl-alt-del.target

# Enable read-only overlay root filesystem
raspi-config nonint enable_overlayfs
raspi-config nonint enable_bootro
EOF
