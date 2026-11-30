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

# Feature-based alignment (step 5.1): keypoints -> ratio test -> MAGSAC homography
# -> sanity checks -> warp; any failed check falls back to resize-only.
# "homography" or "resize" (resize-only for every photo).
ALIGN_METHOD = "homography"
# "sift" or "orb" (opencv-python-headless 5.1 has no AKAZE). Comparison: step 5.1 report.
ALIGN_DETECTOR = "sift"
# Keypoints are found on a grey copy with this long side: time per photo stays
# flat from 1 MP to 12 MP, and both images give keypoints at a similar scale.
ALIGN_WORK_LONG_SIDE = 1024
ALIGN_MAX_FEATURES = 4000
# Lowe's ratio test: best match distance < this x second best. 0.75 is the usual
# value; lower drops more of the ambiguous matches from repeated PCB patterns.
ALIGN_RATIO = 0.75
# MAGSAC inlier threshold, in working-size px (scaled to reference px).
ALIGN_RANSAC_PX = 3.0
ALIGN_MAX_ITERS = 5000
# Sanity checks on the fit (cv/align.py check_homography). A fit outside any of
# them is treated as wrong and the photo is resized only, with a caveat.
ALIGN_MIN_INLIERS = 30  # consistent matches
ALIGN_MIN_INLIER_RATIO = 0.25  # consistent / ratio-test matches
ALIGN_MAX_ZOOM = 2.0  # board up to 2x bigger or smaller than with the same framing
ALIGN_MAX_ANISOTROPY = 1.3  # ratio of the two axis scales at the photo centre
ALIGN_MAX_PERSPECTIVE = 1.5  # max / min of the homography's w over the photo corners
ALIGN_MIN_COVERAGE = 0.5  # share of the reference the warped photo must cover
ALIGN_MIN_INLIER_SPREAD = 0.10  # inlier convex hull / reference area
# Snap: when the fit moves the photo's corners by at most this fraction of the
# reference's long side (vs a plain resize), resize-only is used instead of a warp:
# half the search tolerance (9.5 px at 1264 px), drift calibration jittered for.
# A near-identity warp only adds resampling blur (dev photos: sharpness 0.70 -> 0.66).
ALIGN_SNAP_FRAC = 0.0075  # = 0.5 x SEARCH_TOLERANCE_FRAC (defined below)
# A part with less than this share of its box inside the photo is "out of view":
# HIGH camera_moved caveat naming it (its verdict is kept, as for every caveat).
ALIGN_MIN_PART_IN_VIEW = 0.99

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

# --- Colour comparison (cv/score.py hsv_histogram + bhattacharyya) -----------------
# Used by the core-vs-ring check (the box's core vs the board ring around it).
# Was also the HSV histogram score, dropped as a decision signal.
# Values set at CP2 (step 2.4).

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

# The ring of board around a part: width as a fraction of the box's short side
# (clipped to the image).
RING_WIDTH_FRAC = 0.25

# --- Core-vs-ring check (cv/score.py) -------------------------------------------------
# "Pins locate, centre decides": at the ZNCC match position, the box's core is
# compared with the ring of board around the box, in the same photo.

# Core = middle fraction (per side) of the box. 60% leaves out the pin rows of
# ICs (UP: 92% of its ZNCC structure is in the outer band) and the end caps of
# passives, so the core is the body that disappears when a part is missing.
CORE_FRAC = 0.6

# Every OTHER annotated box, grown by this fraction of the image's long side, is
# cut out of a part's ring, so a missing neighbour cannot change it (normalized-
# drop run 1: U4's ring reached into Y1's box, present U4 drop 4.52; run v2 with
# the cut: 0.74). 0.003 = 4 px at 1264 px, 12 px at 4000 px.
RING_EXCLUDE_FRAC = 0.003

