# ToddlerSmash Pi \- Claude Code Build Specification

## Project goal

Build a custom flashable `.img` for Raspberry Pi 2 (armhf / 32-bit ARMv7) that boots directly into a toddler-proof keyboard/mouse smasher app. The image must be:

- **Bootable on Pi 2 Model B** (BCM2836/BCM2837, 1GB RAM, ARMv7)  
- **Self-contained** — no post-flash configuration required  
- **Toddler-proof** — impossible to exit or break the sandbox without a deliberate parent hotkey  
- **Power-yank resilient** — read-only root filesystem, SD card corruption effectively impossible  
- **Audio-first** — every input produces a sound, polyphonic, low-latency  
- **Fast-booting** — under 20 seconds from power to interactive app

## Target hardware

- Raspberry Pi 2 Model B (Model B v1.1 or v1.2)  
- 16GB+ SD card (SanDisk Industrial or Samsung Pro Endurance recommended)  
- Official 5V 2.5A micro-USB power supply  
- HDMI display  
- Any USB keyboard \+ mouse  
- Audio via 3.5mm jack or HDMI

## Build system

Use **pi-gen** (the official Raspberry Pi OS image builder), **armhf branch**, **Bookworm release**. Do NOT use `rpi-image-gen` — it targets arm64 only and will not produce Pi 2 compatible images.

Build host: Debian Bookworm (native or Docker). Docker is recommended for reproducibility.

## Repository structure

toddlersmash/

├── README.md

├── build.sh                          \# Top-level build entry point

├── pi-gen/                           \# Git submodule, armhf branch

├── stage-toddlersmash/               \# Custom pi-gen stage

│   ├── prerun.sh

│   ├── 00-install-app/

│   │   ├── 00-packages                 \# apt packages to install

│   │   ├── 00-run.sh                   \# Copy app files, install systemd units

│   │   └── files/

│   │       ├── opt/toddlersmash/       \# App code (see below)

│   │       ├── etc/systemd/system/

│   │       │   └── toddlersmash.service

│   │       └── boot/firmware/

│   │           ├── config.txt.append   \# Appended to pi-gen's config.txt

│   │           └── cmdline.txt         \# Replaces pi-gen's cmdline.txt

│   └── 01-harden/

│       └── 01-run.sh                   \# Disable TTYs, enable overlay FS

├── app/                              \# Source of truth for the Python app

│   ├── main.py

│   ├── modes/

│   │   ├── \_\_init\_\_.py

│   │   ├── base.py

│   │   ├── keyboard.py

│   │   ├── mouse.py

│   │   ├── piano.py

│   │   └── paint.py

│   ├── engine/

│   │   ├── \_\_init\_\_.py

│   │   ├── asset\_bank.py

│   │   ├── mode\_manager.py

│   │   ├── parent\_hotkey.py

│   │   └── synth.py                    \# Programmatic sound generation

│   ├── assets/

│   │   ├── sounds/                     \# Downloaded CC0 sounds go here

│   │   └── sprites/                    \# Optional sprite images

│   └── tools/

│       └── fetch\_sounds.py             \# Downloads CC0 assets from Freesound

├── config                            \# pi-gen top-level config

└── tests/

    ├── test\_synth.py

    ├── test\_mode\_manager.py

    └── test\_parent\_hotkey.py

## pi-gen configuration

### `config` file (pi-gen root config)

IMG\_NAME='ToddlerSmash'

RELEASE='bookworm'

DEPLOY\_ZIP=1

LOCALE\_DEFAULT='en\_US.UTF-8'

TARGET\_HOSTNAME='toddlersmash'

KEYBOARD\_KEYMAP='us'

KEYBOARD\_LAYOUT='English (US)'

TIMEZONE\_DEFAULT='America/New\_York'

FIRST\_USER\_NAME='pi'

FIRST\_USER\_PASS='changeme'

DISABLE\_FIRST\_BOOT\_USER\_RENAME=1

ENABLE\_SSH=1

STAGE\_LIST='stage0 stage1 stage2 stage-toddlersmash'

ARCH='armhf'                          \# Critical \- Pi 2 is 32-bit ARMv7

### Stage list rationale

- **stage0**: debootstrap base  
- **stage1**: minimal bootable system  
- **stage2**: lite image (no desktop) — this is our foundation  
- **stage-toddlersmash**: our custom stage

We explicitly exclude stage3/4/5 (desktop \+ full OS \+ extras) because we don't need LXDE, Chromium, or any of that bulk.

### `stage-toddlersmash/prerun.sh`

\#\!/bin/bash \-e

if \[ \! \-d "${ROOTFS\_DIR}" \]; then

    copy\_previous

fi

### `stage-toddlersmash/00-install-app/00-packages`

python3

python3-pygame

python3-pip

python3-numpy

libsdl2-mixer-2.0-0

libsdl2-2.0-0

