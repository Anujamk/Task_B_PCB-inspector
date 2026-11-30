# Evaluation: test_board_1, parts_experiment.json

k = 3.8; spread floor 0.01; alignment homography (sift); 11 parts; 18 dev photos (headline); 22 colour-matched fakes; 90 camera-moved photos (5 synthetic moves of each dev photo). Only the dev photos count in the headline; the others are separate groups.

## 1. Calibration

7.9 s for 11 parts.

| part | zncc median | zncc spread | core median | core spread | ring kept | reliable | warnings |
|---|---|---|---|---|---|---|---|
| UP | 0.926 | 0.043 | 0.936 | 0.007 | 91% | yes | - |
| U4 | 0.953 | 0.026 | 0.930 | 0.007 | 93% | yes | - |
| U2 | 0.974 | 0.012 | 0.803 | 0.005 | 100% | yes | - |
| L1 | 0.978 | 0.013 | 0.926 | 0.011 | 100% | yes | - |
| Y1 | 0.970 | 0.013 | 0.984 | 0.011 | 97% | yes | - |
| D3 | 0.985 | 0.005 | 0.966 | 0.019 | 100% | yes | - |
| C5_top | 0.965 | 0.016 | 0.958 | 0.025 | 100% | yes | - |
| C7 | 0.968 | 0.014 | 0.969 | 0.026 | 100% | yes | - |
| R1 | 0.968 | 0.015 | 0.952 | 0.029 | 100% | yes | - |
| R3_b | 0.966 | 0.016 | 0.967 | 0.022 | 100% | yes | - |
| R4 | 0.940 | 0.031 | 0.874 | 0.063 | 100% | yes | - |

## 2. Accuracy (MISSING = positive)

| group | part checks | TP | FP | FN | TN | precision | recall | photos fully correct |
|---|---|---|---|---|---|---|---|---|
| dev photos (headline) | 198 | 31 | 0 | 0 | 167 | 1.000 | 1.000 | 18/18 |
| colour-matched fakes | 242 | 22 | 0 | 0 | 220 | 1.000 | 1.000 | 22/22 |
| camera-moved (synthetic) | 990 | 155 | 1 | 0 | 834 | 0.994 | 1.000 | 89/90 |

False alarms on complete boards (perturbed controls): 0 of 33 part checks on 3 photos.

### Per set (still photos)

| set | group | part checks | TP | FP | FN | precision | recall |
|---|---|---|---|---|---|---|---|
| flat_same_colour | colour-matched | 121 | 11 | 0 | 0 | 1.000 | 1.000 |
| gemini | dev | 33 | 7 | 0 | 0 | 1.000 | 1.000 |
| perturbed | dev | 33 | 0 | 0 | 0 | - | - |
| same_colour_with_pads | colour-matched | 121 | 11 | 0 | 0 | 1.000 | 1.000 |
| transplant | dev | 132 | 24 | 0 | 0 | 1.000 | 1.000 |

### Per part (dev photos)

| part | missing cases | TP | FP | FN | precision | recall |
|---|---|---|---|---|---|---|
| UP | 5 | 5 | 0 | 0 | 1.000 | 1.000 |
| U4 | 1 | 1 | 0 | 0 | 1.000 | 1.000 |
| U2 | 6 | 6 | 0 | 0 | 1.000 | 1.000 |
| L1 | 6 | 6 | 0 | 0 | 1.000 | 1.000 |
| Y1 | 6 | 6 | 0 | 0 | 1.000 | 1.000 |
| D3 | 7 | 7 | 0 | 0 | 1.000 | 1.000 |
| C5_top | 0 | 0 | 0 | 0 | - | - |
| C7 | 0 | 0 | 0 | 0 | - | - |
| R1 | 0 | 0 | 0 | 0 | - | - |
| R3_b | 0 | 0 | 0 | 0 | - | - |
| R4 | 0 | 0 | 0 | 0 | - | - |

## 3. Separation per part (still photos: dev + colour-matched)

Drop = max of the two checks' normalized drops. A present part needs drop <= k, a missing one drop > k.

