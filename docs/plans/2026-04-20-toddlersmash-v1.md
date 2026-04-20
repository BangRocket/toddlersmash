# ToddlerSmash v1 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a flashable Raspberry Pi 2 `.img` that boots directly into a toddler-proof pygame "smasher" app, plus the full Python app (v1: keyboard mode polished, other modes stubbed) and a reproducible pi-gen-based build pipeline.

**Architecture:** Two decoupled halves. (1) A pure-Python pygame app in `app/` with a mode-based engine, unit-tested with a dummy SDL driver on the build host. (2) A pi-gen custom stage (`stage-toddlersmash/`) that installs the app into a Raspberry Pi OS Lite armhf/Bookworm base image, sets up a systemd unit for auto-launch on tty1, masks other TTYs, and enables an overlay filesystem for power-yank resilience. `build.sh` wires them together and drives pi-gen's Docker build. Optional `infra/` adds an apt-cacher-ng proxy (faster rebuilds) and a QEMU raspi2b harness (no-hardware boot testing).

**Tech Stack:** Python 3.11, pygame 2.x, NumPy, pytest, pi-gen (RPi-Distro/pi-gen, `arm` branch, Bookworm), systemd, raspi-config overlay FS, Docker (for pi-gen build host), qemu-system-arm (optional), apt-cacher-ng (optional).

**Reference spec:** `docs/toddlersmash-spec.md`. All code below is transcribed verbatim from the spec unless noted as "plan addition"; do not rewrite or "improve" it without asking Joshua first.

**Build-host split:** Dev + unit tests (Phases 0–10) run on the macOS workstation. The pi-gen image build and QEMU smoke (Phase 11) run on the Debian VM `mypalclarissa` (user `heidornj`). Push the repo via `git` to that VM before Phase 11.

**Known spec quirks the executor must NOT silently fix:**
- `KeyboardMode.handle_events` plays `key_a` for every mouse click (by design per spec).
- `_spawn_letter` has a comment about "pitch randomization ±10%" but only randomizes color. Keep as-is.
- `cmdline.txt` in the spec hardcodes `root=PARTUUID=PLACEHOLDER`. pi-gen may or may not substitute this during the copy in our stage. Task 7.5 includes a verification step and a fallback to pi-gen's `stage1/01-sys-tweaks/files/cmdline.txt` template if substitution does not happen.
- `stage-toddlersmash` appears in `config`'s `STAGE_LIST` but is injected into `pi-gen/` via a symlink from `build.sh`. Both are required; the symlink is how pi-gen actually finds the stage dir.

---

## Task order at a glance

| Phase | What | TDD? |
|-------|------|------|
| 0 | Repo bootstrap (git, scaffolding, pyproject, pytest conftest) | n/a |
| 1 | `engine/synth.py` — programmatic sound gen | yes |
| 2 | `engine/parent_hotkey.py` — 3-mod hold detector | yes |
| 3 | `engine/mode_manager.py` — mode registry + parent menu | partial |
| 4 | `engine/asset_bank.py` — load WAVs + synth fallbacks | yes |
| 5 | `modes/base.py` + `keyboard.py` + mouse/piano/paint stubs | partial |
| 6 | `app/main.py` — integration entry point | manual run |
| 7 | pi-gen: `config`, stage dirs, systemd unit, boot config | build-verified |
| 8 | `build.sh` — top-level build driver | shell-lint |
| 9 | `infra/apt-cache/` + `infra/qemu/` | verified |
| 10 | `README.md` + `justfile` | review |
| 11 | First full image build + QEMU smoke + on-device smoke | end-to-end |

Commit after every phase. Individual tasks also commit where noted.

---

## Phase 0: Repo bootstrap

### Task 0.1: Initialize git and make the first commit

**Files:**
- Create: `.gitignore`
- Create: `README.md` (stub)

**Step 1: Init repo**

```bash
cd /Users/heidornj/Code/toddlersmash
git init -b main
```

Expected: `Initialized empty Git repository in /Users/heidornj/Code/toddlersmash/.git/`

**Step 2: Write `.gitignore`**

```gitignore
# Python
__pycache__/
*.py[cod]
*.egg-info/
.pytest_cache/
.venv/
venv/

# pi-gen artifacts (large)
pi-gen/
!pi-gen/.gitkeep

# Build outputs
*.img
*.zip
deploy/

# OS / editor
.DS_Store
.idea/
.vscode/
*.swp

# QEMU scratch
/tmp/toddlersmash-*
```

**Step 3: Write `README.md` (stub — filled in at Task 10.1)**

```markdown
# ToddlerSmash

A Raspberry Pi 2 appliance image that boots directly into a toddler-proof
pygame "smasher" app. See `docs/toddlersmash-spec.md` for the full spec
and `docs/plans/` for implementation plans.

Quickstart: see Task 10.1 (filled in during build).
```

**Step 4: First commit**

```bash
git add .gitignore README.md docs/toddlersmash-spec.md docs/plans/2026-04-20-toddlersmash-v1.md
git commit -m "chore: initial commit with spec and v1 plan"
```

Expected: commit succeeds, working tree clean.

### Task 0.2: Create directory scaffolding

