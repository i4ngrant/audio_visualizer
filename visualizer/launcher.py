"""The settings screen: pick a style, colors and options, with a live preview,
then press Play. The preview slides to the center and the menu fades away,
so going into the visualizer is one continuous motion."""
import math
from dataclasses import dataclass

import pygame

from . import config, ui
from .palettes import PALETTE_NAMES, accent_color, palette_colors
from .stage import build_frame

COLUMN_W = 340
ROW_H = 46
GROUP_GAP = 16
VALUE_BOX = 170               # width of the "‹ value ›" area on the right of each row


@dataclass
class Row:
    key: str                  # Settings attribute it changes
    label: str
    choices: list = None      # None means an on/off switch
    group: int = 0            # rows are spaced into groups: look, sound, effects


ROWS = [
    Row("mode", "Style", config.MODES, 0),
    Row("palette", "Colors", PALETTE_NAMES, 0),
    Row("bars", "Detail", config.BAR_COUNTS, 0),
    Row("use_mic", "Listen to", [False, True], 1),
    Row("auto_gain", "Auto gain", None, 1),
    Row("glow", "Glow", None, 2),
    Row("beat_fx", "Beat effects", None, 2),
]
PLAY = len(ROWS)              # focus index of the Play button


def _ease(u):
    """Ease in-out cubic: slow start, quick middle, soft landing."""
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