| part | worst present drop | room below k | smallest missing drop | room above k | missing cases |
|---|---|---|---|---|---|
| UP | 2.626 | 1.174 | 5.780 | 1.980 | 7 |
| U4 | 2.982 | 0.818 | 7.169 | 3.369 | 3 |
| U2 | 1.922 | 1.878 | 14.081 | 10.281 | 8 |
| L1 | 2.329 | 1.471 | 41.550 | 37.750 | 8 |
| Y1 | 1.830 | 1.970 | 24.361 | 20.561 | 8 |
| D3 | 2.658 | 1.142 | 13.019 | 9.219 | 9 |
| C5_top | 1.518 | 2.282 | 14.831 | 11.031 | 2 |
| C7 | 1.587 | 2.213 | 10.246 | 6.446 | 2 |
| R1 | 1.936 | 1.864 | 9.030 | 5.230 | 2 |
| R3_b | 2.115 | 1.685 | 8.913 | 5.113 | 2 |
| R4 | 2.031 | 1.769 | 7.340 | 3.540 | 2 |

Wrong part verdicts (all groups): 1:

- U4 in tp_05_D3.webp @ rotate 3 deg (camera-moved): label PRESENT, verdict MISSING, zncc drop 3.9, core drop 1.4

## 4. Photos (still)

| photo | group | verdict | display | missing | caveats |
|---|---|---|---|---|---|
| complete_01.webp | dev | OK | ok_green | - | - |
| missing_L1_U2.webp | dev | MISSING | missing | U2, L1 | - |
| missing_Y1_D3.webp | dev | MISSING | missing | Y1, D3 | - |
| missing_UP_Y1_D3_lighting_changes.webp | dev | MISSING | missing | UP, Y1, D3 | - |
| tp_01_UP.webp | dev | MISSING | missing | UP | - |
| tp_02_U2.webp | dev | MISSING | missing | U2 | - |
| tp_03_L1.webp | dev | MISSING | missing | L1 | - |
| tp_04_Y1.webp | dev | MISSING | missing | Y1 | - |
| tp_05_D3.webp | dev | MISSING | missing | D3 | - |
| tp_06_UP_L1.webp | dev | MISSING | missing | UP, L1 | - |
| tp_07_U2_D3.webp | dev | MISSING | missing | U2, D3 | - |
| tp_08_L1_Y1.webp | dev | MISSING | missing | L1, Y1 | - |
| tp_09_UP_U2_D3.webp | dev | MISSING | missing | UP, U2, D3 | - |
| tp_10_L1_U2_Y1_D3.webp | dev | MISSING | missing | U2, L1, Y1, D3 | - |
| tp_11_UP_U2_L1_Y1_D3.webp | dev | MISSING | missing | UP, U2, L1, Y1, D3 | - |
| complete_02.webp | dev | OK | ok_green | - | - |
| complete_03.webp | dev | OK | ok_green | - | - |
| tp_12_U4.webp | dev | MISSING | missing | U4 | - |
| cm_flat_same_colour_UP.png | colour-matched | MISSING | missing | UP | - |
| cm_flat_same_colour_U4.png | colour-matched | MISSING | missing | U4 | - |
| cm_flat_same_colour_U2.png | colour-matched | MISSING | missing | U2 | - |
| cm_flat_same_colour_L1.png | colour-matched | MISSING | missing | L1 | - |
| cm_flat_same_colour_Y1.png | colour-matched | MISSING | missing | Y1 | - |
| cm_flat_same_colour_D3.png | colour-matched | MISSING | missing | D3 | - |
| cm_flat_same_colour_C5_top.png | colour-matched | MISSING | missing | C5_top | - |
| cm_flat_same_colour_C7.png | colour-matched | MISSING | missing | C7 | - |
| cm_flat_same_colour_R1.png | colour-matched | MISSING | missing | R1 | - |
| cm_flat_same_colour_R3_b.png | colour-matched | MISSING | missing | R3_b | - |
| cm_flat_same_colour_R4.png | colour-matched | MISSING | missing | R4 | - |
| cm_same_colour_with_pads_UP.png | colour-matched | MISSING | missing | UP | - |
| cm_same_colour_with_pads_U4.png | colour-matched | MISSING | missing | U4 | - |
| cm_same_colour_with_pads_U2.png | colour-matched | MISSING | missing | U2 | - |
| cm_same_colour_with_pads_L1.png | colour-matched | MISSING | missing | L1 | - |
| cm_same_colour_with_pads_Y1.png | colour-matched | MISSING | missing | Y1 | - |
| cm_same_colour_with_pads_D3.png | colour-matched | MISSING | missing | D3 | - |
| cm_same_colour_with_pads_C5_top.png | colour-matched | MISSING | missing | C5_top | - |
| cm_same_colour_with_pads_C7.png | colour-matched | MISSING | missing | C7 | - |
| cm_same_colour_with_pads_R1.png | colour-matched | MISSING | missing | R1 | - |
| cm_same_colour_with_pads_R3_b.png | colour-matched | MISSING | missing | R3_b | - |
| cm_same_colour_with_pads_R4.png | colour-matched | MISSING | missing | R4 | - |

