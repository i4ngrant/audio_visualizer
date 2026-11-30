"""The visualizer screen: read audio -> analyze -> draw, 60 times a second."""
import pygame

from . import config
from .controls import KEYMAP
from .hud import Hud
from .palettes import PALETTE_NAMES, accent_color
from .stage import build_frame


class Visualizer:
    def __init__(self, window, stage, pipeline, source, settings):
        self.window, self.stage, self.pipeline = window, stage, pipeline
        self.source, self.settings = source, settings
        self.hud = Hud(window.now())
        self._result = None

    # ------------------------------------------------------------ input
    def _cycle(self, attr, options, step=1):
        current = getattr(self.settings, attr)
        setattr(self.settings, attr, options[(options.index(current) + step) % len(options)])

    def _step_bars(self, direction):
        counts = config.BAR_COUNTS
        bigger = [b for b in counts if b > self.settings.bars]
        smaller = [b for b in counts if b < self.settings.bars]
        if direction > 0 and bigger:
            self.settings.bars = bigger[0]
        elif direction < 0 and smaller:
            self.settings.bars = smaller[-1]

    def handle_action(self, action):
        s = self.settings
        if action == "quit":
            self._result = "quit"
        elif action == "settings":
            self._result = "settings"
        elif action == "next_mode":
            self._cycle("mode", config.MODES)
        elif action == "next_palette":
            self._cycle("palette", PALETTE_NAMES)
        elif action == "more_bars":
            self._step_bars(+1)
        elif action == "fewer_bars":
            self._step_bars(-1)
        elif action == "more_sensitive":
            self.pipeline.gain.adjust(+1)
        elif action == "less_sensitive":
            self.pipeline.gain.adjust(-1)
        elif action == "toggle_auto_gain":
            s.auto_gain = not s.auto_gain
        elif action == "more_beats":
            self.pipeline.beats.adjust_sensitivity(+1)
        elif action == "fewer_beats":
            self.pipeline.beats.adjust_sensitivity(-1)
        elif action == "toggle_glow":
            s.glow = not s.glow
        elif action == "toggle_beat_fx":
            s.beat_fx = not s.beat_fx
        elif action == "toggle_trails":
            s.trails = not s.trails
        elif action == "toggle_keys":
            self.hud.show_keys = not self.hud.show_keys
        elif action == "toggle_fullscreen":
            self.window.toggle_fullscreen()

    def _process_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._result = "quit"
            self.window.handle_resize(event)
            if event.type == pygame.KEYDOWN and event.key in KEYMAP:
                self.handle_action(KEYMAP[event.key])
                self.hud.poke(self.window.now())
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.window.start_drag()           # drag anywhere to move the borderless window

    # ------------------------------------------------------------ drawing
    def _detail_text(self):
        s = self.settings
        parts = [f"{s.palette.capitalize()} colors", f"{s.bars} bands", self.pipeline.gain.describe()]
        if not s.glow:
            parts.append("glow off")
        if not s.beat_fx:
            parts.append("beat effects off")
        if s.trails:
            parts.append("trails on")
        if self.source.error:
            parts.append("no audio device")
        return ", ".join(parts)

    # ------------------------------------------------------------ main loop
    def run(self):
        """Returns "settings" (Esc) or "quit"."""
        dt = 1.0 / config.FPS
        while self._result is None:
            self._process_events()
            now = self.window.now()
            self.pipeline.sync(self.settings, self.source.rate)
            samples = self.source.read()
            self.pipeline.update(samples, dt, now)

            screen = self.window.screen
            accent = accent_color(self.settings.palette)
            frame = build_frame(self.pipeline, self.settings, samples, now)
            self.stage.draw(screen, frame, self.settings.mode, glow=self.settings.glow,
                            trails=self.settings.trails, accent=accent)
            self.hud.draw(screen, now, config.MODE_LABELS[self.settings.mode],
                          self._detail_text(), self.pipeline.pulse, accent)
            pygame.display.flip()
            dt = self.window.tick()
        return self._result
