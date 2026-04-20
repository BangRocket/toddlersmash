"""Tests for AssetBank — focus on synth fallback behavior."""
from pathlib import Path

import pygame

from app.engine.asset_bank import AssetBank


def test_load_all_populates_alphanumeric_synth_fallbacks(tmp_path: Path):
    (tmp_path / "sounds").mkdir()
    (tmp_path / "sprites").mkdir()
    bank = AssetBank(str(tmp_path))
    bank.load_all()

    for ch in "abcdefghijklmnopqrstuvwxyz0123456789":
        sound = bank.get_sound(f"key_{ch}")
        assert sound is not None
        assert isinstance(sound, pygame.mixer.Sound)


def test_get_sound_unknown_returns_fallback_pop(tmp_path: Path):
    (tmp_path / "sounds").mkdir()
    (tmp_path / "sprites").mkdir()
    bank = AssetBank(str(tmp_path))
    bank.load_all()

    # Unknown key should fall back to the synthesized pop (never None)
    assert bank.get_sound("nonsense_key") is not None


def test_get_sprite_unknown_returns_none(tmp_path: Path):
    (tmp_path / "sounds").mkdir()
    (tmp_path / "sprites").mkdir()
    bank = AssetBank(str(tmp_path))
    bank.load_all()
    assert bank.get_sprite("nope") is None
