# Normalized drop, no decider: board #1 (normalized_drop_v2)

- jitter copies per part: 50
- spread: a = median-min; floor 0.01
- k: 2, 2.2, 2.4, 2.6, 2.8, 3
- ring fix: other boxes grown by 4 px are cut out of each ring
- colour-matched images: results\normalized_drop\images

## Ring pixels per part (at the reference position)

| part | ring px | removed | kept |  |
|---|---|---|---|---|
| UP | 136824 | 10491 | 92% |  |
| U4 | 64892 | 4386 | 93% |  |
| U2 | 47040 | 0 | 100% |  |
| L1 | 34768 | 0 | 100% |  |
| Y1 | 17856 | 396 | 98% |  |
| D3 | 13524 | 0 | 100% |  |
| C5_top | 2610 | 0 | 100% |  |
| C7 | 1272 | 0 | 100% |  |
| R1 | 1272 | 0 | 100% |  |
| R3_b | 1272 | 0 | 100% |  |
| R4 | 1540 | 0 | 100% |  |

Rings below 30% kept: none

## Jitter calibration and floor hits

Floor = 0.01; ✔ = spread below the floor, so the floor is used.

| part | zncc median | zncc spread a | zncc floor a | core median | core spread a | core floor a |
|---|---|---|---|---|---|---|
| UP | 0.89 | 0.07 |  | 0.94 | 0.01 |  |
| U4 | 0.94 | 0.06 |  | 0.93 | 0.01 | ✔ |
| U2 | 0.97 | 0.03 |  | 0.81 | 0.01 | ✔ |
| L1 | 0.97 | 0.05 |  | 0.93 | 0.02 |  |
| Y1 | 0.97 | 0.02 |  | 0.99 | 0.04 |  |
| D3 | 0.99 | 0.01 |  | 0.96 | 0.05 |  |
| C5_top | 0.97 | 0.03 |  | 0.95 | 0.05 |  |
| C7 | 0.97 | 0.03 |  | 0.98 | 0.06 |  |
| R1 | 0.97 | 0.03 |  | 0.95 | 0.08 |  |
| R3_b | 0.97 | 0.04 |  | 0.97 | 0.07 |  |
| R4 | 0.94 | 0.05 |  | 0.85 | 0.14 |  |

- Spread a (median-min): 2 of 22 part-checks hit the floor: U4 (core), U2 (core)

## Separation per part

Worst present = largest drop over all present rows (k must be above it). Missing columns = smallest drop in that missing set (k must be below it). max = max(zncc drop, core drop), the quantity the rule thresholds.

### Spread a: median-min

**zncc**

| part | worst present | min transplant | min gemini | min flat_same_colour | min same_colour_with_pads |
|---|---|---|---|---|---|
| UP | 1.05 | 2.79 | 1.72 | 8.11 | 3.02 |
| U4 | 1.04 | 5.24 | - | 8.90 | 2.78 |
| U2 | 0.91 | 9.34 | 9.38 | 30.50 | 6.35 |
| L1 | 0.65 | 11.58 | 11.58 | 15.84 | 11.82 |
| Y1 | 1.12 | 32.78 | 29.16 | 30.92 | 16.40 |
| D3 | 0.65 | 20.94 | 21.42 | 60.17 | 11.86 |
| C5_top | 0.82 | - | - | 17.33 | 6.94 |
| C7 | 0.91 | - | - | 15.10 | 5.38 |
| R1 | 0.92 | - | - | 17.74 | 5.09 |
| R3_b | 0.95 | - | - | 10.94 | 3.73 |
| R4 | 0.90 | - | - | 9.21 | 4.30 |

**core**

| part | worst present | min transplant | min gemini | min flat_same_colour | min same_colour_with_pads |
|---|---|---|---|---|---|
| UP | 1.12 | 60.50 | 64.86 | -1.03 | -1.64 |
| U4 | 0.74 | 30.03 | - | -5.31 | 0.02 |
| U2 | 0.59 | 54.30 | 54.84 | -14.36 | -8.32 |
| L1 | 0.87 | 23.86 | 22.36 | 0.85 | -0.42 |
| Y1 | 0.66 | 17.73 | 16.98 | 8.07 | 0.35 |
| D3 | 0.97 | 13.62 | 13.87 | 0.92 | -0.67 |
| C5_top | 0.49 | - | - | 2.95 | 0.57 |
| C7 | 0.92 | - | - | 2.76 | 3.46 |
| R1 | 0.74 | - | - | 2.16 | 1.48 |
| R3_b | 0.55 | - | - | 2.46 | 2.62 |
| R4 | 0.75 | - | - | 0.31 | -0.63 |

