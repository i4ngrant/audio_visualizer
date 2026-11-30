"""The graphite background: a soft vignette with a quiet grid of dots."""
import numpy as np

from . import config


def background_pixels(width, height):
    """Return the background as an (height, width, 3) uint8 array."""
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    img = np.empty((height, width, 3), np.float32)
    img[:] = config.BACKGROUND

    # Vignette: corners slightly darker, which pulls the eye to the center.
    d = np.hypot((x - width / 2) / (width / 2), (y - height / 2) / (height / 2)) / np.sqrt(2)
    img *= (1.0 - config.VIGNETTE * d ** 2)[..., None]

    # Dot grid, centered so the margins match on both sides, with anti-aliased edges.
    s = config.DOT_SPACING
    ox, oy = (width % s) / 2 + s / 2, (height % s) / 2 + s / 2
    dx = (x - ox + s / 2) % s - s / 2
    dy = (y - oy + s / 2) % s - s / 2
    cover = np.clip(config.DOT_RADIUS + 0.5 - np.hypot(dx, dy), 0.0, 1.0)[..., None]
    img = img * (1 - cover) + np.array(config.DOT_COLOR, np.float32) * cover

    return np.clip(img + 0.5, 0, 255).astype(np.uint8)


def make_background(size):
    """The background as a pygame Surface."""
    import pygame
    pixels = background_pixels(*size)
    return pygame.surfarray.make_surface(pixels.transpose(1, 0, 2)).convert()


def horizontal_fade(size, clear_x, width, strength):
    """A multiply mask that darkens everything left of clear_x (for the settings screen,
    so the preview fades out behind the menu). strength 0 = no fade, 1 = full fade."""
    import pygame
    w, h = size
    x = np.arange(w, dtype=np.float32)
    ramp = np.clip((x - (clear_x - width)) / width, 0.0, 1.0)
    ramp = ramp * ramp * (3 - 2 * ramp)                        # smoothstep
    row = (255 * (1.0 - strength * (1.0 - ramp))).astype(np.uint8)
    arr = np.repeat(np.repeat(row[:, None, None], h, axis=1), 3, axis=2)
    return pygame.surfarray.make_surface(arr).convert()
