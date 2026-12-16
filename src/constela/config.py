"""All tunable parameters in one place.

Changing any of these changes the fingerprints, so the database must be
rebuilt (run scripts/ingest.py again) after editing them.
"""

# Audio
SAMPLE_RATE = 11025      # Hz. Enough for music recognition (Nyquist = 5.5 kHz)

# Spectrogram
FRAME_SIZE = 2048        # samples per frame (~186 ms) -> 5.4 Hz per frequency bin
HOP_SIZE = 512           # samples between frames (~46 ms) -> ~21.5 frames per second

# Peak picking ("constellation map")
PEAK_NEIGHBORHOOD_FREQ = 20   # a peak must be the max within +-20 bins (~108 Hz) ...
PEAK_NEIGHBORHOOD_TIME = 10   # ... and within +-10 frames (~0.46 s)
PEAK_MIN_DB_ABOVE_MEDIAN = 10  # ignore peaks that are barely above the background
MIN_FREQ_BIN = 5         # skip < ~27 Hz (rumble / DC offset)
MAX_FREQ_BIN = 1023      # bins fit in 10 bits for the hash

# Hashing (pairs of peaks)
FAN_OUT = 10             # each anchor peak is paired with up to 10 later peaks
TARGET_MIN_DT = 1        # frames: target zone starts right after the anchor ...
TARGET_MAX_DT = 63       # ... and ends ~2.9 s later (6 bits)
TARGET_MAX_DF = 200      # bins: max frequency distance (~1 kHz)

# Matching
MIN_MATCH_SCORE = 8      # below this many aligned hashes -> "unknown"
MIN_SCORE_RATIO = 2.0    # best song must beat the 2nd best by this factor
