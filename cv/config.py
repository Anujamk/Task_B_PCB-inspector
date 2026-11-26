"""All tunable numbers for the CV core live here, so they can be found, explained
and changed in one place instead of being scattered through the code."""

# --- Image loading / display (cv/io.py) ---------------------------------------

# Long side of the browser display copy. Keeps the annotation canvas sharp on a
# laptop screen without sending a 12 MP photo to the browser. Boxes are always
# stored in full-resolution pixels; the display scale maps between the two.
DISPLAY_MAX_SIDE = 1600

# JPEG quality of the display copy (display.jpg). Only for viewing, never scored.
DISPLAY_JPEG_QUALITY = 90

# --- Alignment (cv/align.py) ------------------------------------------------------

# Max relative difference between test and reference aspect ratios that is
# resized silently. Phones and editors round sizes by a few pixels; beyond this
# the resize visibly stretches parts, so the result carries a warning.
ASPECT_TOLERANCE = 0.02

# --- Part regions (cv/regions.py) ---------------------------------------------------

# Each part is scaled so its short side is this many pixels: s = min(1, 96 / short_side).
# Large parts shrink (fewer pixels = faster, noise is averaged out); small parts
# are never enlarged. 96 chosen over 32/48/64 (AI_COLLAB decision 7): at 48 the
# fine pin pitch of UP aliased and a present-but-shifted UP scored only 0.57;
# at 96 every present part stays >= 0.90, for ~19 ms per 12 MP photo (6 parts).
TARGET_SHORT_SIDE = 96

# How far a part may have drifted and still be found, as a fraction of the
# reference's long side (1.5% = 19 px at 1264 px, 60 px at 4000 px), so the
# same camera wobble is covered at any photo resolution. Evidence: the dev
# transplants drift up to ~11 px (4 px shift + 0.5 deg rotation near the edge).
SEARCH_TOLERANCE_FRAC = 0.015

# Parts whose short side is below this (full-res px) are flagged too_small:
# too few pixels for a trustworthy pattern match.
TOO_SMALL_PX = 16