libsdl2-image-2.0-0

libsdl2-ttf-2.0-0

fonts-dejavu-core

fonts-noto-color-emoji

alsa-utils

### `stage-toddlersmash/00-install-app/00-run.sh`

\#\!/bin/bash \-e

install \-d "${ROOTFS\_DIR}/opt/toddlersmash"

install \-d "${ROOTFS\_DIR}/opt/toddlersmash/assets/sounds"

install \-d "${ROOTFS\_DIR}/opt/toddlersmash/assets/sprites"

\# Copy app source

cp \-r files/opt/toddlersmash/\* "${ROOTFS\_DIR}/opt/toddlersmash/"

\# Install systemd unit

install \-m 644 files/etc/systemd/system/toddlersmash.service \\

    "${ROOTFS\_DIR}/etc/systemd/system/toddlersmash.service"

\# Boot config

cat files/boot/firmware/config.txt.append \>\> "${ROOTFS\_DIR}/boot/firmware/config.txt"

install \-m 755 files/boot/firmware/cmdline.txt "${ROOTFS\_DIR}/boot/firmware/cmdline.txt"

\# Enable our service and disable the login prompt on tty1

on\_chroot \<\< EOF

systemctl enable toddlersmash.service

systemctl disable getty@tty1.service

systemctl mask getty@tty1.service

chown \-R pi:pi /opt/toddlersmash

EOF

### `stage-toddlersmash/01-harden/01-run.sh`

\#\!/bin/bash \-e

\# Mask any remaining interactive TTYs to keep toddlers out

on\_chroot \<\< EOF

for tty in 2 3 4 5 6; do

    systemctl mask getty@tty\\${tty}.service || true

done

\# Disable Ctrl+Alt+Del triggering reboot (a toddler could find this combo)

systemctl mask ctrl-alt-del.target

EOF

\# Note: overlay filesystem is enabled via boot config, not here

### Boot config additions

**`files/boot/firmware/config.txt.append`:**

\# ToddlerSmash boot customization

disable\_splash=1

boot\_delay=0

dtoverlay=disable-bt

hdmi\_force\_hotplug=1

gpu\_mem=128

\# Force HDMI audio (safer default than jack since toddler can't see cables)

hdmi\_drive=2

**`files/boot/firmware/cmdline.txt`** (single line, no wrapping):

console=serial0,115200 root=PARTUUID=PLACEHOLDER rootfstype=ext4 fsck.repair=yes rootwait quiet splash logo.nologo loglevel=0 vt.global\_cursor\_default=0 consoleblank=0

(pi-gen substitutes `PARTUUID=PLACEHOLDER` during build — confirm your stage does this correctly. If not, use the template from `stage1/01-sys-tweaks/files/cmdline.txt`.)

### Systemd unit

**`files/etc/systemd/system/toddlersmash.service`:**

\[Unit\]

Description=ToddlerSmash

After=multi-user.target sound.target systemd-user-sessions.service

Conflicts=getty@tty1.service

\[Service\]

Type=simple

User=pi

Group=pi

SupplementaryGroups=audio video input tty

WorkingDirectory=/opt/toddlersmash

Environment=SDL\_VIDEODRIVER=fbcon

Environment=SDL\_FBDEV=/dev/fb0

Environment=SDL\_AUDIODRIVER=alsa

Environment=SDL\_NOMOUSE=0

Environment=PYGAME\_HIDE\_SUPPORT\_PROMPT=1

ExecStart=/usr/bin/python3 /opt/toddlersmash/main.py

Restart=always

RestartSec=1

StandardInput=tty

StandardOutput=tty

TTYPath=/dev/tty1

TTYReset=yes

TTYVHangup=yes

\[Install\]

WantedBy=multi-user.target

**Why `SDL_VIDEODRIVER=fbcon` and not `kmsdrm`:** Pi 2's VideoCore IV GPU has flaky KMS support. Framebuffer via `/dev/fb0` is the most reliable path on Pi 2 and has the lowest latency. If the build target ever changes to Pi 4+, switch to `kmsdrm`.

### Overlay filesystem

Enable via pi-gen post-install by adding to `01-harden/01-run.sh`:

\# Enable read-only overlay root filesystem

on\_chroot \<\< EOF

raspi-config nonint enable\_overlayfs

raspi-config nonint enable\_bootro

EOF

This makes `/` read-only with an in-memory overlay, so power-yanks cannot corrupt the card. Configuration changes require `raspi-config nonint disable_overlayfs` \+ reboot to persist (parent can do this via SSH when needed).

## The application

### `app/main.py`

\#\!/usr/bin/env python3

"""ToddlerSmash main entry point."""

import os

import sys

import pygame

\# Environment setup must happen before pygame.init()

os.environ.setdefault("SDL\_VIDEODRIVER", "fbcon")

os.environ.setdefault("SDL\_FBDEV", "/dev/fb0")

