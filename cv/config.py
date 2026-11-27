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

# --- Scoring (cv/score.py) ----------------------------------------------------------
# Starting values (step 2.4); tuned at CP2/CP3 against the dev numbers.

# Pixels whose colourfulness (max - min of B, G, R, 0-255) is below this are
# "greyish": black chip bodies, silver solder, white silkscreen. Their hue is
# noise, so they are binned by brightness instead of by hue.
# Colourfulness, not HSV saturation: saturation = (max - min) / max, so for a
# dark pixel a slight lighting tint gives a large saturation. With S >= 40, U4's
# dark body (77% grey in the reference) became 88% "coloured" under the
# lighting change and present U4 scored 0.80, above missing U4 (0.74). With
# colourfulness >= 25 it scores 0.30. 15 separated worse (worst margin 0.22 vs
# 0.32); 40 was similar (0.36) but leaves ~90% of every box grey.
HIST_CHROMA_MIN = 25

# Coloured pixels: 2D hue x saturation histogram. 18 hue bins = 10 degrees each
# (OpenCV hue runs 0-179), coarse enough to survive white-balance drift.
HIST_HUE_BINS = 18
HIST_SAT_BINS = 4

# Greyish pixels: brightness bins. Brightness is taken relative to the median
# brightness of the region (median -> 128), so an exposure change does not slide
# pixels across bin edges (present UP had 0.43 with absolute bins, 0.12 relative).
HIST_VAL_BINS = 8

# colour_distinct compares the part's box with a ring of board around it.
# Ring width as a fraction of the box's short side (clipped to the image).
# The same ring drives the colour correction below.
RING_WIDTH_FRAC = 0.25

# Colour correction before the histogram: per-channel gains = reference ring
# mean / test ring mean (B, G, R), applied to the test box. Cancels white-balance
# tints: a +-10% tint moved present parts to 0.60-0.75 without it, 0.03-0.04
# with it. Local (per part) rather than one gain for the whole photo, so uneven
# lighting is handled too (global mean raised present Y1 to 0.31; local 0.22).
# Gains are clamped so a ring that is very dark, blown out or covered cannot
# produce extreme corrections.
WB_GAIN_MIN = 0.5
WB_GAIN_MAX = 2.0

# Bhattacharyya distance (0 = same, 1 = disjoint) between box and ring above
# which the part counts as colour_distinct: a missing part would then change
# the box's colours, so an unchanged histogram is evidence the part is there.
COLOUR_DISTINCT_MIN = 0.5
