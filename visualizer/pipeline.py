"""Samples in, bar heights and beat pulse out. Shared by the settings screen's
preview and the visualizer so they behave identically."""
from .analysis import LevelSmoother, SpectrumAnalyzer, to_bar_heights
from .beat import BeatDetector
from .gain import GainControl


class Pipeline:
    def __init__(self, rate, num_bars, auto_gain=True):
        self.gain = GainControl(auto=auto_gain)
        self.beats = BeatDetector()
        self.rate = rate
        self.num_bars = num_bars
        self._rebuild()

    def _rebuild(self):
        self.analyzer = SpectrumAnalyzer(self.rate, self.num_bars)
        self.smoother = LevelSmoother(self.num_bars)

    def configure(self, rate=None, num_bars=None):
        """Change the sample rate or bar count (rebuilds the analyzer if needed)."""
        rate = rate or self.rate
        num_bars = num_bars or self.num_bars
        if (rate, num_bars) != (self.rate, self.num_bars):
            self.rate, self.num_bars = rate, num_bars
            self._rebuild()

    def update(self, samples, dt, now):
        band_db, bass_energy = self.analyzer.analyze(samples)
        self.gain.update(band_db, dt)
        self.beats.update(bass_energy, now, dt)
        self.smoother.update(to_bar_heights(band_db, self.gain.floor()), dt)

    @property
    def levels(self):
        return self.smoother.levels

    @property
    def peaks(self):
        return self.smoother.peaks

    @property
    def pulse(self):
        return self.beats.pulse

    def is_quiet(self):
        return float(self.levels.max()) < 0.03

    def sync(self, settings, rate):
        """Match the bar count, sample rate and gain mode to the current settings."""
        self.configure(rate=rate, num_bars=settings.bars)
        if self.gain.auto != settings.auto_gain:
            self.gain.toggle_auto()
