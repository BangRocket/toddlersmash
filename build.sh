#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

# Clone pi-gen if absent
if [ ! -d pi-gen ]; then
    # Upstream renamed the 32-bit branch; `bookworm` tracks armhf Bookworm.
    git clone --depth 1 --branch bookworm https://github.com/RPi-Distro/pi-gen.git pi-gen
fi

# Sync app source into the stage
rm -rf stage-toddlersmash/00-install-app/files/opt/toddlersmash
mkdir -p stage-toddlersmash/00-install-app/files/opt/toddlersmash
cp -r app/* stage-toddlersmash/00-install-app/files/opt/toddlersmash/

# Copy stage + config into pi-gen. Docker build mounts only pi-gen/, so a symlink
# pointing outside that tree (the obvious alternative) dangles inside the container.
cp config pi-gen/config
rm -rf pi-gen/stage-toddlersmash
cp -rL stage-toddlersmash pi-gen/stage-toddlersmash

# Mark stages we DO want to export — we only want the final stage exported
touch stage-toddlersmash/EXPORT_IMAGE
touch stage-toddlersmash/EXPORT_NOOBS || true

# Skip desktop stages
touch pi-gen/stage3/SKIP pi-gen/stage3/SKIP_IMAGES
touch pi-gen/stage4/SKIP pi-gen/stage4/SKIP_IMAGES
touch pi-gen/stage5/SKIP pi-gen/stage5/SKIP_IMAGES

# Run the build (Docker path is more reliable across hosts)
cd pi-gen
sudo ./build-docker.sh

echo "Done. Image is in pi-gen/deploy/"