Caveat counts: none

## 5. Camera moved (synthetic, separate group)

Every dev photo warped by a known camera move, then inspected with the app's feature-based alignment (sift keypoints -> homography) and again with resize-only alignment. Edges are replicated, so a part that leaves the frame shows smeared border pixels.

| move | aligned: photos right | part errors | HIGH caveat | fallbacks | resize-only: photos right | part errors | HIGH caveat |
|---|---|---|---|---|---|---|---|
| shift 25,15 px | 18/18 | 0 | 0 | 0 | 0/18 | 153 | 18 |
| rotate 3 deg | 17/18 | 1 | 17 | 0 | 0/18 | 159 | 9 |
| rotate 8 deg, zoom 0.85 | 18/18 | 0 | 0 | 0 | 0/18 | 167 | 13 |
| zoom 0.8 | 18/18 | 0 | 0 | 0 | 0/18 | 167 | 17 |
| tilt 0.12, zoom 0.9 | 18/18 | 0 | 0 | 0 | 0/18 | 167 | 18 |

Aligned errors on a photo carrying a HIGH caveat (user told to retake): 1 of 1.

## 6. Choosing k: zero-error range and leave-one-part-out

Zero-error range = every k that gets every part check right (worst present drop <= k < smallest missing drop). Only one board exists, so leave-one-board-out is replaced by leave-one-part-out: k is set to the middle of the other parts' range, then tested on the part left out.

| rows | lowest k | highest k (exclusive) | k = 3.8 inside |
|---|---|---|---|
| dev photos | 2.982 | 26.691 | yes |
| dev + colour-matched | 2.982 | 5.780 | yes |
| camera-moved (aligned) | 3.859 | 23.590 | NO |

Leave-one-part-out on the still photos:

| part left out | others: k range | k chosen | part's own range | errors on the part |
|---|---|---|---|---|
| UP | 2.982 to 7.169 | 5.076 | 2.626 to 5.780 | 0 |
| U4 | 2.658 to 5.780 | 4.219 | 2.982 to 7.169 | 0 |
| U2 | 2.982 to 5.780 | 4.381 | 1.922 to 14.081 | 0 |
| L1 | 2.982 to 5.780 | 4.381 | 2.329 to 41.550 | 0 |
| Y1 | 2.982 to 5.780 | 4.381 | 1.830 to 24.361 | 0 |
| D3 | 2.982 to 5.780 | 4.381 | 2.658 to 13.019 | 0 |
| C5_top | 2.982 to 5.780 | 4.381 | 1.518 to 14.831 | 0 |
| C7 | 2.982 to 5.780 | 4.381 | 1.587 to 10.246 | 0 |
| R1 | 2.982 to 5.780 | 4.381 | 1.936 to 9.030 | 0 |
| R3_b | 2.982 to 5.780 | 4.381 | 2.115 to 8.913 | 0 |
| R4 | 2.982 to 5.780 | 4.381 | 2.031 to 7.340 | 0 |

Chosen k ranged 4.22 to 5.08; total errors on left-out parts: 0.

## 7. Spread floor sweep (still photos)

drop = (median - score) / max(spread, floor). The floor only matters for parts whose jitter spread is below it; the scores don't change, so drops are recomputed from the same rows.

| floor | parts held up (zncc / core) | lowest k | highest k (exclusive) | range ratio hi/lo | errors at k = 3.8 |
|---|---|---|---|---|---|
| none | 0 / 0 | 2.982 | 5.780 | 1.938 | 0 |
| 0.005 | 0 / 1 | 2.982 | 5.780 | 1.938 | 0 |
| 0.01 (current) | 1 / 3 | 2.982 | 5.780 | 1.938 | 0 |
| 0.02 | 8 / 6 | 2.982 | 5.780 | 1.938 | 0 |
| 0.03 | 9 / 10 | 2.626 | 4.340 | 1.653 | 0 |

## 8. Timing

- Calibration: 7.9 s (11 parts).
- Inspection per still photo: median 228 ms, max 324 ms.
- Inspection per camera-moved photo (warped): median 236 ms, max 490 ms.
- At 4000x2684 (upscaled): calibration 15.9 s; inspection median 288 ms unmoved, 295 ms moved (rotate 8 deg, zoom 0.85; warped) over 5 photos each; 3 photos per check is about 0.9 s at worst.
