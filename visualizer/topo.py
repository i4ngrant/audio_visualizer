"""The math behind the topographic mode (numpy only, no drawing).

Picture a contour map of a hill. Each line is a ring around the center:

  * The innermost ring follows the music live. The spectrum is wrapped
    around the circle (bass at the top, treble at the bottom, mirrored left
    and right) and smoothed so it bulges instead of spiking.
  * Every 1/TOPO_RIPPLE_HZ seconds each ring takes on the shape of the ring
    inside it, so shapes ripple outward like waves.
  * A few slow sine waves with a small twist per ring keep everything
    drifting and curling, even in silence.
  * Rings are never allowed to cross, which is what makes it read as a map.
"""
import numpy as np

from . import config

_TOP = -np.pi / 2


class TopoField:
    def __init__(self, rings=config.TOPO_RINGS, points=config.TOPO_POINTS):
        self.rings = rings
        self.theta = np.linspace(0.0, 2 * np.pi, points, endpoint=False)
        self.history = np.zeros((rings, points))   # audio shape of each ring
        self._live = np.zeros(points)
        self._since_step = 0.0
        self._last_t = None

        self._k = np.arange(rings)[:, None]                 # ring index as a column
        self._keep = config.TOPO_RIPPLE_DECAY ** self._k    # outer rings echo a little less
        # 0 at the top of the circle, 1 at the bottom, the same on both sides.
        self._phi = np.abs(((self.theta - _TOP + np.pi) % (2 * np.pi)) - np.pi) / np.pi
        # Low-pass filter: keep the first few harmonics, fading them out gently.
        n_harm = len(np.fft.rfftfreq(points))
        k_max = config.TOPO_SMOOTHNESS
        self._lowpass = np.zeros(n_harm)
        self._lowpass[:k_max + 1] = np.cos(np.linspace(0, np.pi / 2, k_max + 1)) ** 2
        self._lowpass[0] = 1.0

    def audio_shape(self, levels):
        """Wrap the bar levels around the circle and smooth them into a soft outline."""
        levels = np.asarray(levels, dtype=float)
        raw = np.interp(self._phi * (len(levels) - 1), np.arange(len(levels)), levels)
        return np.fft.irfft(np.fft.rfft(raw) * self._lowpass, n=len(self.theta))

    def update(self, levels, t):
        """Feed the current bar levels (0..1) at time t (seconds)."""
        dt = 0.0 if self._last_t is None else min(max(t - self._last_t, 0.0), 0.1)
        self._last_t = t

        target = self.audio_shape(levels)
        follow = 1.0 if dt == 0 else 1.0 - np.exp(-dt / config.TOPO_RESPONSE)
        self._live += (target - self._live) * follow

        # Push shapes one ring outward at a steady rate.
        step = 1.0 / config.TOPO_RIPPLE_HZ
        self._since_step += dt
        while self._since_step >= step:
            self.history[1:] = self.history[:-1]
            self._since_step -= step
        self.history[0] = self._live

    def radii(self, size, t, pulse=0.0):
        """Radius of every point of every ring, in pixels: shape (rings, points)."""
        k, th = self._k, self.theta[None, :]

        # Blend toward the next step so the outward motion is continuous, not stepped.
        frac = self._since_step * config.TOPO_RIPPLE_HZ
        shape = self.history.copy()
        shape[1:] = self.history[1:] * (1 - frac) + self.history[:-1] * frac

        drift = sum(amp * np.sin(lobes * th + speed * t + k * twist)
                    for lobes, amp, speed, twist in config.TOPO_DRIFT)
        base = size * (config.TOPO_R0 + k * config.TOPO_SPACING)
        r = (base * (1.0 + drift)
             + size * config.TOPO_AUDIO_AMP * shape * self._keep
             + size * config.TOPO_PULSE_AMP * pulse * np.exp(-k / config.TOPO_PULSE_REACH))

        # Contour lines never cross: each ring stays at least min_gap outside the last.
        min_gap = size * config.TOPO_SPACING * config.TOPO_MIN_GAP
        return np.maximum.accumulate(r - k * min_gap, axis=0) + k * min_gap

    def points(self, cx, cy, size, t, pulse=0.0):
        """(x, y) of every point of every ring: shape (rings, points, 2)."""
        r = self.radii(size, t, pulse)
        angle = self.theta[None, :] + config.TOPO_SPIN * t
        return np.stack((cx + r * np.cos(angle), cy + r * np.sin(angle)), axis=-1)


def demo_levels(n, t):
    """A gentle, made-up spectrum for previews when nothing is playing."""
    x = np.linspace(0.0, 1.0, n)
    wave = (0.55 + 0.25 * np.sin(2 * np.pi * (1.3 * x - 0.11 * t))
            + 0.15 * np.sin(2 * np.pi * (3.1 * x + 0.23 * t)))
    return np.clip(wave * (1.0 - 0.45 * x), 0.0, 1.0)
