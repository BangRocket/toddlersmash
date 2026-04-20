# Common dev/build/test targets. Requires `just` (https://github.com/casey/just).

# Run unit tests (headless)
test:
	pytest

# Run the app locally with a real display
run:
	python app/main.py

# Run the app headless (for smoke-testing imports)
run-headless:
	SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout 2 python app/main.py || true

# Build the pi-gen image (sudo + Docker required)
build:
	./build.sh

# Boot the built image in QEMU (Linux-only: needs losetup)
qemu:
	./infra/qemu/run-qemu.sh

# Flash the latest image to a device. Usage: just flash /dev/sdX
flash device:
	@test -n "{{device}}" || (echo "usage: just flash /dev/sdX" && exit 1)
	sudo umount {{device}}* || true
	sudo dd if=$(ls -t pi-gen/deploy/image_*-ToddlerSmash.img | head -1) \
	        of={{device}} bs=4M status=progress conv=fsync

# Start the apt-cacher-ng proxy
apt-cache-up:
	cd infra/apt-cache && docker compose up -d

# Clean pi-gen work dir (keeps deploy/)
clean-work:
	sudo rm -rf pi-gen/work
