"""Tests for the topographic field, the background and the settings plumbing.
Like the other tests, these only need numpy."""
import numpy as np
import pytest

from visualizer import config
from visualizer.background import background_pixels
from visualizer.palettes import PALETTE_NAMES, accent_color
from visualizer.pipeline import Pipeline
from visualizer.settings import Settings
from visualizer.topo import TopoField, demo_levels

SIZE = 720


def run_field(levels_fn, seconds=3.0, fps=60):
    field = TopoField()
    for i in range(int(seconds * fps)):
        t = i / fps
        field.update(levels_fn(t), t)
    return field, seconds


@pytest.mark.parametrize("seed", [0, 1, 2, 3])
def test_contour_lines_never_cross(seed):
    rng = np.random.default_rng(seed)
    field, t = run_field(lambda t: rng.random(64))          # harsh, random input
    for pulse in (0.0, 1.0):
        r = field.radii(SIZE, t, pulse)
        min_gap = SIZE * config.TOPO_SPACING * config.TOPO_MIN_GAP
        assert np.all(np.diff(r, axis=0) >= min_gap - 1e-6)


def test_field_drifts_even_in_silence():
    field, t = run_field(lambda t: np.zeros(64))
    a, b = field.radii(SIZE, t), field.radii(SIZE, t + 1.0)
    assert np.all(np.isfinite(a))
    assert np.abs(a - b).max() > 1.0                         # it moved by more than a pixel


def test_music_pushes_lines_outward():
    quiet, t = run_field(lambda t: np.zeros(64))
    loud, _ = run_field(lambda t: np.full(64, 0.8))
    assert loud.radii(SIZE, t).mean() > quiet.radii(SIZE, t).mean() + 0.03 * SIZE


def test_audio_shape_is_smooth():
    field = TopoField()
    spiky = np.zeros(64)
    spiky[::4] = 1.0                                         # comb of spikes
    shape = field.audio_shape(spiky)
    harmonics = np.abs(np.fft.rfft(shape))
    assert harmonics[config.TOPO_SMOOTHNESS + 1:].max() < 1e-9


def test_shapes_ripple_outward():
    field = TopoField()
    step = 1 / config.TOPO_RIPPLE_HZ
    field.update(np.full(64, 1.0), 0.0)
    for i in range(1, 6):
        field.update(np.zeros(64), i * step + 1e-9)
    bumps = field.history.mean(axis=1)
    assert bumps[5] > bumps[0]                               # the loud moment has moved out


def test_bass_is_at_the_top_and_mirrored():
    field = TopoField(points=360)
    levels = np.linspace(1.0, 0.0, 64)                       # loud bass, quiet treble
    shape = field.audio_shape(levels)
    top = int(np.argmin(np.abs(field.theta - 1.5 * np.pi)))  # -pi/2 == 3pi/2
    bottom = int(np.argmin(np.abs(field.theta - 0.5 * np.pi)))
    assert shape[top] > shape[bottom]
    assert np.allclose(shape[top - 40], shape[(top + 40) % 360], atol=1e-6)


def test_demo_levels_stay_in_range():
    for t in np.linspace(0, 60, 50):
        d = demo_levels(64, t)
        assert d.shape == (64,) and d.min() >= 0 and d.max() <= 1


# ---------------------------------------------------------------- background
def test_background_has_dots_and_vignette():
    img = background_pixels(1280, 720).astype(int)
    assert img.shape == (720, 1280, 3)
    s = config.DOT_SPACING
    ox, oy = (1280 % s) // 2 + s // 2, (720 % s) // 2 + s // 2
    cx, cy = ox + s * 22, oy + s * 12                        # a dot near the center
    assert img[cy, cx].sum() > img[cy, cx + s // 2].sum()   # dot is brighter than the gap
    assert img[2, 2].sum() < img[cy, cx + s // 2].sum()     # corners are darker


# ---------------------------------------------------------------- settings plumbing
def test_settings_clamp_bar_count():
    assert Settings(bars=5).bars == config.BAR_COUNTS[0]
    assert Settings(bars=999).bars == config.BAR_COUNTS[-1]


def test_pipeline_follows_settings():
    p = Pipeline(48000, 64)
    s = Settings(bars=32, auto_gain=False)
    p.sync(s, 44100)
    assert p.num_bars == 32 and p.rate == 44100 and not p.gain.auto
    assert len(p.levels) == 32


@pytest.mark.parametrize("name", PALETTE_NAMES)
def test_every_palette_has_a_visible_accent(name):
    r, g, b = accent_color(name)
    assert 0.2126 * r + 0.7152 * g + 0.0722 * b > 90         # stands out on graphite
