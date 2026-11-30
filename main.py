"""Start the visualizer.

    py main.py                              # open the settings screen
    py main.py --play                       # skip straight to the visualizer
    py main.py --mic --style bars --palette neon
"""
import argparse

import pygame

from visualizer import config
from visualizer.app import Visualizer
from visualizer.audio import AudioSource
from visualizer.launcher import Launcher
from visualizer.palettes import PALETTE_NAMES
from visualizer.pipeline import Pipeline
from visualizer.settings import Settings
from visualizer.stage import Stage
from visualizer.window import Window


def parse_args():
    parser = argparse.ArgumentParser(description="Real-time audio visualizer")
    parser.add_argument("--mic", action="store_true",
                        help="listen to the microphone instead of system audio")
    parser.add_argument("--style", choices=config.MODES, default="topo", help="starting style")
    parser.add_argument("--palette", choices=PALETTE_NAMES, default="graphite",
                        help="starting colors")
    parser.add_argument("--bars", type=int, default=config.DEFAULT_BARS,
                        help=f"number of bands, {config.BAR_COUNTS[0]}-{config.BAR_COUNTS[-1]}")
    parser.add_argument("--play", action="store_true", help="skip the settings screen")
    return parser.parse_args()


def main():
    args = parse_args()
    settings = Settings(mode=args.style, palette=args.palette, bars=args.bars, use_mic=args.mic)

    source = AudioSource(settings.use_mic)
    if source.error:
        print(f"Could not open audio device: {source.error}")
    else:
        print(f"Capturing from: {source.device_name} @ {source.rate} Hz")

    window = Window()
    stage = Stage()
    pipeline = Pipeline(source.rate, settings.bars, settings.auto_gain)

    # Settings screen <-> visualizer until one of them says "quit".
    screen = "visualizer" if args.play else "settings"
    came_back = False
    try:
        while screen != "quit":
            if screen == "settings":
                screen = Launcher(window, stage, pipeline, source, settings, animate_in=came_back).run()
            else:
                screen = Visualizer(window, stage, pipeline, source, settings).run()
                came_back = True
    finally:
        source.close()
        pygame.quit()


if __name__ == "__main__":
    main()