**max**

| part | worst present | min transplant | min gemini | min flat_same_colour | min same_colour_with_pads |
|---|---|---|---|---|---|
| UP | 1.12 | 60.50 | 64.86 | 8.11 | 3.02 |
| U4 | 1.04 | 30.03 | - | 8.90 | 2.78 |
| U2 | 0.91 | 54.30 | 54.84 | 30.50 | 6.35 |
| L1 | 0.87 | 23.86 | 22.36 | 15.84 | 11.82 |
| Y1 | 1.12 | 32.78 | 29.16 | 30.92 | 16.40 |
| D3 | 0.97 | 20.94 | 21.42 | 60.17 | 11.86 |
| C5_top | 0.82 | - | - | 17.33 | 6.94 |
| C7 | 0.92 | - | - | 15.10 | 5.38 |
| R1 | 0.92 | - | - | 17.74 | 5.09 |
| R3_b | 0.95 | - | - | 10.94 | 3.73 |
| R4 | 0.90 | - | - | 9.21 | 4.30 |

## Worst present drop with and without neighbour-modified images

Neighbour-modified = a present row where one of the image's missing parts overlaps this part's search window or its original (uncut) ring.

### Spread a: median-min

| part | # nbr rows | zncc all | zncc w/o nbr | core all | core w/o nbr | max all | max w/o nbr | worst (max) row |
|---|---|---|---|---|---|---|---|---|
| UP | 16 | 1.05 | 1.05 | 1.12 | 0.47 | 1.12 | 1.05 | cm_flat_same_colour_R1.png (neighbour R1) |
| U4 | 8 | 1.04 | 1.04 | 0.74 | 0.74 | 1.04 | 1.04 | tp_07_U2_D3.webp |
| U2 | 0 | 0.91 | 0.91 | 0.59 | 0.59 | 0.91 | 0.91 | cm_same_colour_with_pads_R3_b.png |
| L1 | 0 | 0.65 | 0.65 | 0.87 | 0.87 | 0.87 | 0.87 | complete_01.webp |
| Y1 | 3 | 1.12 | 1.12 | 0.66 | 0.66 | 1.12 | 1.12 | cm_same_colour_with_pads_D3.png |
| D3 | 0 | 0.65 | 0.65 | 0.97 | 0.97 | 0.97 | 0.97 | cm_flat_same_colour_R1.png |
| C5_top | 0 | 0.82 | 0.82 | 0.49 | 0.49 | 0.82 | 0.82 | cm_flat_same_colour_UP.png |
| C7 | 0 | 0.91 | 0.91 | 0.92 | 0.92 | 0.92 | 0.92 | cm_same_colour_with_pads_R1.png |
| R1 | 0 | 0.92 | 0.92 | 0.74 | 0.74 | 0.92 | 0.92 | cm_flat_same_colour_U2.png |
| R3_b | 0 | 0.95 | 0.95 | 0.55 | 0.55 | 0.95 | 0.95 | cm_flat_same_colour_C7.png |
| R4 | 0 | 0.90 | 0.90 | 0.75 | 0.75 | 0.90 | 0.90 | cm_same_colour_with_pads_R1.png |

Neighbour-modified present rows:

