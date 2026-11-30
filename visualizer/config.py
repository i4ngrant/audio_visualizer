"""Every tunable number in one place. Change things here, not in the code."""

# ---------------------------------------------------------------- audio capture
FFT_SIZE = 4096          # samples per FFT (~85 ms at 48 kHz); bigger = finer bass detail
CALLBACK_FRAMES = 512    # samples delivered per audio callback
STALE_AFTER = 0.15       # seconds without new audio before the buffer is treated as silence
FALLBACK_RATE = 48000    # sample rate assumed when no audio device could be opened

# ---------------------------------------------------------------- spectrum
BAR_COUNTS = [16, 24, 32, 48, 64, 80, 96, 112, 128]   # steps for the , and . keys
DEFAULT_BARS = 64
F_MIN, F_MAX = 30.0, 16000.0   # frequency range shown, in Hz
DB_RANGE = 60.0                # dB span between an empty bar and a full one
TILT_DB_PER_OCTAVE = 3.0       # boosts treble so high bars move as much as bass

# ---------------------------------------------------------------- bar motion (per 60 fps frame)
RISE_KEEP = 0.4          # when rising, fraction of the gap left after one frame (lower = snappier)
FALL_KEEP = 0.90         # when falling, fraction of the height kept each frame
PEAK_FALL_PER_SEC = 0.36 # how fast the peak caps drift down (screen heights per second)

# ---------------------------------------------------------------- gain
MANUAL_FLOOR_DB = -65.0  # starting floor when auto-gain is off
SENS_STEP_DB = 3.0       # how much - and = change the sensitivity
SILENCE_DB = -75.0       # quieter than this counts as silence: auto-gain holds steady
MIN_REF_DB = -55.0       # auto-gain never boosts quiet music beyond this level
HEADROOM_DB = 6.0        # room above the "typical loud" level before bars hit the top
GAIN_ATTACK = 0.3        # seconds for auto-gain to react to louder music
GAIN_RELEASE = 4.0       # seconds for auto-gain to relax after it gets quieter

# ---------------------------------------------------------------- beat detection
BASS_LO, BASS_HI = 40.0, 140.0   # kick-drum range in Hz
BEAT_SENSITIVITY = 1.45          # bass must exceed its recent average by this factor
BEAT_SENS_RANGE = (1.10, 2.50)   # limits for the [ and ] keys
BEAT_SENS_STEP = 0.05
BEAT_WINDOW = 1.0                # seconds of history used for the average
BEAT_COOLDOWN = 0.22             # minimum seconds between beats (caps at ~270 BPM)
BEAT_MIN_ENERGY = 1e-6           # ignore near-silence
PULSE_DECAY = 5.0                # how fast beat effects fade (higher = shorter, ~1/x seconds)

# ---------------------------------------------------------------- topographic mode
TOPO_RINGS = 34          # number of contour lines
TOPO_POINTS = 360        # points per line (smoothness)
TOPO_R0 = 0.07           # innermost ring radius, as a fraction of the window's short side
TOPO_SPACING = 0.0088    # distance between rings, same units
TOPO_MIN_GAP = 0.35      # rings never get closer than this fraction of the spacing (they never cross)
TOPO_SMOOTHNESS = 9      # how many "lobes" of detail the music can carve (lower = rounder)
TOPO_RESPONSE = 0.06     # seconds for the inner ring to follow the music
TOPO_RIPPLE_HZ = 24      # how fast shapes travel outward (rings per second)
TOPO_RIPPLE_DECAY = 0.985# each ring keeps this much of the shape of the one inside it
TOPO_AUDIO_AMP = 0.09    # how far the music pushes the lines
TOPO_PULSE_AMP = 0.018   # how far a beat pushes the rings outward
TOPO_PULSE_REACH = 14.0  # how many rings deep a beat is felt (bigger = the whole field moves together)
TOPO_MINOR_DIM = 0.62    # brightness of ordinary contours relative to index contours
TOPO_SPIN = 0.02         # slow rotation, radians per second
TOPO_INDEX_EVERY = 5     # every Nth line is a brighter "index contour", like on a real map
TOPO_OUTER_DIM = 0.22    # brightness of the outermost line relative to the innermost
# Slow organic drift, so the field flows even in silence:
# (lobes, amount, speed in rad/s, twist per ring in rad)
TOPO_DRIFT = [(4, 0.11, 0.22, 0.055), (3, 0.05, -0.15, -0.04),
              (6, 0.025, 0.35, 0.08), (2, 0.04, 0.09, 0.02)]

# ---------------------------------------------------------------- look
FPS = 60
WINDOW_SIZE = (1280, 720)
BORDERLESS = True                # no Windows title bar; drag empty space to move the window
APP_NAME = "Contour"
BACKGROUND = (30, 31, 35)        # graphite
DOT_COLOR = (52, 53, 60)
DOT_SPACING = 28                 # pixels between grid dots
DOT_RADIUS = 1.2
VIGNETTE = 0.28                  # how much darker the corners are
TRAIL_ALPHA = 55                 # 0-255: lower = longer motion trails
FLASH_STRENGTH = 0.05            # brightness of the background flash on a beat
GLOW_LAYERS = [(6, 0.42), (18, 0.32)]   # (shrink factor, strength): small = tight glow, big = wide halo
GLOW_BEAT_BOOST = 0.8            # extra glow on a beat
# Glow suits thin lines; on big filled shapes it washes colors out to white, so it's scaled per style.
GLOW_PER_MODE = {"topo": 1.0, "waveform": 1.0, "circular": 0.6, "bars": 0.35, "mirrored": 0.35}
HUD_VISIBLE_FOR = 3.0            # seconds the on-screen info stays after a key press
HUD_FADE = 0.6                   # seconds it takes to fade out
TRANSITION_TIME = 0.55           # settings screen -> visualizer animation, seconds

MODES = ["topo", "bars", "mirrored", "circular", "waveform"]
MODE_LABELS = {"topo": "Topographic", "bars": "Bars", "mirrored": "Mirrored",
               "circular": "Radial", "waveform": "Waveform"}