**Files (create empty or with placeholders):**
- `app/__init__.py`
- `app/engine/__init__.py`
- `app/modes/__init__.py`
- `app/assets/sounds/.gitkeep`
- `app/assets/sprites/.gitkeep`
- `app/tools/__init__.py`
- `tests/__init__.py`
- `stage-toddlersmash/00-install-app/files/opt/toddlersmash/.gitkeep`
- `stage-toddlersmash/00-install-app/files/etc/systemd/system/.gitkeep`
- `stage-toddlersmash/00-install-app/files/boot/firmware/.gitkeep`
- `stage-toddlersmash/01-harden/.gitkeep`
- `infra/apt-cache/.gitkeep`
- `infra/qemu/.gitkeep`

**Step 1: Make directories**

```bash
mkdir -p app/engine app/modes app/assets/sounds app/assets/sprites app/tools
mkdir -p tests
mkdir -p stage-toddlersmash/00-install-app/files/opt/toddlersmash
mkdir -p stage-toddlersmash/00-install-app/files/etc/systemd/system
mkdir -p stage-toddlersmash/00-install-app/files/boot/firmware
mkdir -p stage-toddlersmash/01-harden
mkdir -p infra/apt-cache infra/qemu
```

**Step 2: Create empty `__init__.py` files**

```bash
touch app/__init__.py app/engine/__init__.py app/modes/__init__.py
touch app/tools/__init__.py tests/__init__.py
touch app/assets/sounds/.gitkeep app/assets/sprites/.gitkeep
touch stage-toddlersmash/00-install-app/files/opt/toddlersmash/.gitkeep
touch stage-toddlersmash/00-install-app/files/etc/systemd/system/.gitkeep
touch stage-toddlersmash/00-install-app/files/boot/firmware/.gitkeep
touch stage-toddlersmash/01-harden/.gitkeep
touch infra/apt-cache/.gitkeep infra/qemu/.gitkeep
```

**Step 3: Commit**

```bash
git add app tests stage-toddlersmash infra
git commit -m "chore: scaffold project directories"
```

### Task 0.3: Python dev env + pytest config

**Files:**
- Create: `pyproject.toml`
- Create: `requirements-dev.txt`
- Create: `tests/conftest.py`

**Step 1: Write `pyproject.toml`**

```toml
[project]
name = "toddlersmash"
version = "0.1.0"
description = "Toddler-proof pygame smasher for Raspberry Pi 2"
requires-python = ">=3.11"
dependencies = [
    "pygame>=2.5",
    "numpy>=1.24",
]

[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
where = ["."]
include = ["app*"]

[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
addopts = "-v"
```

**Step 2: Write `requirements-dev.txt`**

```
pygame>=2.5
numpy>=1.24
pytest>=8.0
```

**Step 3: Write `tests/conftest.py`** (plan addition — centralizes the dummy driver setup the spec sprinkles through test files)

```python
"""Shared pytest setup: force SDL into headless/dummy mode before pygame imports."""
import os

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame  # noqa: E402

pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()
```

**Step 4: Create + activate a venv, install deps**

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

Expected: `pygame` and `numpy` install cleanly. On macOS arm64 this works via wheels.

**Step 5: Verify pytest runs and finds zero tests**

```bash
pytest
```

Expected: `collected 0 items` — confirms pythonpath + testpaths are wired up.

**Step 6: Commit**

```bash
git add pyproject.toml requirements-dev.txt tests/conftest.py
git commit -m "chore: add pyproject, dev deps, pytest conftest"
```

---

## Phase 1: `engine/synth.py` (TDD)

### Task 1.1: Failing test for `generate_note`

**Files:**
- Create: `tests/test_synth.py`

**Step 1: Write test**

```python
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
```

**Step 2: Run to verify failure**

```bash
pytest tests/test_synth.py -v
```

Expected: `ModuleNotFoundError: No module named 'app.engine.synth'` (collection error). This is the "red" state.

### Task 1.2: Implement `synth.py`

**Files:**
- Create: `app/engine/synth.py`

**Step 1: Write implementation (verbatim from spec)**

```python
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
```

**Step 2: Run tests**

```bash
pytest tests/test_synth.py -v
```

Expected: `2 passed`.

**Step 3: Commit**

```bash
git add app/engine/synth.py tests/test_synth.py
git commit -m "feat(engine): add synth.generate_note and generate_pop with tests"
```

---

## Phase 2: `engine/parent_hotkey.py` (TDD)

### Task 2.1: Failing tests

**Files:**
- Create: `tests/test_parent_hotkey.py`

**Step 1: Write tests (verbatim from spec)**

```python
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
```

**Step 2: Run to verify failure**

```bash
pytest tests/test_parent_hotkey.py -v
```

Expected: `ModuleNotFoundError: No module named 'app.engine.parent_hotkey'`.

### Task 2.2: Implement `parent_hotkey.py`

**Files:**
- Create: `app/engine/parent_hotkey.py`

**Step 1: Implementation (verbatim from spec)**

```python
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
```

**Step 2: Run tests**

```bash
pytest tests/test_parent_hotkey.py -v
```

Expected: `3 passed`.

**Step 3: Commit**

```bash
git add app/engine/parent_hotkey.py tests/test_parent_hotkey.py
git commit -m "feat(engine): add ParentHotkey 3-mod hold detector with tests"
```

---

## Phase 3: `engine/mode_manager.py`

### Task 3.1: Failing tests for register / switch / forwarding

**Files:**
- Create: `tests/test_mode_manager.py`

**Step 1: Write tests (plan addition — spec only names the file, not its tests; these cover the non-UI surface)**

```python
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
```

