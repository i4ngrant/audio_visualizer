"""The visualizer's on-screen info. It appears when you press a key and fades
away after a few seconds, so the screen is all picture while you listen.
H shows a panel listing every key."""
import pygame

from . import config, ui
from .controls import KEY_HELP


class Hud:
    def __init__(self, now):
        self.show_keys = False
        self._last_input = now
        self._layer = None

    def poke(self, now):
        """Something changed: show the info again."""
        self._last_input = now

    def _alpha(self, now):
        idle = now - self._last_input - config.HUD_VISIBLE_FOR
        return 1.0 if idle <= 0 else max(0.0, 1.0 - idle / config.HUD_FADE)

    def draw(self, screen, now, title, detail, beat_pulse, accent):
        alpha = self._alpha(now)
        w, h = screen.get_size()
        if self._layer is None or self._layer.get_size() != (w, h):
            self._layer = pygame.Surface((w, h), pygame.SRCALPHA)

        if alpha > 0:
            layer = self._layer
            layer.fill((0, 0, 0, 0))
            ui.text(layer, "heading", title, ui.TEXT, "topleft", (40, 30))
            ui.text(layer, "small", detail, ui.MUTED, "topleft", (41, 66))

            # Beat light: a ring that fills on every detected beat, even with beat effects
            # off, which makes it easy to tune detection with [ and ].
            cx, cy = w - 48, 48
            ui.blit_center(layer, ui.ring(ui.HAIRLINE, 18, 1), (cx, cy))
            if beat_pulse > 0.05:
                d = max(4, int(4 + 10 * beat_pulse))
                ui.blit_center(layer, ui.disc(accent, d), (cx, cy))

            if not self.show_keys:
                ui.text(layer, "small", "Press H for keys", ui.FAINT, "bottomleft", (41, h - 30))
            layer.set_alpha(int(255 * alpha))
            screen.blit(layer, (0, 0))

        if self.show_keys:
            self._draw_keys(screen)

    def _draw_keys(self, screen):
        w, h = screen.get_size()
        key_col, col_w, row_h, pad = 64, 240, 34, 24     # actions line up after a fixed key column
        per_col = (len(KEY_HELP) + 1) // 2
        pw, ph = 2 * col_w + pad * 2 - 16, per_col * row_h + pad * 2 - 8
        px, py = 32, h - ph - 32
        screen.blit(ui.pill(ui.SURFACE, (pw, ph), 14), (px, py))
        screen.blit(ui.outline(ui.HAIRLINE, (pw, ph), 14), (px, py))
        for i, (keys, action) in enumerate(KEY_HELP):
            col, row = divmod(i, per_col)
            x0 = px + pad + col * col_w
            y = py + pad + row * row_h
            x = x0
            for k in keys:
                x = ui.keycap(screen, k, (x, y)) + 4
            ui.text(screen, "small", action, ui.MUTED, "midleft", (x0 + key_col, y + 11))
