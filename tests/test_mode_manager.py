"""Tests for ModeManager. Parent menu is not unit-tested (blocks on pygame events)."""
from unittest.mock import MagicMock

import pygame

from app.engine.mode_manager import ModeManager


class RecordingMode:
    def __init__(self, screen, assets):
        self.screen = screen
        self.assets = assets
        self.events_seen = []
        self.updates = []
        self.draws = 0

    def handle_events(self, events):
        self.events_seen.append(list(events))

    def update(self, dt):
        self.updates.append(dt)

    def draw(self):
        self.draws += 1


def _make_manager():
    screen = pygame.Surface((320, 240))
    assets = MagicMock()
    return ModeManager(screen, assets)


def test_switch_to_unknown_mode_is_noop():
    m = _make_manager()
    m.switch_to("does-not-exist")
    # No current mode yet; handle_events/update/draw must not raise
    m.handle_events([])
    m.update(16)
    m.draw()


def test_register_and_switch_instantiates_mode():
    m = _make_manager()
    m.register("rec", RecordingMode)
    m.switch_to("rec")
    m.handle_events(["evt"])
    m.update(16)
    m.draw()
    assert m._current.__class__ is RecordingMode
    assert m._current.events_seen == [["evt"]]
    assert m._current.updates == [16]
    assert m._current.draws == 1


def test_switch_to_replaces_current_mode():
    m = _make_manager()
    m.register("a", RecordingMode)
    m.register("b", RecordingMode)
    m.switch_to("a")
    first = m._current
    m.switch_to("b")
    assert m._current is not first
    assert m._current_name == "b"
