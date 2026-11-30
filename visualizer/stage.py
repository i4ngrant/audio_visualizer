"""The Stage draws one full picture: graphite background, the visualization
added on top, then glow and the beat flash. Both the settings screen and the
visualizer use it; the settings screen just shifts the picture to the right
and fades it out behind the menu."""
import pygame

import numpy as np

from . import config
from .background import horizontal_fade, make_background
from .palettes import palette_colors
from .renderers import RENDERERS, Frame, add_flash, add_glow
from .topo import demo_levels


def build_frame(pipeline, settings, samples, now, demo_mix=0.0):
    """Package the pipeline's output for the renderers. demo_mix (0..1) blends in a
    made-up spectrum so the settings preview stays alive when nothing is playing."""
    levels, peaks = pipeline.levels, pipeline.peaks
    if demo_mix > 0.001:
        demo = demo_levels(len(levels), now)
        levels = levels * (1 - demo_mix) + demo * demo_mix
        peaks = np.maximum(peaks, levels)
    pulse = pipeline.pulse if settings.beat_fx else 0.0
    colors = palette_colors(settings.palette, len(levels))
    return Frame(levels, peaks, samples, colors, pulse, now)


class Stage:
    def __init__(self):
        self._size = None
        self._fade_cache = {}

    def _resize(self, size):
        self._size = size
        self._background = make_background(size)
        self._scene = pygame.Surface(size).convert()      # the visualization, on black
        self._scene.fill((0, 0, 0))
        self._layer = pygame.Surface(size).convert()      # the scene after shifting and masking
        self._trail = pygame.Surface(size, pygame.SRCALPHA)
        self._trail.fill((0, 0, 0, config.TRAIL_ALPHA))
        self._fade_cache.clear()

    def _fade_mask(self, clear_x, strength):
        key = (int(clear_x), round(strength, 2))
        if key not in self._fade_cache:
            if len(self._fade_cache) > 64:
                self._fade_cache.clear()
            self._fade_cache[key] = horizontal_fade(self._size, clear_x, 280, strength)
        return self._fade_cache[key]

    def draw(self, screen, frame, mode, glow=True, trails=False, accent=(255, 255, 255),
             offset_x=0, fade_left_of=None, fade=0.0):
        """Draw a full frame onto screen.

        offset_x       shift the visualization right by this many pixels
        fade_left_of   x position left of which the visualization fades out ...
        fade           ... by this much (0 = not at all, 1 = fully)
        """
        size = screen.get_size()
        if size != self._size:
            self._resize(size)

        # 1. The visualization, on black. Trails fade the previous frame instead of clearing it.
        if trails:
            self._scene.blit(self._trail, (0, 0))
        else:
            self._scene.fill((0, 0, 0))
        RENDERERS[mode](self._scene, frame)

        # 2. Shift and mask it.
        layer = self._scene
        if offset_x or (fade_left_of is not None and fade > 0):
            layer = self._layer
            layer.fill((0, 0, 0))
            layer.blit(self._scene, (int(offset_x), 0))
            if fade_left_of is not None and fade > 0:
                layer.blit(self._fade_mask(fade_left_of, fade), (0, 0),
                           special_flags=pygame.BLEND_RGB_MULT)

        # 3. Background, then the lines added on top so they glow against the graphite.
        screen.blit(self._background, (0, 0))
        screen.blit(layer, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        if glow:
            strength = config.GLOW_PER_MODE.get(mode, 1.0)
            add_glow(screen, layer, strength * (1.0 + config.GLOW_BEAT_BOOST * frame.pulse))
        if frame.pulse > 0.02:
            add_flash(screen, accent, frame.pulse)
