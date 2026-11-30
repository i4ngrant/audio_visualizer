"""Drawing. Each display mode is a function (or callable object) that takes
(surface, frame) and draws onto a black surface; the Stage adds it on top of
the graphite background, so black means "see-through".

To add a new mode, write a function with that signature, add it to RENDERERS,
and add its name to MODES and MODE_LABELS in config.py.
"""
import math
from dataclasses import dataclass

import numpy as np
import pygame

from . import config
from .topo import TopoField


@dataclass
class Frame:
    """Everything a renderer needs to draw one frame."""
    levels: np.ndarray      # bar heights, 0..1, one per bar
    peaks: np.ndarray       # peak-cap heights, 0..1
    samples: np.ndarray     # raw audio (for the waveform)
    colors: list            # one RGB tuple per bar, bass first
    pulse: float            # 0..1 beat strength (0 when beat effects are off)
    time: float             # seconds since the app started


def _scale(color, k):
    return tuple(max(0, min(255, int(c * k))) for c in color)


def _bar_layout(width, n):
    """Return (spacing between bar starts, width of each bar)."""
    spacing = width / n
    gap = 2 if spacing >= 6 else 1                 # thinner gaps when bars are skinny
    return spacing, max(1, int(spacing) - gap)


# ---------------------------------------------------------------- topographic
class TopoRenderer:
    """Nested contour lines that breathe with the music (math lives in topo.py)."""

    def __init__(self):
        self.field = TopoField()

    def __call__(self, surf, frame):
        w, h = surf.get_size()
        self.field.update(frame.levels, frame.time)
        pts = self.field.points(w / 2, h / 2, min(w, h), frame.time, frame.pulse)

        rings = self.field.rings
        n = len(frame.colors)
        for k in range(rings - 1, -1, -1):            # outer first, so inner lines sit on top
            t = k / (rings - 1)
            color = frame.colors[int(round(t * (n - 1)))]
            bright = 1.0 - (1.0 - config.TOPO_OUTER_DIM) * t
            bright *= 1.0 + 0.35 * frame.pulse * math.exp(-k / config.TOPO_PULSE_REACH)
            index = k % config.TOPO_INDEX_EVERY == 0
            if not index:
                bright *= config.TOPO_MINOR_DIM       # ordinary contours sit back
            line = pts[k].tolist()
            c = _scale(color, bright)
            pygame.draw.aalines(surf, c, True, line)
            if index:                                 # index contours are drawn heavier
                pygame.draw.aalines(surf, c, True, (pts[k] + 0.7).tolist())


# ---------------------------------------------------------------- bars
def draw_bars(surf, frame):
    w, h = surf.get_size()
    n = len(frame.levels)
    floor_y = h - int(h * 0.12)
    usable = floor_y - int(h * 0.12)
    spacing, bar_w = _bar_layout(w * 0.84, n)
    x0 = w * 0.08
    radius = min(4, bar_w // 2)
    for i in range(n):
        x = int(x0 + i * spacing)
        bar_h = int(frame.levels[i] * usable)
        if bar_h > 1:
            pygame.draw.rect(surf, frame.colors[i], (x, floor_y - bar_h, bar_w, bar_h),
                             border_top_left_radius=radius, border_top_right_radius=radius)
        cap_y = floor_y - int(frame.peaks[i] * usable) - 6
        pygame.draw.rect(surf, _scale(frame.colors[i], 1.25), (x, cap_y, bar_w, 2))


def draw_mirrored(surf, frame):
    w, h = surf.get_size()
    n = len(frame.levels)
    mid = h // 2
    usable = (h * 0.36) * (1 + 0.08 * frame.pulse)    # slight stretch on the beat
    spacing, bar_w = _bar_layout(w * 0.84, n)
    x0 = w * 0.08
    radius = min(4, bar_w // 2)
    for i in range(n):
        x = int(x0 + i * spacing)
        half = int(frame.levels[i] * usable)
        if half > 0:
            pygame.draw.rect(surf, frame.colors[i], (x, mid - half, bar_w, 2 * half + 1),
                             border_radius=radius)


def draw_circular(surf, frame):
    w, h = surf.get_size()
    n = len(frame.levels)
    cx, cy = w / 2, h / 2
    size = min(w, h)
    bass = float(frame.levels[:max(2, n // 10)].mean())
    radius = size * 0.17 * (1 + 0.2 * bass + 0.15 * frame.pulse)   # breathes with the bass
    max_len = size * 0.26
    thickness = max(1, int(math.pi * radius / n * 0.7))
    for i in range(n):
        # Bass at the top, treble at the bottom, mirrored left and right.
        a = math.pi * (i + 0.5) / n
        length = 3 + frame.levels[i] * max_len
        for angle in (-math.pi / 2 + a, -math.pi / 2 - a):
            dx, dy = math.cos(angle), math.sin(angle)
            pygame.draw.line(surf, frame.colors[i],
                             (cx + radius * dx, cy + radius * dy),
                             (cx + (radius + length) * dx, cy + (radius + length) * dy),
                             thickness)
    ring = [(cx + (radius - 6) * math.cos(a), cy + (radius - 6) * math.sin(a))
            for a in np.linspace(0, 2 * math.pi, 180, endpoint=False)]
    pygame.draw.aalines(surf, frame.colors[0], True, ring)


def draw_waveform(surf, frame):
    w, h = surf.get_size()
    data = frame.samples[-2048:]
    # Start at a rising zero crossing so the wave holds still instead of jittering.
    rising = np.where((data[:-1] < 0) & (data[1:] >= 0))[0]
    start = int(rising[0]) if len(rising) and rising[0] < 1024 else 0
    seg = data[start:start + 1024]
    scale = 0.9 / max(float(np.abs(seg).max()), 0.05)    # auto-zoom to fill the height
    xs = np.linspace(w * 0.08, w * 0.92, len(seg))
    ys = h / 2 - seg * scale * (h * 0.3)
    pts = np.column_stack((xs, ys))
    color = frame.colors[len(frame.colors) // 2]
    pygame.draw.aalines(surf, color, False, pts.tolist())
    pygame.draw.aalines(surf, color, False, (pts + (0, 0.8)).tolist())


RENDERERS = {
    "topo": TopoRenderer(),
    "bars": draw_bars,
    "mirrored": draw_mirrored,
    "circular": draw_circular,
    "waveform": draw_waveform,
}


# ---------------------------------------------------------------- post effects
def add_glow(dest, src, boost=1.0):
    """Bloom: shrink the frame (which blurs it), scale it back up, add it on top."""
    w, h = src.get_size()
    for shrink, strength in config.GLOW_LAYERS:
        small = pygame.transform.smoothscale(src, (max(1, w // shrink), max(1, h // shrink)))
        k = max(0, min(255, int(255 * strength * boost)))
        small.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)    # dim to taste
        dest.blit(pygame.transform.smoothscale(small, (w, h)), (0, 0),
                  special_flags=pygame.BLEND_RGB_ADD)


def add_flash(dest, color, pulse):
    """Brighten the whole screen with a tint of `color` on a beat."""
    f = config.FLASH_STRENGTH * pulse
    dest.fill(tuple(int(c * f) for c in color), special_flags=pygame.BLEND_RGB_ADD)
