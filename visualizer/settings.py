"""What you choose on the settings screen. The visualizer reads these and writes
back any changes you make with the keyboard, so the settings screen always
shows the current state when you come back to it."""
from dataclasses import dataclass

from . import config


@dataclass
class Settings:
    mode: str = "topo"
    palette: str = "graphite"
    bars: int = config.DEFAULT_BARS
    use_mic: bool = False
    glow: bool = True
    beat_fx: bool = True
    auto_gain: bool = True
    trails: bool = False

    def __post_init__(self):
        self.bars = max(config.BAR_COUNTS[0], min(config.BAR_COUNTS[-1], self.bars))