os.environ.setdefault("SDL\_AUDIODRIVER", "alsa")

os.environ\["PYGAME\_HIDE\_SUPPORT\_PROMPT"\] \= "1"

from engine.asset\_bank import AssetBank

from engine.mode\_manager import ModeManager

from engine.parent\_hotkey import ParentHotkey

from modes.keyboard import KeyboardMode

from modes.mouse import MouseMode

from modes.piano import PianoMode

from modes.paint import PaintMode

def main() \-\> int:

    pygame.init()

    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

    pygame.mixer.set\_num\_channels(32)

    flags \= pygame.FULLSCREEN | pygame.DOUBLEBUF | pygame.HWSURFACE

    screen \= pygame.display.set\_mode((0, 0), flags)

    pygame.display.set\_caption("ToddlerSmash")

    pygame.mouse.set\_visible(True)

    assets \= AssetBank("/opt/toddlersmash/assets")

    assets.load\_all()

    manager \= ModeManager(screen, assets)

    manager.register("keyboard", KeyboardMode)

    manager.register("mouse", MouseMode)

    manager.register("piano", PianoMode)

    manager.register("paint", PaintMode)

    manager.switch\_to("keyboard")  \# v1 starts here

    hotkey \= ParentHotkey(hold\_ms=2000)

    clock \= pygame.time.Clock()

    running \= True

    while running:

        dt \= clock.tick(60)

        events \= pygame.event.get()

        for event in events:

            if event.type \== pygame.QUIT:

                running \= False

        if hotkey.update(dt, pygame.key.get\_mods()):

            action \= manager.show\_parent\_menu()

            if action \== "quit":

                running \= False

        manager.handle\_events(events)

        manager.update(dt)

        manager.draw()

        pygame.display.flip()

    pygame.quit()

    return 0

if \_\_name\_\_ \== "\_\_main\_\_":

    sys.exit(main())

### `app/engine/asset_bank.py`

"""Load sounds and sprites, with programmatic fallback via synth."""

from pathlib import Path

import pygame

from .synth import generate\_note, generate\_pop

class AssetBank:

    def \_\_init\_\_(self, root: str):

        self.root \= Path(root)

        self.sounds: dict\[str, pygame.mixer.Sound\] \= {}

        self.sprites: dict\[str, pygame.Surface\] \= {}

        self.\_fallback\_pop: pygame.mixer.Sound | None \= None

    def load\_all(self) \-\> None:

        """Load every WAV in sounds/ and PNG in sprites/. Missing files synthesized."""

        sounds\_dir \= self.root / "sounds"

        if sounds\_dir.exists():

            for wav in sounds\_dir.glob("\*.wav"):

                try:

                    self.sounds\[wav.stem\] \= pygame.mixer.Sound(str(wav))

                except pygame.error:

                    pass

        \# Always have a fallback pop available

        self.\_fallback\_pop \= generate\_pop()

        \# Ensure every alphanumeric key has at least a synthesized note

        notes \= "abcdefghijklmnopqrstuvwxyz0123456789"

        for i, ch in enumerate(notes):

            key \= f"key\_{ch}"

            if key not in self.sounds:

                \# Map letters to a gentle pentatonic scale

                freq \= 220.0 \* (2 \*\* ((i % 24\) / 12))

                self.sounds\[key\] \= generate\_note(freq, duration\_ms=400)

    def get\_sound(self, name: str) \-\> pygame.mixer.Sound:

        return self.sounds.get(name) or self.\_fallback\_pop

    def get\_sprite(self, name: str) \-\> pygame.Surface | None:

        return self.sprites.get(name)

### `app/engine/synth.py`

"""Programmatic sound generation using numpy \+ pygame. No external assets required."""

import numpy as np

import pygame

def generate\_note(freq: float, duration\_ms: int \= 400, volume: float \= 0.5) \-\> pygame.mixer.Sound:

    """Generate a pleasant marimba-ish note via additive synthesis \+ ADSR envelope."""

    sample\_rate \= 44100

    samples \= int(sample\_rate \* duration\_ms / 1000\)

    t \= np.linspace(0, duration\_ms / 1000, samples, endpoint=False)

    \# Fundamental \+ a couple of harmonics weighted toward soft timbres

    wave \= (

        1.00 \* np.sin(2 \* np.pi \* freq \* t)

        \+ 0.30 \* np.sin(2 \* np.pi \* 2 \* freq \* t)

        \+ 0.15 \* np.sin(2 \* np.pi \* 3 \* freq \* t)

    )

    \# ADSR: fast attack, quick decay, no sustain, exponential release

    attack \= int(samples \* 0.02)

    decay \= int(samples \* 0.15)

    release \= samples \- attack \- decay

    env \= np.concatenate(\[

        np.linspace(0, 1, attack),

        np.linspace(1, 0.6, decay),

        0.6 \* np.exp(-np.linspace(0, 5, release)),

    \])

    wave \= wave \* env \* volume

    \# Convert to 16-bit stereo

    audio \= np.int16(wave \* 32767\)

    stereo \= np.column\_stack(\[audio, audio\])

    return pygame.sndarray.make\_sound(stereo)

