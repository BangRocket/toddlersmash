#!/bin/bash -e

install -d "${ROOTFS_DIR}/opt/toddlersmash"
install -d "${ROOTFS_DIR}/opt/toddlersmash/assets/sounds"
install -d "${ROOTFS_DIR}/opt/toddlersmash/assets/sprites"

# Copy app source
cp -r files/opt/toddlersmash/* "${ROOTFS_DIR}/opt/toddlersmash/"

# Install systemd unit
install -m 644 files/etc/systemd/system/toddlersmash.service \
    "${ROOTFS_DIR}/etc/systemd/system/toddlersmash.service"

# Boot config
cat files/boot/firmware/config.txt.append >> "${ROOTFS_DIR}/boot/firmware/config.txt"
install -m 755 files/boot/firmware/cmdline.txt "${ROOTFS_DIR}/boot/firmware/cmdline.txt"

# Enable our service and disable the login prompt on tty1
on_chroot << EOF
systemctl enable toddlersmash.service
systemctl disable getty@tty1.service
systemctl mask getty@tty1.service
chown -R pi:pi /opt/toddlersmash
EOF
