"""Keyboard mode — press a key, get a big colored letter and a sound."""
import random

import pygame

from .base import BaseMode

COLORS = [
    (255, 89, 94),
    (255, 202, 58),
    (138, 201, 38),
    (25, 130, 196),
    (106, 76, 147),
    (255, 120, 200),
]


class KeyboardMode(BaseMode):
    def __init__(self, screen, assets):
        super().__init__(screen, assets)
        self.font = pygame.font.Font(None, 500)
        self.things: list[list] = []  # [surface, x, y, life_ms, initial_life]

    def handle_events(self, events) -> None:
        for event in events:
            if event.type == pygame.KEYDOWN:
                ch = event.unicode.lower()
                if ch and ch.isalnum() and len(ch) == 1:
                    self._spawn_letter(ch)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self.assets.get_sound("key_a").play()  # any pop will do
                self._spawn_letter("*", pos=event.pos)

    def _spawn_letter(self, ch: str, pos=None) -> None:
        sound = self.assets.get_sound(f"key_{ch}")
        if sound:
            # Randomize pitch ±10% so repeats don't sound mechanical
            channel = pygame.mixer.find_channel(force=True)
            channel.play(sound)
        color = random.choice(COLORS)
        surf = self.font.render(ch.upper(), True, color)
        if pos:
            x = max(0, min(self.width - surf.get_width(), pos[0] - surf.get_width() // 2))
            y = max(0, min(self.height - surf.get_height(), pos[1] - surf.get_height() // 2))
        else:
            x = random.randint(0, max(1, self.width - surf.get_width()))
            y = random.randint(0, max(1, self.height - surf.get_height()))
        life = 2000
        self.things.append([surf, x, y, life, life])

    def update(self, dt: int) -> None:
        alive = []
        for t in self.things:
            t[3] -= dt
            if t[3] > 0:
                alive.append(t)
        self.things = alive

    def draw(self) -> None:
        self.screen.fill((20, 20, 30))
        for surf, x, y, life, initial in self.things:
            alpha = max(0, min(255, int((life / initial) * 255)))
            surf.set_alpha(alpha)
            self.screen.blit(surf, (x, y))