class Launcher:
    def __init__(self, window, stage, pipeline, source, settings, animate_in=False):
        self.window, self.stage, self.pipeline = window, stage, pipeline
        self.source, self.settings = source, settings
        self.focus = 0
        self.hover_play = False
        self.hover_close = False
        self._progress = 0.0 if animate_in else 1.0   # 1 = menu fully shown, 0 = visualizer
        self._target = 1.0
        self._demo_mix = 1.0 if pipeline.is_quiet() else 0.0
        self._switch_anim = {r.key: float(getattr(settings, r.key)) for r in ROWS if r.choices is None}
        self._hit_rows = []       # (rect, row index) from the last frame, for the mouse
        self._hit_play = None
        self._overlay = None

    # ------------------------------------------------------------ layout
    def _layout(self):
        w, h = self.window.size
        x = max(56, int(w * 0.07))
        groups = len({r.group for r in ROWS})
        block_h = 52 + 14 + 22 + 48 + len(ROWS) * ROW_H + (groups - 1) * GROUP_GAP + 32 + 52
        top = max(40, (h - block_h) // 2 - 10)
        return x, top

    def _preview_geometry(self):
        """Where the preview sits while the menu is open."""
        w, _ = self.window.size
        x, _ = self._layout()
        menu_right = x + COLUMN_W
        center = (menu_right + w) / 2
        return center - w / 2, menu_right + 200      # (shift right, fully visible from x)

    # ------------------------------------------------------------ values
    def _value_label(self, row):
        v = getattr(self.settings, row.key)
        if row.key == "mode":
            return config.MODE_LABELS[v]
        if row.key == "palette":
            return v.capitalize()
        if row.key == "bars":
            return f"{v} bands"
        if row.key == "use_mic":
            if self.source.error and self.source.use_mic == v:
                return "Not available"
            return "Microphone" if v else "System audio"
        return ""

    def _change(self, index, direction):
        if index == PLAY:
            return
        row = ROWS[index]
        value = getattr(self.settings, row.key)
        if row.choices is None:
            setattr(self.settings, row.key, not value)
        else:
            i = row.choices.index(value)
            setattr(self.settings, row.key, row.choices[(i + direction) % len(row.choices)])
        if row.key == "use_mic":
            self.source.open(self.settings.use_mic)

    def _play(self):
        self._target = 0.0

    # ------------------------------------------------------------ input
    def _handle(self, event):
        if event.type == pygame.QUIT:
            return "quit"
        self.window.handle_resize(event)
        if self._target == 0.0:
            return None                        # already on our way out
        if event.type == pygame.KEYDOWN:
            shift = event.mod & pygame.KMOD_SHIFT
            if event.key == pygame.K_ESCAPE:
                return "quit"
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._play()
            elif event.key == pygame.K_SPACE:
                if self.focus == PLAY:
                    self._play()
                else:
                    self._change(self.focus, +1)
            elif event.key == pygame.K_TAB:
                self.focus = (self.focus + (-1 if shift else 1)) % (PLAY + 1)
            elif event.key in (pygame.K_PERIOD, pygame.K_RIGHT):
                self._change(self.focus, +1)
            elif event.key in (pygame.K_COMMA, pygame.K_LEFT):
                self._change(self.focus, -1)
            elif event.key == pygame.K_DOWN:
                self.focus = min(PLAY, self.focus + 1)
            elif event.key == pygame.K_UP:
                self.focus = max(0, self.focus - 1)
            elif event.key == pygame.K_f:
                self.window.toggle_fullscreen()
        elif event.type == pygame.MOUSEMOTION:
            self._update_hover(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._close_rect().collidepoint(event.pos):
                return "quit"
            if self._hit_play and self._hit_play.collidepoint(event.pos):
                self._play()
                return None
            for rect, i in self._hit_rows:
                if rect.collidepoint(event.pos):
                    self.focus = i
                    # Clicking the left half of the value steps back, anywhere else steps forward.
                    value_mid = rect.right - VALUE_BOX / 2
                    back = ROWS[i].choices is not None and rect.right - VALUE_BOX <= event.pos[0] < value_mid
                    self._change(i, -1 if back else +1)
                    return None
            self.window.start_drag()           # empty space: move the borderless window
        return None

    def _close_rect(self):
        w, _ = self.window.size
        return pygame.Rect(w - 64, 16, 48, 48)

    def _update_hover(self, pos):
        over = False
        for rect, i in self._hit_rows:
            if rect.collidepoint(pos):
                self.focus, over = i, True
        self.hover_play = bool(self._hit_play and self._hit_play.collidepoint(pos))
        if self.hover_play:
            self.focus, over = PLAY, True
        self.hover_close = self._close_rect().collidepoint(pos)
        over = over or self.hover_close
        try:
            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if over else pygame.SYSTEM_CURSOR_ARROW)
        except (AttributeError, pygame.error):
            pass

    # ------------------------------------------------------------ drawing
    def _draw_row(self, surf, row, index, x, y, accent):
        focused = index == self.focus
        mid = y + ROW_H // 2
        rect = pygame.Rect(x - 20, y, COLUMN_W + 20, ROW_H)
        self._hit_rows.append((rect, index))

        if focused:
            surf.blit(ui.pill(accent, (3, 18)), (x - 20, mid - 9))
        ui.text(surf, "body", row.label, ui.TEXT if focused else ui.MUTED, "midleft", (x, mid))

        right = x + COLUMN_W
        if row.choices is None:
            ui.switch(surf, (right - 44, mid - 12, 44, 24), self._switch_anim[row.key], accent)
            return

        box_left = right - VALUE_BOX
        arrow = ui.MUTED if focused else ui.FAINT
        ui.text(surf, "value", "‹", arrow, "midleft", (box_left, mid - 1))
        ui.text(surf, "value", "›", arrow, "midright", (right, mid - 1))
        label = self._value_label(row)
        color = ui.WARN if label == "Not available" else ui.TEXT
        center = box_left + VALUE_BOX / 2
        if row.key == "palette":
            swatch = ui.gradient_swatch(palette_colors(self.settings.palette, 24), (22, 8))
            total = 22 + 9 + ui.text_width("value", label)
            sx = center - total / 2
            surf.blit(swatch, (int(sx), mid - 4))
            ui.text(surf, "value", label, color, "midleft", (sx + 31, mid))
        else:
            ui.text(surf, "value", label, color, "center", (center, mid))

    def _draw_menu(self, surf, accent):
        self._hit_rows = []
        x, y = self._layout()

        ui.text(surf, "title", config.APP_NAME, ui.TEXT, "topleft", (x - 3, y))
        y += 52 + 14
        ui.text(surf, "body", "A visualizer for whatever your PC is playing.", ui.MUTED, "topleft", (x, y))
        y += 22 + 48

        group = ROWS[0].group
        for i, row in enumerate(ROWS):
            if row.group != group:
                group = row.group
                y += GROUP_GAP
            self._draw_row(surf, row, i, x, y, accent)
            y += ROW_H

        # Play button
        y += 32
        bw, bh = 152, 52
        fill = accent if not self.hover_play else tuple(min(255, int(c * 1.08 + 6)) for c in accent)
        if self.focus == PLAY:
            surf.blit(ui.outline(accent, (bw + 10, bh + 10), (bh + 10) // 2, 2), (x - 5, y - 5))
        surf.blit(ui.pill(fill, (bw, bh)), (x, y))
        ink = ui.readable_on(fill)
        label_w = ui.text_width("button", "Play")
        icon = ui.play_icon(ink, 14)
        gx = x + (bw - (icon.get_width() + 10 + label_w)) / 2
        surf.blit(icon, (int(gx), y + bh // 2 - 7))
        ui.text(surf, "button", "Play", ink, "midleft", (gx + icon.get_width() + 10, y + bh / 2))
        self._hit_play = pygame.Rect(x, y, bw, bh)

        # Close button (the window has no title bar)
        close = self._close_rect()
        if self.hover_close:
            ui.blit_center(surf, ui.disc(ui.HAIRLINE, 36), close.center)
        ui.blit_center(surf, ui.close_icon(ui.TEXT if self.hover_close else ui.MUTED, 14), close.center)

        # Footer: how to drive it from the keyboard
        _, h = self.window.size
        fx, fy = x, h - 46
        for keys, action in [(["Tab"], "Move"), ([",", "."], "Change"), (["Enter"], "Play"), (["F"], "Full screen")]:
            for k in keys:
                fx = ui.keycap(surf, k, (fx, fy)) + 4
            r = ui.text(surf, "small", action, ui.FAINT, "midleft", (fx + 4, fy + 11))
            fx = r.right + 22

    # ------------------------------------------------------------ main loop
    def run(self):
        """Returns "visualizer" when Play finishes animating, or "quit"."""
        dt = 1.0 / config.FPS
        while True:
            for event in pygame.event.get():
                result = self._handle(event)
                if result:
                    return result

            now = self.window.now()
            self.pipeline.sync(self.settings, self.source.rate)
            samples = self.source.read()
            self.pipeline.update(samples, dt, now)

            # Fade the demo spectrum in when it's quiet, out when music plays.
            target_demo = 1.0 if self.pipeline.is_quiet() else 0.0
            self._demo_mix += (target_demo - self._demo_mix) * (1 - math.exp(-dt / 0.6))
            for key in self._switch_anim:
                goal = float(getattr(self.settings, key))
                self._switch_anim[key] += (goal - self._switch_anim[key]) * (1 - math.exp(-dt / 0.06))

            # Menu <-> visualizer animation.
            step = dt / config.TRANSITION_TIME
            if self._progress < self._target:
                self._progress = min(self._target, self._progress + step)
            elif self._progress > self._target:
                self._progress = max(self._target, self._progress - step)
            e = _ease(self._progress)

            screen = self.window.screen
            accent = accent_color(self.settings.palette)
            shift, clear_x = self._preview_geometry()
            frame = build_frame(self.pipeline, self.settings, samples, now, self._demo_mix * e)
            self.stage.draw(screen, frame, self.settings.mode, glow=self.settings.glow,
                            accent=accent, offset_x=shift * e, fade_left_of=clear_x, fade=e)

            # The menu fades last on the way in and first on the way out.
            menu_alpha = max(0.0, min(1.0, (e - 0.35) / 0.65))
            if menu_alpha > 0:
                if self._overlay is None or self._overlay.get_size() != screen.get_size():
                    self._overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
                self._overlay.fill((0, 0, 0, 0))
                self._draw_menu(self._overlay, accent)
                self._overlay.set_alpha(int(255 * menu_alpha))
                screen.blit(self._overlay, (0, 0))

            pygame.display.flip()
            dt = self.window.tick()

            if self._target == 0.0 and self._progress == 0.0:
                try:
                    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                except (AttributeError, pygame.error):
                    pass
                return "visualizer"