# --- Calibration (cv/calibrate.py) -------------------------------------------------
# Per part, N_JITTER jittered copies of the scaled padded crop give each
# check's "present" median and spread (standard deviation). Jitter ranges from
# the normalized-drop run v2 (results/normalized_drop_v2).
# 200 copies, spread = std: chosen at CP3 from results/spread_experiment. Over
# 8 calibration seeds, std was the most repeatable spread (CV of a part's spread
# 0.02-0.08 at 200 copies vs 0.03-0.14 for median - min, which rests on one
# extreme copy). 200 vs 50 copies halves that variation; cost ~8 s per board
# at dev size, ~16 s at 12 MP.
N_JITTER = 200
JITTER_SHIFT_FRAC = 0.4  # x search tolerance
JITTER_ROT_DEG = 0.5
JITTER_BRIGHTNESS = 0.15  # gain 1 +- this
JITTER_TINT = 0.05  # per-channel gain 1 +- this
JITTER_BLUR_MAX = 1.0  # Gaussian sigma, px (applied only above 0.3)
JITTER_NOISE = 2.0  # Gaussian noise sigma, 0-255 levels

# Floor on a check's spread, so a part whose jitter scores barely move does not
# turn tiny noise into a huge drop. With std it is used (all 8 seeds) by the
# core of UP, U4, U2 and D3's ZNCC: for those, the floor sets the threshold.
SPREAD_FLOOR = 0.01

# reliable = both checks can work on this part: the core stands out from the
# board (core median), the template has structure (ZNCC median), enough of the
# ring is left after neighbours are cut out, and the box is not too small.
# Board #1: core medians 0.81-0.99, ZNCC medians 0.88-0.99, rings >= 92% kept.
RELIABLE_CORE_MIN = 0.3
RELIABLE_ZNCC_MIN = 0.8
RING_MIN_KEEP = 0.30

# --- Fusion (cv/inspect.py, step 2.6) -------------------------------------------------
# drop = (median - score) / max(spread, SPREAD_FLOOR); MISSING if either check's
# drop > DROP_K. Chosen at CP3 from results/spread_experiment (std, 200 copies):
# zero-error k on board #1 for all 8 seeds between 3.01 and 4.92 (continuous);
# 3.8 sits inside with room on both sides.
DROP_K = 3.8

# --- API limits (app/storage.py, app endpoints) -----------------------------------------
# Protect the server from huge or malformed uploads. A 12 MP phone photo is ~3-8 MB.
MAX_PHOTOS = 3  # test photos per inspect request (the brief: "up to 3")
MAX_UPLOAD_MB = 30  # per file, reference and test photos
MAX_IMAGE_MP = 50  # decoded megapixels per image

# --- Photo quality caveats (cv/inspect.py) --------------------------------------------
# All soft: they never change a verdict, they add a caveat (DECISIONS #10).
# Limits set from 40 dev photos + synthetic bad photos (step 2.6 prototype).

# HIGH: matches on the edge of their search window mean the camera moved more than
# the tolerance. Fires when edge_count >= max(MIN_PARTS, ceil(MIN_FRAC * n_parts)):
# both a count and a share, so one wandering missing part never fires it.
# Dev photos: at most 1 edge match (a missing part); shift 35 px: 4 of 11.
QUALITY_EDGE_MIN_PARTS = 2
QUALITY_EDGE_MIN_FRAC = 0.3

# Brightness and sharpness are measured on board pixels (outside every part box)
# at this working long side, for reference and test alike, so 12 MP and dev
# boards give comparable numbers.
QUALITY_WORK_LONG_SIDE = 1024

# WARNING: median board brightness, test / reference. Dev photos 0.80-1.12;
# x0.6 = 0.60 and x1.4 = 1.40 cause false MISSING. Limits ~midway on a ratio scale.
QUALITY_BRIGHTNESS_MIN = 0.70
QUALITY_BRIGHTNESS_MAX = 1.25

# WARNING: variance of the Laplacian of the brightness-normalised board, test /
# reference. Dev photos (blur up to sigma 1 + noise) go down to ~0.19; blur sigma 3
# = 0.01 (7 of 11 false MISSING). Blur sigma 1.5 = 0.08 passes, its verdicts were right.
QUALITY_SHARPNESS_MIN = 0.05