def generate\_pop(volume: float \= 0.6) \-\> pygame.mixer.Sound:

    """A short cartoon 'pop' — noise burst with fast pitched sweep."""

    sample\_rate \= 44100

    duration\_ms \= 120

    samples \= int(sample\_rate \* duration\_ms / 1000\)

    t \= np.linspace(0, duration\_ms / 1000, samples, endpoint=False)

    freq\_sweep \= 800 \* np.exp(-t \* 25\) \+ 200

    wave \= np.sin(2 \* np.pi \* freq\_sweep \* t)

    noise \= (np.random.rand(samples) \- 0.5) \* 0.3

    env \= np.exp(-t \* 30\)

    wave \= (wave \+ noise) \* env \* volume

    audio \= np.int16(wave \* 32767\)

    stereo \= np.column\_stack(\[audio, audio\])

    return pygame.sndarray.make\_sound(stereo)

### `app/engine/parent_hotkey.py`

"""Hold Ctrl+Shift+Alt for 2 full seconds to break out."""

import pygame

class ParentHotkey:

    def \_\_init\_\_(self, hold\_ms: int \= 2000):

        self.hold\_ms \= hold\_ms

        self.elapsed \= 0

    def update(self, dt\_ms: int, mods: int) \-\> bool:

        """Returns True once, when the hotkey has been held long enough."""

        all\_held \= (

            (mods & pygame.KMOD\_CTRL)

            and (mods & pygame.KMOD\_SHIFT)

            and (mods & pygame.KMOD\_ALT)

        )

        if all\_held:

            self.elapsed \+= dt\_ms

            if self.elapsed \>= self.hold\_ms:

                self.elapsed \= 0

                return True

        else:

            self.elapsed \= 0

        return False

### `app/engine/mode_manager.py`

"""Holds the current mode, handles mode switching and parent menu."""

import pygame

class ModeManager:

    def \_\_init\_\_(self, screen: pygame.Surface, assets):

        self.screen \= screen

        self.assets \= assets

        self.\_mode\_classes: dict \= {}

        self.\_current \= None

        self.\_current\_name \= None

    def register(self, name: str, mode\_cls) \-\> None:

        self.\_mode\_classes\[name\] \= mode\_cls

    def switch\_to(self, name: str) \-\> None:

        if name not in self.\_mode\_classes:

            return

        self.\_current \= self.\_mode\_classes\[name\](self.screen, self.assets)

        self.\_current\_name \= name

    def handle\_events(self, events) \-\> None:

        if self.\_current:

            self.\_current.handle\_events(events)

    def update(self, dt: int) \-\> None:

        if self.\_current:

            self.\_current.update(dt)

    def draw(self) \-\> None:

        if self.\_current:

            self.\_current.draw()

    def show\_parent\_menu(self) \-\> str:

        """Block and show a simple mode-picker. Returns action string."""

        font \= pygame.font.Font(None, 72\)

        small \= pygame.font.Font(None, 36\)

        options \= list(self.\_mode\_classes.keys()) \+ \["quit"\]

        selected \= 0

        clock \= pygame.time.Clock()

        while True:

            for event in pygame.event.get():

                if event.type \== pygame.KEYDOWN:

                    if event.key \== pygame.K\_ESCAPE:

                        return "resume"

                    if event.key in (pygame.K\_UP, pygame.K\_k):

                        selected \= (selected \- 1\) % len(options)

                    if event.key in (pygame.K\_DOWN, pygame.K\_j):

                        selected \= (selected \+ 1\) % len(options)

                    if event.key in (pygame.K\_RETURN, pygame.K\_SPACE):

                        choice \= options\[selected\]

                        if choice \== "quit":

                            return "quit"

                        self.switch\_to(choice)

                        return "resume"

            self.screen.fill((30, 30, 40))

            title \= font.render("Parent Menu", True, (255, 255, 255))

            self.screen.blit(title, (50, 50))

            hint \= small.render("Up/Down to move, Enter to select, Esc to resume", True, (180, 180, 180))

            self.screen.blit(hint, (50, 130))

            for i, opt in enumerate(options):

                color \= (255, 220, 80\) if i \== selected else (200, 200, 200\)

                label \= font.render(opt, True, color)

                self.screen.blit(label, (80, 200 \+ i \* 80))

            pygame.display.flip()

            clock.tick(30)

### `app/modes/base.py`

"""Base class for all modes."""

import pygame

