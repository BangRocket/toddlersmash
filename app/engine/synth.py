"""Programmatic sound generation using numpy + pygame. No external assets required."""
import numpy as np
import pygame


def generate_note(freq: float, duration_ms: int = 400, volume: float = 0.5) -> pygame.mixer.Sound:
    """Generate a pleasant marimba-ish note via additive synthesis + ADSR envelope."""
    sample_rate = 44100
    samples = int(sample_rate * duration_ms / 1000)
    t = np.linspace(0, duration_ms / 1000, samples, endpoint=False)

    # Fundamental + a couple of harmonics weighted toward soft timbres
    wave = (
        1.00 * np.sin(2 * np.pi * freq * t)
        + 0.30 * np.sin(2 * np.pi * 2 * freq * t)
        + 0.15 * np.sin(2 * np.pi * 3 * freq * t)
    )

    # ADSR: fast attack, quick decay, no sustain, exponential release
    attack = int(samples * 0.02)
    decay = int(samples * 0.15)
    release = samples - attack - decay
    env = np.concatenate([
        np.linspace(0, 1, attack),
        np.linspace(1, 0.6, decay),
        0.6 * np.exp(-np.linspace(0, 5, release)),
    ])
    wave = wave * env * volume

    # Convert to 16-bit stereo
    audio = np.int16(wave * 32767)
    stereo = np.column_stack([audio, audio])
    return pygame.sndarray.make_sound(stereo)


def generate_pop(volume: float = 0.6) -> pygame.mixer.Sound:
    """A short cartoon 'pop' — noise burst with fast pitched sweep."""
    sample_rate = 44100
    duration_ms = 120
    samples = int(sample_rate * duration_ms / 1000)
    t = np.linspace(0, duration_ms / 1000, samples, endpoint=False)
    freq_sweep = 800 * np.exp(-t * 25) + 200
    wave = np.sin(2 * np.pi * freq_sweep * t)
    noise = (np.random.rand(samples) - 0.5) * 0.3
    env = np.exp(-t * 30)
    wave = (wave + noise) * env * volume
    audio = np.int16(wave * 32767)
    stereo = np.column_stack([audio, audio])
    return pygame.sndarray.make_sound(stereo)
