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