**Step 2: Run to verify failure**

```bash
pytest tests/test_mode_manager.py -v
```

Expected: `ModuleNotFoundError: No module named 'app.engine.mode_manager'`.

### Task 3.2: Implement `mode_manager.py`

**Files:**
- Create: `app/engine/mode_manager.py`

**Step 1: Implementation (verbatim from spec)**

```python
"""Holds the current mode, handles mode switching and parent menu."""
import pygame


class ModeManager:
    def __init__(self, screen: pygame.Surface, assets):
        self.screen = screen
        self.assets = assets
        self._mode_classes: dict = {}
        self._current = None
        self._current_name = None

    def register(self, name: str, mode_cls) -> None:
        self._mode_classes[name] = mode_cls

    def switch_to(self, name: str) -> None:
        if name not in self._mode_classes:
            return
        self._current = self._mode_classes[name](self.screen, self.assets)
        self._current_name = name

    def handle_events(self, events) -> None:
        if self._current:
            self._current.handle_events(events)

    def update(self, dt: int) -> None:
        if self._current:
            self._current.update(dt)

    def draw(self) -> None:
        if self._current:
            self._current.draw()

    def show_parent_menu(self) -> str:
        """Block and show a simple mode-picker. Returns action string."""
        font = pygame.font.Font(None, 72)
        small = pygame.font.Font(None, 36)
        options = list(self._mode_classes.keys()) + ["quit"]
        selected = 0
        clock = pygame.time.Clock()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return "resume"
                    if event.key in (pygame.K_UP, pygame.K_k):
                        selected = (selected - 1) % len(options)
                    if event.key in (pygame.K_DOWN, pygame.K_j):
                        selected = (selected + 1) % len(options)
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        choice = options[selected]
                        if choice == "quit":
                            return "quit"
                        self.switch_to(choice)
                        return "resume"
            self.screen.fill((30, 30, 40))
            title = font.render("Parent Menu", True, (255, 255, 255))
            self.screen.blit(title, (50, 50))
            hint = small.render("Up/Down to move, Enter to select, Esc to resume", True, (180, 180, 180))
            self.screen.blit(hint, (50, 130))
            for i, opt in enumerate(options):
                color = (255, 220, 80) if i == selected else (200, 200, 200)
                label = font.render(opt, True, color)
                self.screen.blit(label, (80, 200 + i * 80))
            pygame.display.flip()
            clock.tick(30)
```

**Step 2: Run tests**

```bash
pytest tests/test_mode_manager.py -v
```

Expected: `3 passed`.

**Step 3: Commit**

```bash
git add app/engine/mode_manager.py tests/test_mode_manager.py
git commit -m "feat(engine): add ModeManager with register/switch and parent menu"
```

---

## Phase 4: `engine/asset_bank.py`

### Task 4.1: Failing test for synth-fallback population

**Files:**
- Create: `tests/test_asset_bank.py`

**Step 1: Write tests (plan addition)**

```python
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
```

**Step 2: Run to verify failure**

```bash
pytest tests/test_asset_bank.py -v
```

Expected: `ModuleNotFoundError: No module named 'app.engine.asset_bank'`.

### Task 4.2: Implement `asset_bank.py`

**Files:**
- Create: `app/engine/asset_bank.py`

**Step 1: Implementation (verbatim from spec)**

```python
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
```

**Step 2: Run tests**

```bash
pytest tests/test_asset_bank.py -v
```

Expected: `3 passed`.

**Step 3: Run full suite to make sure nothing regressed**

```bash
pytest
```

Expected: `8 passed` (2 synth + 3 hotkey + 3 mode_manager + 3 asset_bank = 11 actually).  
Correction for executor: expect `11 passed`.

**Step 4: Commit**

```bash
git add app/engine/asset_bank.py tests/test_asset_bank.py
git commit -m "feat(engine): add AssetBank with synth fallbacks and tests"
```

---

## Phase 5: Modes (`base.py`, `keyboard.py`, stubs)

### Task 5.1: `modes/base.py`

**Files:**
- Create: `app/modes/base.py`

**Step 1: Implementation (verbatim from spec)**

```python
"""Base class for all modes."""
import pygame


class BaseMode:
    def __init__(self, screen: pygame.Surface, assets):
        self.screen = screen
        self.assets = assets
        self.width, self.height = screen.get_size()

    def handle_events(self, events) -> None:
        pass

    def update(self, dt: int) -> None:
        pass

    def draw(self) -> None:
        pass
```

**Step 2: Commit**

```bash
git add app/modes/base.py
git commit -m "feat(modes): add BaseMode"
```

### Task 5.2: Keyboard mode — failing test

**Files:**
- Create: `tests/test_keyboard_mode.py`

**Step 1: Write test (plan addition — covers the non-rendering side of the mode)**

```python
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
```

**Step 2: Run to verify failure**

```bash
pytest tests/test_keyboard_mode.py -v
```

Expected: `ModuleNotFoundError: No module named 'app.modes.keyboard'`.

### Task 5.3: Implement `modes/keyboard.py`

**Files:**
- Create: `app/modes/keyboard.py`

**Step 1: Implementation (verbatim from spec)**

```python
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
```

**Step 2: Run tests**

```bash
pytest tests/test_keyboard_mode.py -v
```

Expected: `4 passed`.

**Step 3: Commit**

```bash
git add app/modes/keyboard.py tests/test_keyboard_mode.py
git commit -m "feat(modes): add KeyboardMode with tests"
```