# WARNING: strictly more than this share of parts MISSING. Also fires on real
# boards with many parts missing (tp_11: 5 of 6); the caveat says "if unexpected".
QUALITY_MANY_MISSING_FRAC = 0.5

# --- EXPERIMENTAL (tools/normalized_drop.py only; nothing in the app reads these) ---
# Candidate fusion rule "normalized drop, no decider": per part and check,
# drop = (jitter median - score) / max(spread, SPREAD_FLOOR); MISSING if any drop > k.

# Floor on the jitter spread, so a part whose jitter scores barely move (flat
# part) does not turn tiny noise into a huge drop.
EXP_SPREAD_FLOOR = 0.01

# Core = middle fraction (per side) of the box, compared with the ring around the box.
EXP_CORE_FRAC = 0.6

# Ring fix (run v2): every OTHER annotated box, grown by this many px, is cut
# out of a part's ring, so a missing neighbour cannot change it (run 1: U4's
# ring reached into Y1's box -> present U4 core drop 4.5). Fixed px suits the
# 1264 px dev images; would need scaling for 12 MP.
EXP_RING_EXCLUDE_DILATE_PX = 4
# Warn when a ring keeps less than this fraction of its pixels after the cut.
EXP_RING_MIN_KEEP = 0.30

# Jittered copies per part and their ranges (applied to the padded crop).
# Run 1 used 20; run v2 uses 50.
EXP_N_JITTER = 50
EXP_JITTER_SHIFT_FRAC = 0.4  # x search tolerance
EXP_JITTER_ROT_DEG = 0.5
EXP_JITTER_BRIGHTNESS = 0.15  # gain 1 +- this
EXP_JITTER_TINT = 0.05  # per-channel gain 1 +- this
EXP_JITTER_BLUR_MAX = 1.0  # Gaussian sigma, px (applied only above 0.3)
EXP_JITTER_NOISE = 2.0  # Gaussian noise sigma, 0-255 levels

# k values reported. Run 1 used (2, 3, 4, 5, 6, 8).
EXP_K_VALUES = (2.0, 2.2, 2.4, 2.6, 2.8, 3.0)

# Spread experiment (tools/spread_experiment.py): spread methods compared over
# several calibration seeds; zero-error k searched on a grid. Floor = SPREAD_FLOOR.
EXP_SPREAD_SEEDS = 8
EXP_SPREAD_COPIES = (50, 200)
EXP_K_GRID = (1.0, 4.0, 0.1)  # first, last, step

# Whole-image perturbation of the colour-matched missing images
# (tools/make_colour_matched.py), standing in for "same camera, new shot".
EXP_PERTURB_ROT_DEG = 0.5
EXP_PERTURB_SHIFT_PX = 4.0
EXP_PERTURB_BRIGHTNESS = 0.10
EXP_PERTURB_TINT = 0.05
EXP_PERTURB_BLUR_MAX = 1.0
EXP_PERTURB_NOISE = 2.0

# Pad detection for same_colour_with_pads: metal = low colourfulness and V above
# this percentile of the box. 75 found 47 of UP's 64 pins (bottom row missed);
# 65 finds 59; 55 starts picking up white silkscreen (L1: 3 -> 18 regions).
EXP_PAD_V_PERCENTILE = 65

# --- PARKED (cv/parked/ only; nothing in the app reads these) ------------------------
# Kept from the dropped histogram score in case they are needed again; delete
# together with cv/parked/ once the app works without them.

# Colour correction: per-channel gains = reference ring mean / test ring mean
# (B, G, R). Cancelled white-balance tints for the histogram score: a +-10% tint
# moved present parts to 0.60-0.75 without it, 0.03-0.04 with it. Local (per
# part) rather than one gain per photo, so uneven lighting is handled too.
# Clamped so a very dark, blown-out or covered ring cannot give extreme gains.
WB_GAIN_MIN = 0.5
WB_GAIN_MAX = 2.0

# Bhattacharyya distance (0 = same, 1 = disjoint) between box and ring above
# which a part counts as colour_distinct (its colours differ from the board).
# Gated the histogram's "clear a part" path in the old ZNCC-first fusion.
COLOUR_DISTINCT_MIN = 0.5
