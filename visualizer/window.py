"""The app window, shared by the settings screen and the visualizer.

It opens borderless (no Windows title bar). Drag any empty area to move it,
F switches to true full screen.
"""
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("SDL_VIDEO_CENTERED", "1")      # open in the middle of the screen

import pygame

from . import config

ICON = Path(__file__).resolve().parent.parent / "assets" / "icon.png"


class Window:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(config.APP_NAME)
        try:
            pygame.display.set_icon(pygame.image.load(str(ICON)))   # taskbar icon
        except Exception:
            pass
        self.fullscreen = False
        self.screen = self._open_windowed()
        self.clock = pygame.time.Clock()
        self._start = time.perf_counter()

    def _open_windowed(self):
        flags = pygame.NOFRAME if config.BORDERLESS else pygame.RESIZABLE
        return pygame.display.set_mode(config.WINDOW_SIZE, flags)

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = self._open_windowed()

    def start_drag(self):
        """Move the borderless window with the mouse, like dragging a title bar.
        Uses the Windows API; does nothing elsewhere or in full screen."""
        if self.fullscreen or not config.BORDERLESS or sys.platform != "win32":
            return
        try:
            import ctypes
            hwnd = pygame.display.get_wm_info()["window"]
            ctypes.windll.user32.ReleaseCapture()
            ctypes.windll.user32.SendMessageW(hwnd, 0x00A1, 2, 0)   # WM_NCLBUTTONDOWN on the "caption"
        except Exception:
            pass

    def handle_resize(self, event):
        if event.type == pygame.VIDEORESIZE:
            self.screen = pygame.display.get_surface()

    def tick(self):
        """Wait for the next frame; returns seconds since the last one (capped)."""
        return min(self.clock.tick(config.FPS) / 1000.0, 0.1)

    def now(self):
        """Seconds since the app started."""
        return time.perf_counter() - self._start

    @property
    def size(self):
        return self.screen.get_size()
