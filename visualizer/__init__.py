"""Real-time audio visualizer: captures Windows audio, runs an FFT, draws it with Pygame.

Module map (data flows top to bottom):
    audio.py       capture system audio / mic into a rolling buffer
    analysis.py    FFT -> frequency bands in dB -> smoothed bar heights
    gain.py        auto/manual gain: which loudness counts as an empty vs full bar
    beat.py        kick-drum detection from bass energy
    pipeline.py    the three above, bundled; shared by both screens
    topo.py        contour-line math for the Topographic style
    renderers.py   one drawing function per style, plus glow and flash
    background.py  graphite background with a dot grid
    stage.py       draws a full frame: background + style + effects
    ui.py          type scale, colors and smooth UI shapes
    launcher.py    the settings screen (live preview + Play)
    app.py         the visualizer screen
    hud.py         the visualizer's fading info and key panel
    window.py      the shared window
    settings.py    choices shared by both screens
    palettes.py    color palettes
    controls.py    key bindings
    config.py      every tunable number
"""
