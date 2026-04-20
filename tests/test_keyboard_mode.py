"""Tests for KeyboardMode — covers event -> state transitions, not rendering."""
from unittest.mock import MagicMock

import pygame

from app.engine.asset_bank import AssetBank
from app.modes.keyboard import KeyboardMode


def _make_mode(tmp_path):
    (tmp_path / "sounds").mkdir()
    (tmp_path / "sprites").mkdir()
    bank = AssetBank(str(tmp_path))
    bank.load_all()
    screen = pygame.Surface((800, 600))
    return KeyboardMode(screen, bank)


def test_alphanumeric_keydown_spawns_a_thing(tmp_path):
    m = _make_mode(tmp_path)
    evt = pygame.event.Event(pygame.KEYDOWN, {"unicode": "a", "key": pygame.K_a, "mod": 0})
    m.handle_events([evt])
    assert len(m.things) == 1


def test_non_alphanumeric_is_ignored(tmp_path):
    m = _make_mode(tmp_path)
    evt = pygame.event.Event(pygame.KEYDOWN, {"unicode": "!", "key": pygame.K_EXCLAIM, "mod": 0})
    m.handle_events([evt])
    assert len(m.things) == 0


def test_mouse_click_spawns_at_position(tmp_path):
    m = _make_mode(tmp_path)
    evt = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": (400, 300), "button": 1})
    m.handle_events([evt])
    assert len(m.things) == 1


def test_update_expires_old_things(tmp_path):
    m = _make_mode(tmp_path)
    evt = pygame.event.Event(pygame.KEYDOWN, {"unicode": "a", "key": pygame.K_a, "mod": 0})
    m.handle_events([evt])
    assert len(m.things) == 1
    # Advance 3 seconds — default life is 2000ms
    m.update(3000)
    assert len(m.things) == 0
