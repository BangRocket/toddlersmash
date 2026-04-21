#!/usr/bin/env bash
set -euo pipefail

# Path to the pi-gen output image
IMG="${1:-../../pi-gen/deploy/image_*-ToddlerSmash.img}"
IMG=$(ls $IMG | head -1)

if [ ! -f "$IMG" ]; then
    echo "Image not found: $IMG"
    echo "Run ./build.sh first."
    exit 1
fi

# QEMU wants a raw image. pi-gen already produces one, but if you've got
# a .zip output, unzip it first.

# Resize to a power-of-2 size QEMU expects (2GB, 4GB, 8GB). The image is
# typically ~2.5GB after stage-toddlersmash. Round up to 4GB.
WORK_IMG="/tmp/toddlersmash-qemu.img"
cp "$IMG" "$WORK_IMG"
qemu-img resize -f raw "$WORK_IMG" 4G

# Extract the kernel and DTB from the image's boot partition.
# QEMU needs them passed explicitly; it can't boot the Pi bootloader.
MNT=$(mktemp -d)
LOOP=$(sudo losetup -Pf --show "$WORK_IMG")
sudo mount "${LOOP}p1" "$MNT"
cp "$MNT/kernel7.img" /tmp/toddlersmash-kernel.img
cp "$MNT/bcm2709-rpi-2-b.dtb" /tmp/toddlersmash.dtb
sudo umount "$MNT"
sudo losetup -d "$LOOP"
rmdir "$MNT"

# Boot it. -serial stdio gives us the console over the terminal.
qemu-system-arm \
    -M raspi2b \
    -m 1G \
    -smp 4 \
    -kernel /tmp/toddlersmash-kernel.img \
    -dtb /tmp/toddlersmash.dtb \
    -drive file="$WORK_IMG",format=raw,if=sd \
    -append "console=ttyAMA0,115200 root=/dev/mmcblk0p2 rootfstype=ext4 rw rootwait" \
    -serial stdio \
    -display gtk \
    -usb \
    -device usb-kbd \
    -device usb-mouse \
    -audiodev pa,id=snd0 \
    -device AC97,audiodev=snd0 \
    -no-reboot
