# Evaluation: test_board_1, parts.json

k = 3.8; 6 parts; 18 dev photos + 22 colour-matched fakes (separate group).

## 1. Calibration

6.5 s for 6 parts.

| part | zncc median | zncc spread | core median | core spread | ring kept | reliable | warnings |
|---|---|---|---|---|---|---|---|
| UP | 0.926 | 0.043 | 0.916 | 0.007 | 96% | yes | - |
| U4 | 0.953 | 0.026 | 0.930 | 0.007 | 93% | yes | - |
| U2 | 0.974 | 0.012 | 0.803 | 0.005 | 100% | yes | - |
| L1 | 0.978 | 0.013 | 0.926 | 0.011 | 100% | yes | - |
| Y1 | 0.970 | 0.013 | 0.984 | 0.011 | 97% | yes | - |
| D3 | 0.985 | 0.005 | 0.966 | 0.019 | 100% | yes | - |

## 2. Accuracy (MISSING = positive)

| group | part checks | TP | FP | FN | TN | precision | recall | photos fully correct |
|---|---|---|---|---|---|---|---|---|
| dev photos (headline) | 108 | 31 | 0 | 0 | 77 | 1.000 | 1.000 | 18/18 |
| colour-matched fakes | 132 | 12 | 0 | 0 | 120 | 1.000 | 1.000 | 22/22 |

False alarms on complete boards (perturbed controls): 0 of 18 part checks on 3 photos.

### Per set (all groups)

| set | group | part checks | TP | FP | FN | precision | recall |
|---|---|---|---|---|---|---|---|
| flat_same_colour | colour-matched | 66 | 6 | 0 | 0 | 1.000 | 1.000 |
| gemini | dev | 18 | 7 | 0 | 0 | 1.000 | 1.000 |
| perturbed | dev | 18 | 0 | 0 | 0 | - | - |
| same_colour_with_pads | colour-matched | 66 | 6 | 0 | 0 | 1.000 | 1.000 |
| transplant | dev | 72 | 24 | 0 | 0 | 1.000 | 1.000 |

### Per part (dev photos)

| part | missing cases | TP | FP | FN | precision | recall |
|---|---|---|---|---|---|---|
| UP | 5 | 5 | 0 | 0 | 1.000 | 1.000 |
| U4 | 1 | 1 | 0 | 0 | 1.000 | 1.000 |
| U2 | 6 | 6 | 0 | 0 | 1.000 | 1.000 |
| L1 | 6 | 6 | 0 | 0 | 1.000 | 1.000 |
| Y1 | 6 | 6 | 0 | 0 | 1.000 | 1.000 |
| D3 | 7 | 7 | 0 | 0 | 1.000 | 1.000 |

## 3. Separation per part (all groups)

Drop = max of the two checks' normalized drops. A present part needs drop <= k, a missing one drop > k.

| part | worst present drop | room below k | smallest missing drop | room above k | missing cases |
|---|---|---|---|---|---|
| UP | 2.626 | 1.174 | 5.780 | 1.980 | 7 |
| U4 | 2.982 | 0.818 | 7.169 | 3.369 | 3 |
| U2 | 1.922 | 1.878 | 14.081 | 10.281 | 8 |
| L1 | 2.329 | 1.471 | 41.550 | 37.750 | 8 |
| Y1 | 1.830 | 1.970 | 24.361 | 20.561 | 8 |
| D3 | 2.658 | 1.142 | 13.019 | 9.219 | 9 |

Wrong part verdicts: 0


## 4. Photos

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
| tp_10_L1_U2_Y1_D3.webp | dev | MISSING | missing | U2, L1, Y1, D3 | many_missing |
| tp_11_UP_U2_L1_Y1_D3.webp | dev | MISSING | missing | UP, U2, L1, Y1, D3 | many_missing |
| complete_02.webp | dev | OK | ok_green | - | - |
| complete_03.webp | dev | OK | ok_green | - | - |
| tp_12_U4.webp | dev | MISSING | missing | U4 | - |
| cm_flat_same_colour_UP.png | colour-matched | MISSING | missing | UP | - |
| cm_flat_same_colour_U4.png | colour-matched | MISSING | missing | U4 | - |
| cm_flat_same_colour_U2.png | colour-matched | MISSING | missing | U2 | - |
| cm_flat_same_colour_L1.png | colour-matched | MISSING | missing | L1 | - |
| cm_flat_same_colour_Y1.png | colour-matched | MISSING | missing | Y1 | - |
| cm_flat_same_colour_D3.png | colour-matched | MISSING | missing | D3 | - |
| cm_flat_same_colour_C5_top.png | colour-matched | OK | ok_green | - | - |
| cm_flat_same_colour_C7.png | colour-matched | OK | ok_green | - | - |
| cm_flat_same_colour_R1.png | colour-matched | OK | ok_green | - | - |
| cm_flat_same_colour_R3_b.png | colour-matched | OK | ok_green | - | - |
| cm_flat_same_colour_R4.png | colour-matched | OK | ok_green | - | - |
| cm_same_colour_with_pads_UP.png | colour-matched | MISSING | missing | UP | - |
| cm_same_colour_with_pads_U4.png | colour-matched | MISSING | missing | U4 | - |
| cm_same_colour_with_pads_U2.png | colour-matched | MISSING | missing | U2 | - |
| cm_same_colour_with_pads_L1.png | colour-matched | MISSING | missing | L1 | - |
| cm_same_colour_with_pads_Y1.png | colour-matched | MISSING | missing | Y1 | - |
| cm_same_colour_with_pads_D3.png | colour-matched | MISSING | missing | D3 | - |
| cm_same_colour_with_pads_C5_top.png | colour-matched | OK | ok_green | - | - |
| cm_same_colour_with_pads_C7.png | colour-matched | OK | ok_green | - | - |
| cm_same_colour_with_pads_R1.png | colour-matched | OK | ok_green | - | - |
| cm_same_colour_with_pads_R3_b.png | colour-matched | OK | ok_green | - | - |
| cm_same_colour_with_pads_R4.png | colour-matched | OK | ok_green | - | - |

Caveat counts: many_missing 2

## 5. Timing

- Calibration: 6.5 s (6 parts).
- Inspection per photo: median 36 ms, max 41 ms.
- At 4000x2684 (upscaled): calibration 6.4 s; inspection median 74 ms over 5 photos.