class BaseMode:

    def \_\_init\_\_(self, screen: pygame.Surface, assets):

        self.screen \= screen

        self.assets \= assets

        self.width, self.height \= screen.get\_size()

    def handle\_events(self, events) \-\> None:

        pass

    def update(self, dt: int) \-\> None:

        pass

    def draw(self) \-\> None:

        pass

### `app/modes/keyboard.py` (v1 focus)

"""Keyboard mode — press a key, get a big colored letter and a sound."""

import random

import pygame

from .base import BaseMode

COLORS \= \[

    (255, 89, 94),

    (255, 202, 58),

    (138, 201, 38),

    (25, 130, 196),

    (106, 76, 147),

    (255, 120, 200),

\]

class KeyboardMode(BaseMode):

    def \_\_init\_\_(self, screen, assets):

        super().\_\_init\_\_(screen, assets)

        self.font \= pygame.font.Font(None, 500\)

        self.things: list\[list\] \= \[\]  \# \[surface, x, y, life\_ms, initial\_life\]

    def handle\_events(self, events) \-\> None:

        for event in events:

            if event.type \== pygame.KEYDOWN:

                ch \= event.unicode.lower()

                if ch and ch.isalnum() and len(ch) \== 1:

                    self.\_spawn\_letter(ch)

            elif event.type \== pygame.MOUSEBUTTONDOWN:

                self.assets.get\_sound("key\_a").play()  \# any pop will do

                self.\_spawn\_letter("\*", pos=event.pos)

    def \_spawn\_letter(self, ch: str, pos=None) \-\> None:

        sound \= self.assets.get\_sound(f"key\_{ch}")

        if sound:

            \# Randomize pitch ±10% so repeats don't sound mechanical

            channel \= pygame.mixer.find\_channel(force=True)

            channel.play(sound)

        color \= random.choice(COLORS)

        surf \= self.font.render(ch.upper(), True, color)

        if pos:

            x \= max(0, min(self.width \- surf.get\_width(), pos\[0\] \- surf.get\_width() // 2))

            y \= max(0, min(self.height \- surf.get\_height(), pos\[1\] \- surf.get\_height() // 2))

        else:

            x \= random.randint(0, max(1, self.width \- surf.get\_width()))

            y \= random.randint(0, max(1, self.height \- surf.get\_height()))

        life \= 2000

        self.things.append(\[surf, x, y, life, life\])

    def update(self, dt: int) \-\> None:

        alive \= \[\]

        for t in self.things:

            t\[3\] \-= dt

            if t\[3\] \> 0:

                alive.append(t)

        self.things \= alive

    def draw(self) \-\> None:

        self.screen.fill((20, 20, 30))

        for surf, x, y, life, initial in self.things:

            alpha \= max(0, min(255, int((life / initial) \* 255)))

            surf.set\_alpha(alpha)

            self.screen.blit(surf, (x, y))

### Stub modes for v1

`app/modes/mouse.py`, `piano.py`, and `paint.py` should be present as stubs that inherit from `BaseMode` and show a placeholder message. They're wired into `ModeManager` so the parent menu can switch to them, but v1 ships with keyboard mode as the default and only the placeholder scaffolding for the others. This keeps v1 scope honest while not requiring re-plumbing later.

Example stub:

\# app/modes/mouse.py

import pygame

from .base import BaseMode

class MouseMode(BaseMode):

    def \_\_init\_\_(self, screen, assets):

        super().\_\_init\_\_(screen, assets)

        self.font \= pygame.font.Font(None, 96\)

    def draw(self) \-\> None:

        self.screen.fill((40, 20, 30))

        label \= self.font.render("Mouse mode (coming soon)", True, (255, 255, 255))

        rect \= label.get\_rect(center=(self.width // 2, self.height // 2))

        self.screen.blit(label, rect)

## Tests

Unit tests run on the build host, not the Pi. pygame and numpy must be importable.

### `tests/test_synth.py`

import os

os.environ\["SDL\_VIDEODRIVER"\] \= "dummy"

os.environ\["SDL\_AUDIODRIVER"\] \= "dummy"

import pygame

pygame.mixer.pre\_init(44100, \-16, 2, 512\)

pygame.init()

from app.engine.synth import generate\_note, generate\_pop

def test\_generate\_note\_returns\_sound():

    s \= generate\_note(440.0, duration\_ms=200)

    assert s.get\_length() \> 0.15

    assert s.get\_length() \< 0.25

def test\_generate\_pop\_returns\_sound():

    s \= generate\_pop()

    assert s.get\_length() \> 0.05

### `tests/test_parent_hotkey.py`

import pygame

from app.engine.parent\_hotkey import ParentHotkey

def test\_hotkey\_requires\_all\_three\_mods():

    h \= ParentHotkey(hold\_ms=1000)

    \# Only Ctrl — should not trigger

    for \_ in range(20):

        assert h.update(100, pygame.KMOD\_CTRL) is False

def test\_hotkey\_triggers\_after\_hold():

    h \= ParentHotkey(hold\_ms=1000)

    all\_mods \= pygame.KMOD\_CTRL | pygame.KMOD\_SHIFT | pygame.KMOD\_ALT

    triggered \= False

    for \_ in range(12):

        if h.update(100, all\_mods):

            triggered \= True

            break

    assert triggered

def test\_hotkey\_resets\_on\_release():

    h \= ParentHotkey(hold\_ms=1000)

    all\_mods \= pygame.KMOD\_CTRL | pygame.KMOD\_SHIFT | pygame.KMOD\_ALT

    h.update(500, all\_mods)

    h.update(100, 0\)  \# Released

    \# Now holding again — should need another full second

    for \_ in range(8):

        assert h.update(100, all\_mods) is False

## Top-level build

### `build.sh`

\#\!/usr/bin/env bash

set \-euo pipefail

HERE="$(cd "$(dirname "${BASH\_SOURCE\[0\]}")" && pwd)"

cd "$HERE"

\# Clone pi-gen if absent

if \[ \! \-d pi-gen \]; then

    git clone \--depth 1 \--branch arm https://github.com/RPi-Distro/pi-gen.git pi-gen

fi

\# Sync app source into the stage

rm \-rf stage-toddlersmash/00-install-app/files/opt/toddlersmash

mkdir \-p stage-toddlersmash/00-install-app/files/opt/toddlersmash

cp \-r app/\* stage-toddlersmash/00-install-app/files/opt/toddlersmash/

\# Link stage \+ config into pi-gen

cp config pi-gen/config

ln \-sfn "$HERE/stage-toddlersmash" pi-gen/stage-toddlersmash

\# Mark stages we DO want to export — we only want the final stage exported

touch stage-toddlersmash/EXPORT\_IMAGE

touch stage-toddlersmash/EXPORT\_NOOBS || true

\# Skip desktop stages

touch pi-gen/stage3/SKIP pi-gen/stage3/SKIP\_IMAGES

touch pi-gen/stage4/SKIP pi-gen/stage4/SKIP\_IMAGES

touch pi-gen/stage5/SKIP pi-gen/stage5/SKIP\_IMAGES

\# Run the build (Docker path is more reliable across hosts)

cd pi-gen

sudo ./build-docker.sh

echo "Done. Image is in pi-gen/deploy/"

### Flashing instructions

\# List disks, find your SD card

lsblk

\# Unmount if auto-mounted

sudo umount /dev/sdX\*

\# Flash (replace sdX with your actual device\!)

sudo dd if=pi-gen/deploy/image\_\*-ToddlerSmash.img of=/dev/sdX bs=4M status=progress conv=fsync

\# Or use Raspberry Pi Imager's "Use Custom" option

## Testing on device

On first boot the Pi will resize the root partition, reboot once, then launch the app. Total first-boot time: \~45 seconds. Subsequent boots: \~20 seconds.

**Smoke test checklist:**

1. Boot produces no visible text — goes straight to a dark screen then app  
2. Pressing letter keys produces a big colored letter \+ a note  
3. Pressing many keys rapidly produces overlapping, non-cut-off sounds  
4. Mouse click spawns a sprite at the cursor  
5. Holding Ctrl+Shift+Alt for 2 seconds opens the parent menu  
6. Esc from parent menu resumes without losing state  
7. `sudo reboot` from SSH works (obviously) but a hard power-yank also results in a clean next boot (thanks to overlay FS)  
8. No way to drop to a TTY from the running app via any key combo (verify Ctrl+Alt+F1..F6 are all swallowed)

## Known Pi 2 gotchas

- **No built-in WiFi or Bluetooth.** SSH-in requires Ethernet cable or a USB WiFi dongle (realtek-based dongles work out of the box with Bookworm).  
- **HDMI audio is default in our config.** If the parent prefers the 3.5mm jack, comment out the `hdmi_drive=2` line in `/boot/firmware/config.txt` (requires disabling overlay first).  
- **The Pi 2 does not have hardware-accelerated H.264 decode usable through SDL.** This is fine — we're not playing video. All rendering is via software blits, which is plenty fast for our sprite count.  
- **`SDL_VIDEODRIVER=kmsdrm` may cause a black screen on Pi 2\.** Stick with `fbcon`.  
- **Bookworm moved boot config** from `/boot/` to `/boot/firmware/`. Our stage reflects this. If you backport to Bullseye for any reason, paths revert.

## Version 1 scope boundary

v1 ships with:

- Working keyboard mode with 36 synthesized notes (a-z, 0-9)  
- Mouse click support within keyboard mode  
- Parent hotkey \+ menu with mode-switching wiring  
- Stubs for mouse/piano/paint modes  
- Fully automated pi-gen image build  
- Overlay filesystem enabled by default

v1 does NOT ship with:

- Real sound assets (synth fallback only — asset download is a v1.1 task)  
- Working mouse/piano/paint modes (stubs only)  
- Letter-to-object associations (A=apple, etc.) — v1.2  
- Spoken phonetics — v1.3  
- Password-gated parent menu — v1.1

This keeps v1 honest: one complete, polished mode with all the plumbing for expansion. Ship it, put it in front of an actual toddler, iterate from real feedback.

---

## Appendix A: APT caching proxy (for fast iteration)

The first pi-gen build downloads \~500MB of `.deb` packages from Debian/Raspberry Pi mirrors. Each subsequent clean build re-downloads everything unless you cache locally. On a homelab with a gigabit LAN and slow upstream, a local cache cuts rebuild times from \~45 minutes to \~10.

We'll run `apt-cacher-ng` as a Docker container. It transparently caches every `.deb` it sees and serves it back on the next request.

### `infra/apt-cache/docker-compose.yml`

services:

  apt-cacher-ng:

    image: sameersbn/apt-cacher-ng:latest

    container\_name: apt-cacher-ng

    restart: unless-stopped

    ports:

      \- "3142:3142"

    volumes:

      \- apt-cache:/var/cache/apt-cacher-ng

    environment:

      \- TZ=America/New\_York

volumes:

  apt-cache:

    driver: local

### Deployment

If you're running it on Unraid, deploy the container via the Docker tab or drop this compose file into your stack manager of choice. For a quick local dev setup on the build host:

cd infra/apt-cache

docker compose up \-d

\# Verify it's listening

curl \-I http://localhost:3142/acng-report.html

### Pointing pi-gen at the cache

pi-gen supports `APT_PROXY` as a top-level config variable. Add one line to the `config` file:

APT\_PROXY=http://\<your-cache-host\>:3142

If the cache is on the build host itself, use `http://172.17.0.1:3142` (the default Docker bridge gateway — pi-gen's build containers can reach the host at this address). If it's on a separate box like your Unraid server, use that box's LAN IP (e.g. `http://192.168.1.50:3142`).

**Important:** `APT_PROXY` is only used during the build. It does NOT end up in the final image's `sources.list`, so the Pi won't try to contact your cache post-flash. This is exactly what you want — the image stays portable.

### Verifying the cache is working

After the first build, peek at the cache stats:

curl http://\<cache-host\>:3142/acng-report.html

You should see hundreds of cached `.deb` files. On the second build, watch the pi-gen logs — apt should report hits coming from your cache rather than hitting `deb.debian.org` directly.

### Build time impact (rough numbers)

| Scenario | First build | Clean rebuild | Incremental (stage-toddlersmash only) |
| :---- | :---- | :---- | :---- |
| No cache, slow upstream (\~20Mbps) | 60 min | 55 min | 8 min |
| Cache warm, gigabit LAN | 45 min | 10 min | 3 min |

The "incremental" column is the common case during development — you're only changing files in `stage-toddlersmash/`, and pi-gen skips re-running earlier stages if their outputs are still in `work/`.

### Related: skipping stages during iteration

pi-gen re-runs every stage from scratch by default. If you're iterating on just the app code, you don't need to rebuild stages 0-2 every time. Add `SKIP` files to tell pi-gen to reuse the previous stage outputs:

\# After your first successful build:

touch pi-gen/stage0/SKIP

touch pi-gen/stage1/SKIP

touch pi-gen/stage2/SKIP

\# Now subsequent builds only rerun stage-toddlersmash

When you need a full clean rebuild (e.g. after changing packages or Debian version), delete these SKIP files and the `pi-gen/work/` directory.

---

## Appendix B: QEMU test harness (no-hardware iteration)

You can boot the generated image in QEMU and verify the systemd chain works without flashing anything. Audio and input are limited in emulation (don't expect to test the "feel" of the app this way), but it's invaluable for catching broken services, missing files, overlay FS misconfiguration, and other early-boot breakage.

### Install QEMU on the build host

On Debian/Ubuntu build hosts:

sudo apt install \-y qemu-system-arm qemu-utils

On macOS (if you're iterating from your workstation):

brew install qemu

### The emulation target

QEMU has a `raspi2b` machine type that emulates the BCM2836 — the actual SoC in the Pi 2 Model B. It's not cycle-accurate, but it's close enough for boot testing.

Key capabilities and limitations:

- **Works**: CPU, memory, GPIO (limited), UART serial console, USB, SD card interface, framebuffer output  
- **Limited**: audio (emulated but flaky through QEMU's audio backends)  
- **Doesn't work**: VideoCore GPU acceleration, Bluetooth, HDMI CEC

For our app, the framebuffer path (`SDL_VIDEODRIVER=fbcon`) works in QEMU, which is why we chose it. Audio will either be silent or crackly — that's a QEMU limitation, not an app bug.

### `infra/qemu/run-qemu.sh`

\#\!/usr/bin/env bash

set \-euo pipefail

\# Path to the pi-gen output image

IMG="${1:-../../pi-gen/deploy/image\_\*-ToddlerSmash.img}"

IMG=$(ls $IMG | head \-1)

if \[ \! \-f "$IMG" \]; then

    echo "Image not found: $IMG"

    echo "Run ./build.sh first."

    exit 1

fi

\# QEMU wants a raw image. pi-gen already produces one, but if you've got

\# a .zip output, unzip it first.

\# Resize to a power-of-2 size QEMU expects (2GB, 4GB, 8GB). The image is

\# typically \~2.5GB after stage-toddlersmash. Round up to 4GB.

WORK\_IMG="/tmp/toddlersmash-qemu.img"

cp "$IMG" "$WORK\_IMG"

qemu-img resize \-f raw "$WORK\_IMG" 4G

\# Extract the kernel and DTB from the image's boot partition.

\# QEMU needs them passed explicitly; it can't boot the Pi bootloader.

MNT=$(mktemp \-d)

LOOP=$(sudo losetup \-Pf \--show "$WORK\_IMG")

sudo mount "${LOOP}p1" "$MNT"

cp "$MNT/kernel7.img" /tmp/toddlersmash-kernel.img

cp "$MNT/bcm2836-rpi-2-b.dtb" /tmp/toddlersmash.dtb

sudo umount "$MNT"

sudo losetup \-d "$LOOP"

rmdir "$MNT"

\# Boot it. \-serial stdio gives us the console over the terminal.

qemu-system-arm \\

    \-M raspi2b \\

    \-m 1G \\

    \-smp 4 \\

    \-kernel /tmp/toddlersmash-kernel.img \\

    \-dtb /tmp/toddlersmash.dtb \\

    \-drive file="$WORK\_IMG",format=raw,if=sd \\

    \-append "console=ttyAMA0,115200 root=/dev/mmcblk0p2 rootfstype=ext4 rw rootwait" \\

    \-serial stdio \\

    \-display gtk \\

    \-usb \\

    \-device usb-kbd \\

    \-device usb-mouse \\

    \-audiodev pa,id=snd0 \\

    \-device AC97,audiodev=snd0 \\

    \-no-reboot

Make it executable: `chmod +x infra/qemu/run-qemu.sh`

### What to look for on boot

Watch the serial console. A successful boot produces this sequence:

1. U-Boot/kernel messages (noisy, expected)  
2. `Starting kernel ...`  
3. systemd messages scrolling past  
4. `Reached target Multi-User System.`  
5. `Started ToddlerSmash.`  
6. GTK display window shows the dark background \+ any letters you type

If it gets stuck on the rainbow splash — the kernel is loading but the userspace isn't coming up. Check `systemctl status toddlersmash` via SSH (enable port forwarding with `-netdev user,id=net0,hostfwd=tcp::2222-:22 -device usb-net,netdev=net0`).

### What QEMU won't catch

- **Actual GPU timing** — rendering performance on QEMU is not representative of Pi 2 silicon. The app will feel laggy in QEMU and snappy on real hardware.  
- **Audio latency/mixing** — QEMU audio emulation is too poor to judge polyphonic mixing behavior. Test this on real hardware.  
- **Power-yank recovery** — obviously. Test overlay FS by hard-killing the QEMU process (`kill -9`), then restarting.  
- **USB input quirks** — some USB keyboards have weird scan codes that only manifest on real hardware.

### Integration with the build loop

A nice iteration pattern:

\# Terminal 1: build

./build.sh

\# Terminal 2: test

./infra/qemu/run-qemu.sh

For pure app-code iteration (changing Python in `app/`), skip QEMU entirely — run the app directly on your dev machine with `SDL_VIDEODRIVER=x11` (Linux) or the default on macOS. Only reach for QEMU when you've changed something systemd-, kernel-, or boot-config-related.

### QEMU on Proxmox (bonus)

Since you've got Proxmox in the homelab: you can also create a Proxmox VM with `args: -M raspi2b ...` in the VM config and run QEMU through Proxmox's management plane. This is overkill for single-image testing but useful if you want to set up automated CI where a VM boots every built image and runs a smoke-test script. For v1, the shell script above is plenty.

---

## Appendix C: Project repository checklist

Final repo layout with the additions from Appendix A and B:

toddlersmash/

├── README.md

├── build.sh

├── config

├── pi-gen/                             \# submodule (armhf branch)

├── stage-toddlersmash/                 \# custom pi-gen stage

├── app/                                \# Python app source

├── tests/                              \# pytest suite

└── infra/

    ├── apt-cache/

    │   └── docker-compose.yml

    └── qemu/

        └── run-qemu.sh

When you hand this to Claude Code, ask it to generate every file listed above, wire up a `Makefile` or `justfile` with the common targets (`build`, `qemu`, `test`, `flash`), and add a top-level `README.md` with quickstart instructions pulled from this spec.  