### Task 5.4: Mouse/Piano/Paint stubs

**Files:**
- Create: `app/modes/mouse.py`
- Create: `app/modes/piano.py`
- Create: `app/modes/paint.py`

**Step 1: Write `mouse.py` (verbatim from spec example)**

```python
"""Mouse mode — placeholder for v1."""
import pygame

from .base import BaseMode


class MouseMode(BaseMode):
    def __init__(self, screen, assets):
        super().__init__(screen, assets)
        self.font = pygame.font.Font(None, 96)

    def draw(self) -> None:
        self.screen.fill((40, 20, 30))
        label = self.font.render("Mouse mode (coming soon)", True, (255, 255, 255))
        rect = label.get_rect(center=(self.width // 2, self.height // 2))
        self.screen.blit(label, rect)
```

**Step 2: Write `piano.py` (plan addition — same stub pattern)**

```python
"""Piano mode — placeholder for v1."""
import pygame

from .base import BaseMode


class PianoMode(BaseMode):
    def __init__(self, screen, assets):
        super().__init__(screen, assets)
        self.font = pygame.font.Font(None, 96)

    def draw(self) -> None:
        self.screen.fill((20, 40, 30))
        label = self.font.render("Piano mode (coming soon)", True, (255, 255, 255))
        rect = label.get_rect(center=(self.width // 2, self.height // 2))
        self.screen.blit(label, rect)
```

**Step 3: Write `paint.py`**

```python
"""Paint mode — placeholder for v1."""
import pygame

from .base import BaseMode


class PaintMode(BaseMode):
    def __init__(self, screen, assets):
        super().__init__(screen, assets)
        self.font = pygame.font.Font(None, 96)

    def draw(self) -> None:
        self.screen.fill((30, 20, 40))
        label = self.font.render("Paint mode (coming soon)", True, (255, 255, 255))
        rect = label.get_rect(center=(self.width // 2, self.height // 2))
        self.screen.blit(label, rect)
```

**Step 4: Quick smoke-import test (plan addition)**

```bash
python -c "from app.modes.mouse import MouseMode; from app.modes.piano import PianoMode; from app.modes.paint import PaintMode; print('ok')"
```

Expected: `ok`.

**Step 5: Run full test suite**

```bash
pytest
```

Expected: `15 passed`.

**Step 6: Commit**

```bash
git add app/modes/mouse.py app/modes/piano.py app/modes/paint.py
git commit -m "feat(modes): add mouse/piano/paint stubs"
```

---

## Phase 6: `app/main.py`

### Task 6.1: Write `main.py`

**Files:**
- Create: `app/main.py`

**Step 1: Implementation (verbatim from spec)**

```python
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
```

**Note on imports:** the spec uses `from engine.asset_bank ...` (no `app.` prefix). This is correct for the deployed layout where `main.py` sits in `/opt/toddlersmash/` and `engine/`/`modes/` are siblings. On the dev host, running `python app/main.py` from the repo root also works because Python puts the script's directory on `sys.path[0]`. Do NOT change these to `app.engine.*` — the systemd unit runs `python3 /opt/toddlersmash/main.py` and that CWD needs the relative imports to resolve.

### Task 6.2: Manual smoke test on dev host

**Step 1: Run with dummy driver (non-interactive, proves imports resolve)**

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout 2 python app/main.py || true
```

Expected: 2-second run with no traceback. The `|| true` absorbs the timeout exit code (124).

**Step 2: If you have a graphical desktop, try a real run**

On macOS (dev host): omit the SDL env vars; the default cocoa driver will pop a window. On Linux with X11: `SDL_VIDEODRIVER=x11 python app/main.py`. Close with the parent hotkey (Ctrl+Shift+Alt held 2s, then select "quit") or Cmd-Q.

Expected: fullscreen window, pressing keys spawns big colored letters with a tone.

**Step 3: Commit**

```bash
git add app/main.py
git commit -m "feat(app): add main entry point wiring engine + modes"
```

---

## Phase 7: pi-gen stage + config

### Task 7.1: Top-level `config`

**Files:**
- Create: `config`

**Step 1: Write config (verbatim from spec, one-value-per-line KEY=VALUE)**

```bash
IMG_NAME='ToddlerSmash'
RELEASE='bookworm'
DEPLOY_ZIP=1
LOCALE_DEFAULT='en_US.UTF-8'
TARGET_HOSTNAME='toddlersmash'
KEYBOARD_KEYMAP='us'
KEYBOARD_LAYOUT='English (US)'
TIMEZONE_DEFAULT='America/New_York'
FIRST_USER_NAME='pi'
FIRST_USER_PASS='changeme'
DISABLE_FIRST_BOOT_USER_RENAME=1
ENABLE_SSH=1
STAGE_LIST='stage0 stage1 stage2 stage-toddlersmash'
ARCH='armhf'
```

**Step 2: Commit**

```bash
git add config
git commit -m "feat(pi-gen): add top-level pi-gen config for armhf/bookworm"
```

### Task 7.2: `stage-toddlersmash/prerun.sh`

**Files:**
- Create: `stage-toddlersmash/prerun.sh`

**Step 1: Write**

```bash
#!/bin/bash -e
if [ ! -d "${ROOTFS_DIR}" ]; then
    copy_previous