- U4 in cm_flat_same_colour_Y1.png (missing neighbour: Y1)
- U4 in cm_same_colour_with_pads_Y1.png (missing neighbour: Y1)
- U4 in missing_UP_Y1_D3_lighting_changes.webp (missing neighbour: Y1)
- U4 in missing_Y1_D3.webp (missing neighbour: Y1)
- U4 in tp_04_Y1.webp (missing neighbour: Y1)
- U4 in tp_08_L1_Y1.webp (missing neighbour: Y1)
- U4 in tp_10_L1_U2_Y1_D3.webp (missing neighbour: Y1)
- U4 in tp_11_UP_U2_L1_Y1_D3.webp (missing neighbour: Y1)
- UP in cm_flat_same_colour_C5_top.png (missing neighbour: C5_top)
- UP in cm_flat_same_colour_C7.png (missing neighbour: C7)
- UP in cm_flat_same_colour_R1.png (missing neighbour: R1)
- UP in cm_flat_same_colour_R3_b.png (missing neighbour: R3_b)
- UP in cm_flat_same_colour_R4.png (missing neighbour: R4)
- UP in cm_flat_same_colour_U2.png (missing neighbour: U2)
- UP in cm_same_colour_with_pads_C5_top.png (missing neighbour: C5_top)
- UP in cm_same_colour_with_pads_C7.png (missing neighbour: C7)
- UP in cm_same_colour_with_pads_R1.png (missing neighbour: R1)
- UP in cm_same_colour_with_pads_R3_b.png (missing neighbour: R3_b)
- UP in cm_same_colour_with_pads_R4.png (missing neighbour: R4)
- UP in cm_same_colour_with_pads_U2.png (missing neighbour: U2)
- UP in missing_L1_U2.webp (missing neighbour: U2)
- UP in tp_02_U2.webp (missing neighbour: U2)
- UP in tp_07_U2_D3.webp (missing neighbour: U2)
- UP in tp_10_L1_U2_Y1_D3.webp (missing neighbour: U2)
- Y1 in cm_flat_same_colour_U4.png (missing neighbour: U4)
- Y1 in cm_same_colour_with_pads_U4.png (missing neighbour: U4)
- Y1 in tp_12_U4.webp (missing neighbour: U4)

## Verdicts per k

False alarms = present rows called MISSING; misses = missing rows called PRESENT. Trigger shares are over all MISSING verdicts.

### Spread a: median-min

| k | FA control | FA gemini_lighting | FA present_in_flat_same_colour | FA present_in_gemini | FA present_in_same_colour_with_pads | FA present_in_transplant | miss transplant | miss gemini | miss flat_same_colour | miss same_colour_with_pads | core only | zncc only | both |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 0/33 | 0/8 | 0/110 | 0/18 | 0/110 | 0/108 | 0/24 | 0/7 | 0/11 | 0/11 | 2% | 28% | 70% |
| 2.2 | 0/33 | 0/8 | 0/110 | 0/18 | 0/110 | 0/108 | 0/24 | 0/7 | 0/11 | 0/11 | 2% | 30% | 68% |
| 2.4 | 0/33 | 0/8 | 0/110 | 0/18 | 0/110 | 0/108 | 0/24 | 0/7 | 0/11 | 0/11 | 2% | 30% | 68% |
| 2.6 | 0/33 | 0/8 | 0/110 | 0/18 | 0/110 | 0/108 | 0/24 | 0/7 | 0/11 | 0/11 | 2% | 32% | 66% |
| 2.8 | 0/33 | 0/8 | 0/110 | 0/18 | 0/110 | 0/108 | 0/24 | 0/7 | 0/11 | 1/11 | 4% | 35% | 62% |
| 3 | 0/33 | 0/8 | 0/110 | 0/18 | 0/110 | 0/108 | 0/24 | 0/7 | 0/11 | 1/11 | 4% | 37% | 60% |

Wrong verdicts per k:

- k=2: none
- k=2.2: none
- k=2.4: none
- k=2.6: none
- k=2.8: U4 in cm_same_colour_with_pads_U4.png [miss] zncc 2.8 / core 0.0
- k=3: U4 in cm_same_colour_with_pads_U4.png [miss] zncc 2.8 / core 0.0

## Blind spots

A missing row where neither check's drop exceeds that check's worst present drop for the part: no k separates it.

- Spread a (median-min): none

## Example crops (left: reference, right: test)

![same_colour_with_pads_UP](examples/same_colour_with_pads_UP.png)

![flat_same_colour_D3](examples/flat_same_colour_D3.png)

![same_colour_with_pads_C7](examples/same_colour_with_pads_C7.png)

![flat_same_colour_R4](examples/flat_same_colour_R4.png)

## Notes

- Passive boxes (C5_top, C7, R1, R3_b, R4) are in data/dev/test_board_1/parts_experiment.json; the silkscreen repeats R3/C5/R12/R13, so the names are made unique.
- Passives have no transplant or Gemini missing cases; their only missing evidence is the two colour-matched sets.
- Pad detection (same_colour_with_pads) is approximate: 59 of UP's 64 pins found; most of UP's bottom row is missed (darker in the reference); white silkscreen inside a box can count as a pad.
- Present rows include present parts inside missing/transplant/colour-matched images (set present_in_<source>).
- The colour-correction ring in cv/score.py (histogram gains) is not changed by the ring fix.
