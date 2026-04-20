#!/usr/bin/env python3
"""ToddlerSmash main entry point."""
import os
import sys

import pygame

# Environment setup must happen before pygame.init()
os.environ.setdefault("SDL_VIDEODRIVER", "fbcon")
os.environ.setdefault("SDL_FBDEV", "/dev/fb0")
os.environ.setdefault("SDL_AUDIODRIVER", "alsa")
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

from engine.asset_bank import AssetBank
from engine.mode_manager import ModeManager
from engine.parent_hotkey import ParentHotkey
from modes.keyboard import KeyboardMode
from modes.mouse import MouseMode
from modes.piano import PianoMode
from modes.paint import PaintMode


def main() -> int:
    pygame.init()
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    pygame.mixer.set_num_channels(32)

    flags = pygame.FULLSCREEN | pygame.DOUBLEBUF | pygame.HWSURFACE
    screen = pygame.display.set_mode((0, 0), flags)
    pygame.display.set_caption("ToddlerSmash")
    pygame.mouse.set_visible(True)

    assets = AssetBank("/opt/toddlersmash/assets")
    assets.load_all()

    manager = ModeManager(screen, assets)
    manager.register("keyboard", KeyboardMode)
    manager.register("mouse", MouseMode)
    manager.register("piano", PianoMode)
    manager.register("paint", PaintMode)
    manager.switch_to("keyboard")  # v1 starts here

    hotkey = ParentHotkey(hold_ms=2000)
    clock = pygame.time.Clock()
    running = True

    while running:
        dt = clock.tick(60)
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                running = False
        if hotkey.update(dt, pygame.key.get_mods()):
            action = manager.show_parent_menu()
            if action == "quit":
                running = False

        manager.handle_events(events)
        manager.update(dt)
        manager.draw()
        pygame.display.flip()

    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
