"""Hold Ctrl+Shift+Alt for 2 full seconds to break out."""
import pygame


class ParentHotkey:
    def __init__(self, hold_ms: int = 2000):
        self.hold_ms = hold_ms
        self.elapsed = 0

    def update(self, dt_ms: int, mods: int) -> bool:
        """Returns True once, when the hotkey has been held long enough."""
        all_held = (
            (mods & pygame.KMOD_CTRL)
            and (mods & pygame.KMOD_SHIFT)
            and (mods & pygame.KMOD_ALT)
        )
        if all_held:
            self.elapsed += dt_ms
            if self.elapsed >= self.hold_ms:
                self.elapsed = 0
                return True
        else:
            self.elapsed = 0
        return False
