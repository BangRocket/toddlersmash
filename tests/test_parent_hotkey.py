"""Tests for the parent-hotkey hold detector."""
import pygame

from app.engine.parent_hotkey import ParentHotkey


def test_hotkey_requires_all_three_mods():
    h = ParentHotkey(hold_ms=1000)
    # Only Ctrl — should not trigger
    for _ in range(20):
        assert h.update(100, pygame.KMOD_CTRL) is False


def test_hotkey_triggers_after_hold():
    h = ParentHotkey(hold_ms=1000)
    all_mods = pygame.KMOD_CTRL | pygame.KMOD_SHIFT | pygame.KMOD_ALT
    triggered = False
    for _ in range(12):
        if h.update(100, all_mods):
            triggered = True
            break
    assert triggered


def test_hotkey_resets_on_release():
    h = ParentHotkey(hold_ms=1000)
    all_mods = pygame.KMOD_CTRL | pygame.KMOD_SHIFT | pygame.KMOD_ALT
    h.update(500, all_mods)
    h.update(100, 0)  # Released
    # Now holding again — should need another full second
    for _ in range(8):
        assert h.update(100, all_mods) is False
