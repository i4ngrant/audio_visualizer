# Contour

A real-time audio visualizer for Windows, written in Python. It listens to whatever your PC is playing (or your microphone), runs a Fourier transform, and turns the spectrum into moving pictures. The signature style is **Topographic**: nested contour lines, like a map of a hill, that breathe and ripple outward with the music.

![Settings screen](docs/settings.png)

## Setup

Requires Windows and Python 3.

```
py -m pip install -r requirements.txt
py main.py
```

The settings screen opens first, with a live preview. Choose a style and colors, then press **Play** (or Enter).

```
py main.py --play                         # skip the settings screen
py main.py --mic --style bars --palette neon
```

### Add it to the Start menu and desktop

```
py make_shortcut.py
```

This adds a **Contour** shortcut with its own icon to the Start menu (so Windows search finds it) and the desktop. It opens without a console window. If you move the folder, run it again.

### The window

Contour opens borderless, without a Windows title bar. Drag any empty area to move it. Close it with the × on the settings screen, `Esc` there, or `Q` in the visualizer. `F` switches to full screen. To get the normal title bar back, set `BORDERLESS = False` in `visualizer/config.py`.

![Visualizer](docs/visualizer.png)

## Styles

| Style | What it shows |
| --- | --- |
| Topographic | Contour lines shaped by the spectrum. Bass bulges the top, treble the bottom, and shapes ripple outward over about a second. Every fifth line is a brighter "index contour", as on a real map. |
| Bars | Classic spectrum bars with floating peak caps |
| Mirrored | Bars mirrored around the middle |
| Radial | Bars arranged around a circle that pulses with the bass |
| Waveform | The raw audio signal, held steady |

Colors: Graphite, Neon, Rainbow, Fire, Ocean, Synthwave, Matrix and Ice. The buttons and switches take on the palette's color.

## Keys in the visualizer

| Key | Action |
| --- | --- |
| `Space` | Next style |
| `C` | Next colors |
| `,` `.` | Less / more detail (16–128 bands) |
| `-` `=` | Less / more sensitive |
| `A` | Auto gain on/off |
| `G` | Glow on/off |
| `B` | Beat effects on/off |
| `[` `]` | Beat detection: stricter / catch more beats |
| `T` | Motion trails on/off |
| `F` | Full screen |
| `H` | Show all keys |
| `Esc` | Back to settings |
| `Q` | Quit |

The on-screen info fades after a few seconds and returns when you press a key. To rebind keys, edit `KEYMAP` in `visualizer/controls.py`.

## How it works

Each frame (60 per second), the data goes through these steps:

```
audio.py      system audio → rolling buffer of the newest 4096 samples
analysis.py   Hann window → FFT → 16–128 log-spaced bands in dB
gain.py       picks the dB level that counts as silent vs. full (auto or manual)
analysis.py   dB → 0–1 levels, smoothed so they rise fast and fall gently
beat.py       bass energy (40–140 Hz) jumps above its 1-second average → beat
topo.py       levels → contour rings (for the Topographic style)
stage.py      graphite background + the style's drawing + glow + beat flash
```

| File | What's in it |
| --- | --- |
| `main.py` | Command-line options; switches between the settings screen and the visualizer |
| `visualizer/launcher.py` | The settings screen with live preview and the Play transition |
| `visualizer/app.py` | The visualizer screen and its keyboard actions |
| `visualizer/stage.py` | Draws a full frame: background, visualization, glow, flash |
| `visualizer/renderers.py` | One drawing function per style |
| `visualizer/topo.py` | The contour-line math (numpy only) |
| `visualizer/background.py` | Graphite background with vignette and dot grid |
| `visualizer/ui.py` | Type scale, colors and smooth (anti-aliased) UI shapes |
| `visualizer/hud.py` | The visualizer's fading info and key panel |
| `visualizer/pipeline.py` | Audio → levels and beat pulse, shared by both screens |
| `visualizer/audio.py` | WASAPI loopback/mic capture; falls back to silence if no device |
| `visualizer/analysis.py`, `gain.py`, `beat.py` | FFT and bands, gain, beat detection |
| `visualizer/palettes.py` | Color palettes |
| `visualizer/settings.py` | The choices shared by both screens |
| `visualizer/controls.py` | Key bindings |
| `visualizer/window.py` | The borderless window, full screen and dragging |
| `visualizer/config.py` | Every tunable number |
| `make_shortcut.py` | Creates the Start menu and desktop shortcuts |
| `tools/make_icon.py` | Redraws the app icon in `assets/` |

### Customizing

- **New palette:** add a list of RGB colors to `PALETTES` in `palettes.py`. It appears on the settings screen and in the `C` rotation automatically.
- **New style:** write a `draw_<name>(surface, frame)` function in `renderers.py`, add it to `RENDERERS`, and add the name to `MODES` and `MODE_LABELS` in `config.py`.
- **Tuning:** contour count and spacing, ripple speed, glow, background dots, beat sensitivity and more are all in `config.py`.

## Tests

The signal processing and contour math are tested with synthetic audio: a 120 BPM drum pattern played loud and quiet, pure tones, silence, and random input to confirm contour lines never cross. The tests only need numpy:

```
py -m pip install pytest
py -m pytest
```