fi
```

**Step 2: Make executable**

```bash
chmod +x stage-toddlersmash/prerun.sh
```

**Step 3: Shellcheck sanity**

```bash
bash -n stage-toddlersmash/prerun.sh
```

Expected: no output (syntax OK).

### Task 7.3: `00-install-app/00-packages`

**Files:**
- Create: `stage-toddlersmash/00-install-app/00-packages`

**Step 1: Write (one package per line)**

```
python3
python3-pygame
python3-pip
python3-numpy
libsdl2-mixer-2.0-0
libsdl2-2.0-0
libsdl2-image-2.0-0
libsdl2-ttf-2.0-0
fonts-dejavu-core
fonts-noto-color-emoji
alsa-utils
```

### Task 7.4: `00-install-app/00-run.sh`

**Files:**
- Create: `stage-toddlersmash/00-install-app/00-run.sh`

**Step 1: Write (verbatim from spec)**

```bash
#!/bin/bash -e

install -d "${ROOTFS_DIR}/opt/toddlersmash"
install -d "${ROOTFS_DIR}/opt/toddlersmash/assets/sounds"
install -d "${ROOTFS_DIR}/opt/toddlersmash/assets/sprites"

# Copy app source
cp -r files/opt/toddlersmash/* "${ROOTFS_DIR}/opt/toddlersmash/"

# Install systemd unit
install -m 644 files/etc/systemd/system/toddlersmash.service \
    "${ROOTFS_DIR}/etc/systemd/system/toddlersmash.service"

# Boot config
cat files/boot/firmware/config.txt.append >> "${ROOTFS_DIR}/boot/firmware/config.txt"
install -m 755 files/boot/firmware/cmdline.txt "${ROOTFS_DIR}/boot/firmware/cmdline.txt"

# Enable our service and disable the login prompt on tty1
on_chroot << EOF
systemctl enable toddlersmash.service
systemctl disable getty@tty1.service
systemctl mask getty@tty1.service
chown -R pi:pi /opt/toddlersmash
EOF
```

**Step 2: Make executable**

```bash
chmod +x stage-toddlersmash/00-install-app/00-run.sh
bash -n stage-toddlersmash/00-install-app/00-run.sh
```

Expected: no output.

### Task 7.5: Boot firmware files

**Files:**
- Create: `stage-toddlersmash/00-install-app/files/boot/firmware/config.txt.append`
- Create: `stage-toddlersmash/00-install-app/files/boot/firmware/cmdline.txt`

**Step 1: Write `config.txt.append`**

```
# ToddlerSmash boot customization
disable_splash=1
boot_delay=0
dtoverlay=disable-bt
hdmi_force_hotplug=1
gpu_mem=128
# Force HDMI audio (safer default than jack since toddler can't see cables)
hdmi_drive=2
```

**Step 2: Write `cmdline.txt` — single line, no trailing newline issues**

```
console=serial0,115200 root=PARTUUID=PLACEHOLDER rootfstype=ext4 fsck.repair=yes rootwait quiet splash logo.nologo loglevel=0 vt.global_cursor_default=0 consoleblank=0
```

**Step 3: Verify single-line cmdline**

```bash
wc -l stage-toddlersmash/00-install-app/files/boot/firmware/cmdline.txt
```

Expected: `1 ...` (exactly one line, terminated by newline).

**Step 4: PARTUUID substitution risk — document a fallback**

After the first pi-gen build completes, verify on the mounted image that `/boot/firmware/cmdline.txt` has a real PARTUUID (not `PLACEHOLDER`). If it still says `PLACEHOLDER`, the build will boot to a kernel panic.

Fallback: replace our `cmdline.txt` with a `00-run.sh` snippet that copies pi-gen's own stage1 template and re-applies our quiet flags:

```bash
# Fallback (only if placeholder substitution fails — do NOT add preemptively):
cp "${BASE_DIR}/stage1/01-sys-tweaks/files/cmdline.txt" \
   "${ROOTFS_DIR}/boot/firmware/cmdline.txt"
sed -i 's/$/ quiet splash logo.nologo loglevel=0 vt.global_cursor_default=0 consoleblank=0/' \
   "${ROOTFS_DIR}/boot/firmware/cmdline.txt"
```

Write this into the plan but do not apply it until Phase 11 shows the problem.

### Task 7.6: Systemd unit

**Files:**
- Create: `stage-toddlersmash/00-install-app/files/etc/systemd/system/toddlersmash.service`

**Step 1: Write (verbatim from spec)**

```ini
[Unit]
Description=ToddlerSmash
After=multi-user.target sound.target systemd-user-sessions.service
Conflicts=getty@tty1.service

[Service]
Type=simple
User=pi
Group=pi
SupplementaryGroups=audio video input tty
WorkingDirectory=/opt/toddlersmash
Environment=SDL_VIDEODRIVER=fbcon
Environment=SDL_FBDEV=/dev/fb0
Environment=SDL_AUDIODRIVER=alsa
Environment=SDL_NOMOUSE=0
Environment=PYGAME_HIDE_SUPPORT_PROMPT=1
ExecStart=/usr/bin/python3 /opt/toddlersmash/main.py
Restart=always
RestartSec=1
StandardInput=tty
StandardOutput=tty
TTYPath=/dev/tty1
TTYReset=yes
TTYVHangup=yes

[Install]
WantedBy=multi-user.target
```

**Step 2: Lint (syntactic — requires systemd-analyze which is Linux-only; skip on macOS)**

On a Linux host:

```bash
systemd-analyze verify stage-toddlersmash/00-install-app/files/etc/systemd/system/toddlersmash.service
```

On macOS: skip; pi-gen will verify during the build.

### Task 7.7: `01-harden/01-run.sh`

**Files:**
- Create: `stage-toddlersmash/01-harden/01-run.sh`

**Step 1: Write (verbatim from spec, with overlay-fs additions merged)**

```bash
#!/bin/bash -e

# Mask any remaining interactive TTYs to keep toddlers out
on_chroot << EOF
for tty in 2 3 4 5 6; do
    systemctl mask getty@tty\${tty}.service || true
done

# Disable Ctrl+Alt+Del triggering reboot (a toddler could find this combo)
systemctl mask ctrl-alt-del.target

# Enable read-only overlay root filesystem
raspi-config nonint enable_overlayfs
raspi-config nonint enable_bootro
EOF
```

**Step 2: chmod + shellcheck**

```bash
chmod +x stage-toddlersmash/01-harden/01-run.sh
bash -n stage-toddlersmash/01-harden/01-run.sh
```

### Task 7.8: Commit the whole stage

```bash
git add stage-toddlersmash/
git commit -m "feat(pi-gen): add stage-toddlersmash with app install, systemd, hardening"
```

---

## Phase 8: `build.sh`

### Task 8.1: Write `build.sh`

**Files:**
- Create: `build.sh`

**Step 1: Implementation (verbatim from spec, verify every path)**

```bash
#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

# Clone pi-gen if absent
if [ ! -d pi-gen ]; then
    git clone --depth 1 --branch arm https://github.com/RPi-Distro/pi-gen.git pi-gen
fi

# Sync app source into the stage
rm -rf stage-toddlersmash/00-install-app/files/opt/toddlersmash
mkdir -p stage-toddlersmash/00-install-app/files/opt/toddlersmash
cp -r app/* stage-toddlersmash/00-install-app/files/opt/toddlersmash/

# Link stage + config into pi-gen
cp config pi-gen/config
ln -sfn "$HERE/stage-toddlersmash" pi-gen/stage-toddlersmash

# Mark stages we DO want to export — we only want the final stage exported
touch stage-toddlersmash/EXPORT_IMAGE
touch stage-toddlersmash/EXPORT_NOOBS || true

# Skip desktop stages
touch pi-gen/stage3/SKIP pi-gen/stage3/SKIP_IMAGES
touch pi-gen/stage4/SKIP pi-gen/stage4/SKIP_IMAGES
touch pi-gen/stage5/SKIP pi-gen/stage5/SKIP_IMAGES

# Run the build (Docker path is more reliable across hosts)
cd pi-gen
sudo ./build-docker.sh

echo "Done. Image is in pi-gen/deploy/"
```

**Step 2: chmod + shellcheck**

```bash
chmod +x build.sh
bash -n build.sh
```

Expected: no output.

**Step 3: Commit (without running yet — the actual build is Phase 11)**

```bash
git add build.sh
git commit -m "feat(build): add top-level build.sh driving pi-gen Docker build"
```

---

## Phase 9: Infrastructure

### Task 9.1: apt-cacher-ng compose file

**Files:**
- Create: `infra/apt-cache/docker-compose.yml`

**Step 1: Write (verbatim from spec Appendix A)**

```yaml
services:
  apt-cacher-ng:
    image: sameersbn/apt-cacher-ng:latest
    container_name: apt-cacher-ng
    restart: unless-stopped
    ports:
      - "3142:3142"
    volumes:
      - apt-cache:/var/cache/apt-cacher-ng
    environment:
      - TZ=America/New_York

volumes:
  apt-cache:
    driver: local
```

**Step 2: Write a short `infra/apt-cache/README.md` for usage notes**

```markdown
# apt-cacher-ng for pi-gen

Optional local proxy that caches `.deb` downloads during pi-gen builds.
First build populates it; subsequent builds hit the cache instead of
`deb.debian.org`. Cuts clean rebuilds from ~45 min to ~10 min on gigabit LAN.

## Start

```bash
cd infra/apt-cache
docker compose up -d
curl -I http://localhost:3142/acng-report.html   # sanity check
```

## Point pi-gen at it

Add ONE line to the top-level `config`:

```bash
APT_PROXY=http://172.17.0.1:3142    # same-host Docker bridge
# or
APT_PROXY=http://<lan-ip>:3142      # remote host (e.g. Unraid)
```

`APT_PROXY` is build-only — the final image's `sources.list` does NOT include it.
```

**Step 3: Commit**

```bash
git add infra/apt-cache/
git commit -m "feat(infra): add apt-cacher-ng compose stack"
```

### Task 9.2: QEMU run script

**Files:**
- Create: `infra/qemu/run-qemu.sh`

**Step 1: Write (verbatim from spec Appendix B)**

```bash
#!/usr/bin/env bash
set -euo pipefail

# Path to the pi-gen output image
IMG="${1:-../../pi-gen/deploy/image_*-ToddlerSmash.img}"
IMG=$(ls $IMG | head -1)

if [ ! -f "$IMG" ]; then
    echo "Image not found: $IMG"
    echo "Run ./build.sh first."
    exit 1
fi

# QEMU wants a raw image. pi-gen already produces one, but if you've got
# a .zip output, unzip it first.

# Resize to a power-of-2 size QEMU expects (2GB, 4GB, 8GB). The image is
# typically ~2.5GB after stage-toddlersmash. Round up to 4GB.
WORK_IMG="/tmp/toddlersmash-qemu.img"
cp "$IMG" "$WORK_IMG"
qemu-img resize -f raw "$WORK_IMG" 4G

# Extract the kernel and DTB from the image's boot partition.
# QEMU needs them passed explicitly; it can't boot the Pi bootloader.
MNT=$(mktemp -d)
LOOP=$(sudo losetup -Pf --show "$WORK_IMG")
sudo mount "${LOOP}p1" "$MNT"
cp "$MNT/kernel7.img" /tmp/toddlersmash-kernel.img
cp "$MNT/bcm2836-rpi-2-b.dtb" /tmp/toddlersmash.dtb
sudo umount "$MNT"
sudo losetup -d "$LOOP"
rmdir "$MNT"

# Boot it. -serial stdio gives us the console over the terminal.
qemu-system-arm \
    -M raspi2b \
    -m 1G \
    -smp 4 \
    -kernel /tmp/toddlersmash-kernel.img \
    -dtb /tmp/toddlersmash.dtb \
    -drive file="$WORK_IMG",format=raw,if=sd \
    -append "console=ttyAMA0,115200 root=/dev/mmcblk0p2 rootfstype=ext4 rw rootwait" \
    -serial stdio \
    -display gtk \
    -usb \
    -device usb-kbd \
    -device usb-mouse \
    -audiodev pa,id=snd0 \
    -device AC97,audiodev=snd0 \
    -no-reboot
```

**Step 2: chmod + shellcheck**

```bash
chmod +x infra/qemu/run-qemu.sh
bash -n infra/qemu/run-qemu.sh
```

**Step 3: Note platform limits — losetup is Linux-only**

`run-qemu.sh` will not work on macOS as written (`losetup` is Linux-only). If the build host is macOS, either:

- Run QEMU from a Debian VM / Unraid / Proxmox guest where `losetup` exists.
- Or rewrite using macOS's `hdiutil attach -imagekey diskimage-class=CRawDiskImage`.

Do NOT rewrite preemptively — the spec explicitly targets a Debian build host. Only adapt if Joshua is running on macOS and wants QEMU locally.

**Step 4: Commit**

```bash
git add infra/qemu/
git commit -m "feat(infra): add QEMU raspi2b run script for boot smoke tests"
```

---

## Phase 10: README + justfile

### Task 10.1: Write the real README

**Files:**
- Modify: `README.md`

**Step 1: Replace stub**

```markdown
# ToddlerSmash

A Raspberry Pi 2 appliance image that boots directly into a toddler-proof
pygame smasher. Press a key → get a big colored letter + a sound. Hold
Ctrl+Shift+Alt for 2 seconds to open the parent menu.

**Design goals:** toddler-proof, power-yank resilient (overlay FS), audio-first,
boots in under 20 seconds, no post-flash setup.

## Quickstart (dev host)

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest                          # unit tests (headless)
python app/main.py              # run the app locally (SDL dummy/x11/cocoa)
```

## Build an image

Requires Debian Bookworm host + Docker (macOS works via Docker Desktop but
QEMU script requires Linux).

```bash
just build          # → pi-gen/deploy/image_*-ToddlerSmash.img (.zip)
just qemu           # optional: boot in QEMU raspi2b
just flash /dev/sdX # WARNING: flashes the SD at /dev/sdX
```

## Flash to SD card

```bash
lsblk                                                 # find SD card device
sudo umount /dev/sdX*                                 # unmount if automounted
sudo dd if=pi-gen/deploy/image_*-ToddlerSmash.img \
        of=/dev/sdX bs=4M status=progress conv=fsync
```

Or use Raspberry Pi Imager's "Use Custom Image" option.

## Parent hotkey

Hold **Ctrl + Shift + Alt** for 2 full seconds to open the parent menu.
Up/Down to move, Enter to pick a mode or Quit, Esc to resume.

## Docs

- `docs/toddlersmash-spec.md` — full build specification
- `docs/plans/` — implementation plans

## Repo layout

```
.
├── README.md
├── build.sh             # top-level build driver
├── config               # pi-gen top-level config
├── justfile             # common targets
├── app/                 # Python app source
│   ├── main.py
│   ├── engine/          # synth, asset_bank, mode_manager, parent_hotkey
│   ├── modes/           # base + keyboard + stubs
│   └── assets/
├── stage-toddlersmash/  # custom pi-gen stage
├── tests/               # pytest suite
└── infra/
    ├── apt-cache/       # optional apt-cacher-ng compose
    └── qemu/            # no-hardware boot testing
```
```

### Task 10.2: Write `justfile`

**Files:**
- Create: `justfile`

**Step 1: Write targets**

```make
# Common dev/build/test targets. Requires `just` (https://github.com/casey/just).

# Run unit tests (headless)
test:
    pytest

# Run the app locally with a real display
run:
    python app/main.py

# Run the app headless (for smoke-testing imports)
run-headless:
    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout 2 python app/main.py || true

# Build the pi-gen image (sudo + Docker required)
build:
    ./build.sh

# Boot the built image in QEMU (Linux-only: needs losetup)
qemu:
    ./infra/qemu/run-qemu.sh

# Flash the latest image to a device. Usage: just flash /dev/sdX
flash device:
    @test -n "{{device}}" || (echo "usage: just flash /dev/sdX" && exit 1)
    sudo umount {{device}}* || true
    sudo dd if=$(ls -t pi-gen/deploy/image_*-ToddlerSmash.img | head -1) \
            of={{device}} bs=4M status=progress conv=fsync

# Start the apt-cacher-ng proxy
apt-cache-up:
    cd infra/apt-cache && docker compose up -d

# Clean pi-gen work dir (keeps deploy/)
clean-work:
    sudo rm -rf pi-gen/work
```

**Step 2: Lint**

```bash
just --list
```

Expected: all targets listed without syntax errors. If `just` is not installed: `brew install just` on macOS or `cargo install just` elsewhere.

**Step 3: Commit**

```bash
git add README.md justfile
git commit -m "docs: add real README and justfile with common targets"
```

---

## Phase 11: First full build + smoke tests

> **This phase takes ~45–60 minutes the first time and requires sudo + Docker.**
> **Run on the Debian VM `mypalclarissa` (user `heidornj`). Joshua provides the password interactively.**
> **Push the repo there via git/rsync before starting.**

### Task 11.1: Pre-build sanity

**Step 1: Verify every file exists**

```bash
test -x build.sh && \
test -f config && \
test -d stage-toddlersmash/00-install-app && \
test -d stage-toddlersmash/01-harden && \
test -f app/main.py && \
echo "pre-build OK"
```

Expected: `pre-build OK`.

**Step 2: Confirm tests still pass**

```bash
pytest
```

Expected: `15 passed`.

### Task 11.2: Run the build

**Step 1: Confirm with Joshua before running**

This step is long, uses sudo, and allocates ~10 GB of disk. **Do not run without explicit approval.**

**Step 2: Run**

```bash
./build.sh 2>&1 | tee build.log
```

**Predict:** ~45–60 minutes on first run, or ~10 min with warm apt-cacher-ng. Output `pi-gen/deploy/image_*-ToddlerSmash.img` (and `.zip`).

**If yes:** Proceed to Task 11.3.  
**If no (hang or error):** STOP. Do not retry. Surface the log tail to Joshua.

### Task 11.3: Verify image produced

```bash
ls -lh pi-gen/deploy/
file pi-gen/deploy/image_*-ToddlerSmash.img
```

Expected: one `.img` (~2–3 GB) and one `.zip`. `file` should report `DOS/MBR boot sector ... partition 1 ... FAT (LBA) ... partition 2 ... Linux`.

### Task 11.4: Verify PARTUUID substitution (Task 7.5 risk)

```bash
LOOP=$(sudo losetup -Pf --show pi-gen/deploy/image_*-ToddlerSmash.img)
MNT=$(mktemp -d)
sudo mount "${LOOP}p1" "$MNT"
cat "$MNT/cmdline.txt"
sudo umount "$MNT" && sudo losetup -d "$LOOP" && rmdir "$MNT"
```

**Expected:** `root=PARTUUID=<hex>-02` (real PARTUUID).  
**If the output still contains `PARTUUID=PLACEHOLDER`:** STOP. The fallback in Task 7.5 is required. Apply, rebuild, re-verify.

### Task 11.5: QEMU smoke test (Linux hosts only)

```bash
just qemu
```

Watch serial console. **Expected sequence:**

1. Kernel boot messages
2. `Reached target Multi-User System.`
3. `Started ToddlerSmash.`
4. GTK window shows dark background
5. Typing in the GTK window spawns letters (audio will be flaky in QEMU — not a bug)

**If the boot hangs on rainbow splash:** the service isn't starting. Bring it up with SSH-port-forwarding and `systemctl status toddlersmash`.

### Task 11.6: On-device smoke test

Flash to SD, insert into Pi 2, power on. Walk the spec's smoke-test checklist (§ "Testing on device"):

1. [ ] Boot produces no visible text — dark screen then app.
2. [ ] Letter keys → big colored letter + note.
3. [ ] Rapid typing → overlapping, non-cut-off sounds.
4. [ ] Mouse click → sprite at cursor.
5. [ ] Ctrl+Shift+Alt 2s → parent menu.
6. [ ] Esc from parent menu → resumes without losing state.
7. [ ] Hard power-yank → next boot is clean (overlay FS).
8. [ ] Ctrl+Alt+F1..F6 are all swallowed (no TTY drop).

Any failed item: STOP, do not auto-fix. Surface to Joshua with the symptom.

### Task 11.7: Tag and commit build log summary

```bash
# Optional: keep a compressed build log in repo-history (big files should NOT be committed).
tail -200 build.log > build.log.tail
git add build.log.tail
git commit -m "chore(build): first successful image build log tail"
git tag v1.0.0-rc1
```

---

## Handoff notes for the executor

- **Do not batch.** One task, verify, commit, next.
- **On any unexpected output, STOP.** Surface to Joshua before retrying.
- **Phase 11 runs on `mypalclarissa` (Debian VM, user `heidornj`).** Push repo via git/rsync; Joshua supplies password at build time.
- **If a test fails after implementation:** the implementation is wrong; do not edit the test to pass. Compare against the spec.
- **Keyboard mode "pitch randomization" comment and hardcoded `key_a` mouse click behavior are known spec quirks.** Do not "fix" them.
- **pi-gen build is destructive to `pi-gen/work/`.** `just clean-work` is safe; manual `rm -rf pi-gen/` loses the submodule and requires re-clone.

End of plan.
