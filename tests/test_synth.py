"""Tests for programmatic sound generation."""
from app.engine.synth import generate_note, generate_pop


def test_generate_note_returns_sound():
    s = generate_note(440.0, duration_ms=200)
    # pygame Sound length is in seconds; 200ms -> ~0.2s (allow tolerance)
    assert s.get_length() > 0.15
    assert s.get_length() < 0.25


def test_generate_pop_returns_sound():
    s = generate_pop()
    assert s.get_length() > 0.05
