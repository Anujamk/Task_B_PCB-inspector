"""PARKED code: kept for possible later use, not used by the app.

Removed from cv/score.py together with the HSV histogram score, which was
dropped as a decision signal (normalized-drop experiment, results/normalized_drop_v2):

- colour_gains.py: per-part white-balance correction from the board ring.
- colour_distinct.py: does a part's colour stand out from the board around it.

Nothing outside this folder (and tests/test_parked.py) imports it. Delete the
folder, its tests and the PARKED section of cv/config.py once the app works
without them.
"""
