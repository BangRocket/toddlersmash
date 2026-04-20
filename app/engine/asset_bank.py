"""Load sounds and sprites, with programmatic fallback via synth."""
from pathlib import Path

import pygame

from .synth import generate_note, generate_pop


class AssetBank:
    def __init__(self, root: str):
        self.root = Path(root)
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.sprites: dict[str, pygame.Surface] = {}
        self._fallback_pop: pygame.mixer.Sound | None = None

    def load_all(self) -> None:
        """Load every WAV in sounds/ and PNG in sprites/. Missing files synthesized."""
        sounds_dir = self.root / "sounds"
        if sounds_dir.exists():
            for wav in sounds_dir.glob("*.wav"):
                try:
                    self.sounds[wav.stem] = pygame.mixer.Sound(str(wav))
                except pygame.error:
                    pass
        # Always have a fallback pop available
        self._fallback_pop = generate_pop()
        # Ensure every alphanumeric key has at least a synthesized note
        notes = "abcdefghijklmnopqrstuvwxyz0123456789"
        for i, ch in enumerate(notes):
            key = f"key_{ch}"
            if key not in self.sounds:
                # Map letters to a gentle pentatonic scale
                freq = 220.0 * (2 ** ((i % 24) / 12))
                self.sounds[key] = generate_note(freq, duration_ms=400)

    def get_sound(self, name: str) -> pygame.mixer.Sound:
        return self.sounds.get(name) or self._fallback_pop

    def get_sprite(self, name: str) -> pygame.Surface | None:
        return self.sprites.get(name)
