"""Small UI kit: type scale, colors and smooth (anti-aliased) shapes.

Pygame draws shapes with jagged edges, so every rounded shape here is drawn
at 4x size and scaled down, then cached so it only costs anything once.
"""
import pygame

# ---------------------------------------------------------------- colors
TEXT = (234, 235, 239)
MUTED = (142, 144, 154)
FAINT = (96, 98, 106)
HAIRLINE = (56, 57, 64)
SURFACE = (36, 37, 42)          # panels that sit on top of the background
WARN = (236, 156, 124)

# ---------------------------------------------------------------- type
# Segoe UI is Windows' own typeface; the others are fallbacks for other systems.
_LIGHT = "segoeuilight,segoeui,helveticaneue,arial"
_REGULAR = "segoeui,helveticaneue,arial"
_SEMIBOLD = "segoeuisemibold,segoeui,helveticaneue,arial"
TYPE_SCALE = {                  # role: (font family, size in px)
    "title": (_LIGHT, 52),
    "heading": (_LIGHT, 26),
    "value": (_REGULAR, 17),
    "body": (_REGULAR, 16),
    "small": (_REGULAR, 13),
    "button": (_SEMIBOLD, 17),
    "key": (_SEMIBOLD, 12),
}
_fonts = {}


def font(role):
    if role not in _fonts:
        family, size = TYPE_SCALE[role]
        _fonts[role] = pygame.font.SysFont(family, size)
    return _fonts[role]


def text(surf, role, string, color, anchor="topleft", pos=(0, 0)):
    """Draw text and return its rect. anchor is any pygame Rect position name."""
    img = font(role).render(string, True, color)
    rect = img.get_rect(**{anchor: pos})
    surf.blit(img, rect)
    return rect


def text_width(role, string):
    return font(role).size(string)[0]


# ---------------------------------------------------------------- smooth shapes
_SS = 4
_shapes = {}


def _smooth(key, size, color, painter):
    """Draw with painter(surface, scale) at 4x, scale down, cache."""
    if key not in _shapes:
        w, h = size
        big = pygame.Surface((w * _SS, h * _SS), pygame.SRCALPHA)
        big.fill((*color[:3], 0))       # transparent but the same color, so edges don't go dark
        painter(big, _SS)
        _shapes[key] = pygame.transform.smoothscale(big, (w, h))
    return _shapes[key]


def pill(color, size, radius=None):
    """A filled rounded rectangle (a full pill when radius is None)."""
    w, h = size
    r = h // 2 if radius is None else radius
    return _smooth(("pill", color, size, r), size, color,
                   lambda s, k: pygame.draw.rect(s, color, (0, 0, w * k, h * k), border_radius=r * k))


def outline(color, size, radius, width=1):
    w, h = size
    return _smooth(("outline", color, size, radius, width), size, color,
                   lambda s, k: pygame.draw.rect(s, color, (0, 0, w * k, h * k),
                                                 width=width * k, border_radius=radius * k))


def disc(color, diameter):
    d = diameter
    return _smooth(("disc", color, d), (d, d), color,
                   lambda s, k: pygame.draw.circle(s, color, (d * k // 2, d * k // 2), d * k // 2))


def ring(color, diameter, width=1):
    d = diameter
    return _smooth(("ring", color, d, width), (d, d), color,
                   lambda s, k: pygame.draw.circle(s, color, (d * k // 2, d * k // 2), d * k // 2, width * k))


def play_icon(color, height):
    w = int(height * 0.9)
    return _smooth(("play", color, height), (w, height), color,
                   lambda s, k: pygame.draw.polygon(s, color, [(0, 0), (w * k, height * k / 2), (0, height * k)]))


def close_icon(color, size, width=1.5):
    """An × mark."""
    def paint(s, k):
        a, b = 1 * k, (size - 1) * k
        pygame.draw.line(s, color, (a, a), (b, b), int(width * k))
        pygame.draw.line(s, color, (a, b), (b, a), int(width * k))
    return _smooth(("close", color, size, width), (size, size), color, paint)


def gradient_swatch(colors, size):
    """A small rounded strip showing a palette from bass to treble."""
    w, h = size
    key = ("swatch", tuple(colors), size)
    if key not in _shapes:
        strip = pygame.Surface((w, h), pygame.SRCALPHA)
        n = len(colors)
        for x in range(w):
            c = colors[min(n - 1, int(x / w * n))]
            pygame.draw.line(strip, (*c, 255), (x, 0), (x, h - 1))
        mask = pill((255, 255, 255), size)
        strip.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        _shapes[key] = strip
    return _shapes[key]


def blit_center(surf, img, center):
    rect = img.get_rect(center=center)
    surf.blit(img, rect)
    return rect


# ---------------------------------------------------------------- composite widgets
def keycap(surf, label, pos):
    """A small key outline with its label, e.g. [Tab]. Returns the right edge x."""
    w = max(24, text_width("key", label) + 14)
    h = 22
    x, y = pos
    surf.blit(outline(HAIRLINE, (w, h), 5), (x, y))
    text(surf, "key", label, MUTED, "center", (x + w / 2, y + h / 2 + 1))
    return x + w


def switch(surf, rect, amount, accent):
    """An on/off switch. amount animates from 0 (off) to 1 (on)."""
    x, y, w, h = rect
    off_track, on_track = HAIRLINE, accent
    track = tuple(int(a + (b - a) * amount) for a, b in zip(off_track, on_track))
    surf.blit(pill(track, (w, h)), (x, y))
    knob_d = h - 6
    knob_color = tuple(int(a + (b - a) * amount) for a, b in zip(MUTED, (30, 31, 35)))
    kx = x + 3 + (w - knob_d - 6) * amount
    surf.blit(disc(knob_color, knob_d), (int(kx), y + 3))


def readable_on(color):
    """Dark or light text, whichever reads better on `color`."""
    lum = (0.2126 * color[0] + 0.7152 * color[1] + 0.0722 * color[2]) / 255
    return (24, 25, 29) if lum > 0.45 else (250, 250, 252)
