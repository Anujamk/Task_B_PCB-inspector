# Normalized drop, no decider: board #1 (experiment)

## Jitter calibration per part

20 jittered copies per part. Spread (a) = median - min, (b) = 1.4826 x MAD. Floor = 0.01.

| part | zncc median | zncc spread a | zncc spread b | core median | core spread a | core spread b |
|---|---|---|---|---|---|---|
| UP | 0.88 | 0.06 | 0.05 | 0.92 | 0.01 | 0.00 |
| U4 | 0.95 | 0.07 | 0.05 | 0.92 | 0.01 | 0.01 |
| U2 | 0.98 | 0.03 | 0.01 | 0.81 | 0.01 | 0.00 |
| L1 | 0.98 | 0.04 | 0.02 | 0.93 | 0.01 | 0.01 |
| Y1 | 0.97 | 0.01 | 0.01 | 0.98 | 0.02 | 0.01 |
| D3 | 0.99 | 0.01 | 0.01 | 0.97 | 0.03 | 0.02 |
| C5_top | 0.97 | 0.03 | 0.02 | 0.96 | 0.06 | 0.03 |
| C7 | 0.97 | 0.03 | 0.02 | 0.98 | 0.06 | 0.02 |
| R1 | 0.97 | 0.01 | 0.01 | 0.96 | 0.08 | 0.02 |
| R3_b | 0.97 | 0.03 | 0.02 | 0.97 | 0.05 | 0.02 |
| R4 | 0.96 | 0.07 | 0.03 | 0.85 | 0.12 | 0.05 |

- Spread a (median-min): 4 of 22 part-checks hit the floor: UP (core), U4 (core), U2 (core), D3 (zncc)
- Spread b (1.4826*MAD): 6 of 22 part-checks hit the floor: UP (core), U4 (core), U2 (core), L1 (core), Y1 (zncc), D3 (zncc)

## Separation per part

Worst present = largest drop over all present rows (k must be above it). Missing columns = smallest drop in that missing set (k must be below it). max = max(zncc drop, core drop), the quantity the rule thresholds.

### Spread a: median-min

**zncc**

| part | worst present | min transplant | min gemini | min flat_same_colour | min same_colour_with_pads |
|---|---|---|---|---|---|
| UP | 1.18 | 3.27 | 1.98 | 9.65 | 3.54 |
| U4 | 1.04 | 5.04 | - | 8.53 | 2.69 |
| U2 | 0.91 | 9.08 | 9.11 | 29.57 | 6.19 |
| L1 | 0.83 | 13.62 | 13.62 | 18.60 | 13.89 |
| Y1 | 1.37 | 41.04 | 36.50 | 38.71 | 20.52 |
| D3 | 0.60 | 23.49 | 24.03 | 67.75 | 13.25 |
| C5_top | 0.89 | - | - | 19.00 | 7.60 |
| C7 | 0.91 | - | - | 14.77 | 5.28 |
| R1 | 2.02 | - | - | 41.37 | 11.77 |
| R3_b | 1.20 | - | - | 13.61 | 4.66 |
| R4 | 0.92 | - | - | 7.78 | 3.73 |

**core**

| part | worst present | min transplant | min gemini | min flat_same_colour | min same_colour_with_pads |
|---|---|---|---|---|---|
| UP | 0.87 | 57.41 | 61.30 | -2.00 | -2.30 |
| U4 | 4.52 | 28.12 | - | -4.33 | -0.01 |
| U2 | 0.67 | 54.38 | 54.92 | -14.19 | -8.24 |
| L1 | 1.34 | 38.69 | 36.27 | 1.30 | -0.76 |
| Y1 | 1.20 | 35.54 | 33.97 | 14.45 | 0.93 |
| D3 | 1.59 | 20.43 | 20.80 | 1.51 | -0.87 |
| C5_top | 0.61 | - | - | 2.75 | 0.68 |
| C7 | 0.93 | - | - | 2.71 | 3.39 |
| R1 | 0.75 | - | - | 2.10 | 1.46 |
| R3_b | 0.75 | - | - | 3.33 | 3.54 |
| R4 | 0.88 | - | - | 0.36 | -0.74 |

**max**

| part | worst present | min transplant | min gemini | min flat_same_colour | min same_colour_with_pads |
|---|---|---|---|---|---|
| UP | 1.18 | 57.41 | 61.30 | 9.65 | 3.54 |
| U4 | 4.52 | 28.12 | - | 8.53 | 2.69 |
| U2 | 0.91 | 54.38 | 54.92 | 29.57 | 6.19 |
| L1 | 1.34 | 38.69 | 36.27 | 18.60 | 13.89 |
| Y1 | 1.37 | 41.04 | 39.24 | 38.71 | 20.52 |
| D3 | 1.59 | 23.49 | 24.03 | 67.75 | 13.25 |
| C5_top | 0.89 | - | - | 19.00 | 7.60 |
| C7 | 0.93 | - | - | 14.77 | 5.28 |
| R1 | 2.02 | - | - | 41.37 | 11.77 |
| R3_b | 1.20 | - | - | 13.61 | 4.66 |
| R4 | 0.92 | - | - | 7.78 | 3.73 |

### Spread b: 1.4826*MAD

**zncc**

| part | worst present | min transplant | min gemini | min flat_same_colour | min same_colour_with_pads |
|---|---|---|---|---|---|
| UP | 1.29 | 3.57 | 2.16 | 10.56 | 3.88 |
| U4 | 1.49 | 7.26 | - | 12.28 | 3.88 |
| U2 | 2.17 | 21.67 | 21.75 | 70.57 | 14.76 |
| L1 | 2.10 | 34.36 | 34.35 | 46.91 | 35.04 |
| Y1 | 1.96 | 58.96 | 52.44 | 55.62 | 29.48 |
| D3 | 0.60 | 23.49 | 24.03 | 67.75 | 13.25 |
| C5_top | 1.73 | - | - | 37.05 | 14.82 |
| C7 | 1.43 | - | - | 23.21 | 8.30 |
| R1 | 1.78 | - | - | 36.44 | 10.37 |
| R3_b | 2.32 | - | - | 26.32 | 9.00 |
| R4 | 2.03 | - | - | 17.24 | 8.26 |

**core**

| part | worst present | min transplant | min gemini | min flat_same_colour | min same_colour_with_pads |
|---|---|---|---|---|---|
| UP | 0.87 | 57.41 | 61.30 | -2.00 | -2.30 |
| U4 | 4.52 | 28.12 | - | -4.33 | -0.01 |
| U2 | 0.67 | 54.38 | 54.92 | -14.19 | -8.24 |
| L1 | 1.77 | 51.24 | 48.03 | 1.73 | -1.00 |
| Y1 | 2.12 | 62.75 | 59.99 | 25.52 | 1.64 |
| D3 | 2.84 | 36.60 | 37.25 | 2.71 | -1.56 |
| C5_top | 1.08 | - | - | 4.89 | 1.20 |
| C7 | 3.66 | - | - | 10.71 | 13.41 |
| R1 | 3.38 | - | - | 9.45 | 6.53 |
| R3_b | 1.73 | - | - | 7.75 | 8.24 |
| R4 | 2.27 | - | - | 0.93 | -1.90 |

**max**

| part | worst present | min transplant | min gemini | min flat_same_colour | min same_colour_with_pads |
|---|---|---|---|---|---|
| UP | 1.29 | 57.41 | 61.30 | 10.56 | 3.88 |
| U4 | 4.52 | 28.12 | - | 12.28 | 3.88 |
| U2 | 2.17 | 54.38 | 54.92 | 70.57 | 14.76 |
| L1 | 2.10 | 51.24 | 48.03 | 46.91 | 35.04 |
| Y1 | 2.12 | 62.75 | 59.99 | 55.62 | 29.48 |
| D3 | 2.84 | 36.60 | 37.25 | 67.75 | 13.25 |
| C5_top | 1.73 | - | - | 37.05 | 14.82 |
| C7 | 3.66 | - | - | 23.21 | 13.41 |
| R1 | 3.38 | - | - | 36.44 | 10.37 |
| R3_b | 2.32 | - | - | 26.32 | 9.00 |
| R4 | 2.27 | - | - | 17.24 | 8.26 |

## Verdicts per k

False alarms = present rows called MISSING; misses = missing rows called PRESENT. Trigger shares are over all MISSING verdicts.

### Spread a: median-min

| k | FA control | FA gemini_lighting | FA present_in_flat_same_colour | FA present_in_gemini | FA present_in_same_colour_with_pads | FA present_in_transplant | miss transplant | miss gemini | miss flat_same_colour | miss same_colour_with_pads | core only | zncc only | both |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 0/33 | 0/8 | 2/110 | 0/18 | 1/110 | 0/108 | 0/24 | 0/7 | 0/11 | 0/11 | 5% | 29% | 66% |
| 3 | 0/33 | 0/8 | 1/110 | 0/18 | 0/110 | 0/108 | 0/24 | 0/7 | 0/11 | 1/11 | 4% | 32% | 64% |
| 4 | 0/33 | 0/8 | 1/110 | 0/18 | 0/110 | 0/108 | 0/24 | 0/7 | 0/11 | 3/11 | 8% | 35% | 57% |
| 5 | 0/33 | 0/8 | 0/110 | 0/18 | 0/110 | 0/108 | 0/24 | 0/7 | 0/11 | 4/11 | 10% | 35% | 55% |
| 6 | 0/33 | 0/8 | 0/110 | 0/18 | 0/110 | 0/108 | 0/24 | 0/7 | 0/11 | 5/11 | 12% | 33% | 54% |
| 8 | 0/33 | 0/8 | 0/110 | 0/18 | 0/110 | 0/108 | 0/24 | 0/7 | 1/11 | 7/11 | 13% | 29% | 58% |

### Spread b: 1.4826*MAD

| k | FA control | FA gemini_lighting | FA present_in_flat_same_colour | FA present_in_gemini | FA present_in_same_colour_with_pads | FA present_in_transplant | miss transplant | miss gemini | miss flat_same_colour | miss same_colour_with_pads | core only | zncc only | both |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 1/33 | 0/8 | 12/110 | 0/18 | 8/110 | 1/108 | 0/24 | 0/7 | 0/11 | 0/11 | 21% | 25% | 53% |
| 3 | 0/33 | 0/8 | 2/110 | 0/18 | 3/110 | 0/108 | 0/24 | 0/7 | 0/11 | 0/11 | 10% | 24% | 66% |
| 4 | 0/33 | 0/8 | 1/110 | 0/18 | 0/110 | 0/108 | 0/24 | 0/7 | 0/11 | 2/11 | 6% | 23% | 71% |
| 5 | 0/33 | 0/8 | 0/110 | 0/18 | 0/110 | 0/108 | 0/24 | 0/7 | 0/11 | 2/11 | 10% | 25% | 65% |
| 6 | 0/33 | 0/8 | 0/110 | 0/18 | 0/110 | 0/108 | 0/24 | 0/7 | 0/11 | 2/11 | 10% | 25% | 65% |
| 8 | 0/33 | 0/8 | 0/110 | 0/18 | 0/110 | 0/108 | 0/24 | 0/7 | 0/11 | 2/11 | 12% | 29% | 59% |

## Blind spots

A missing row where neither check's drop exceeds that check's worst present drop for the part: no k separates it.

- Spread a (median-min): none
- Spread b (1.4826*MAD): none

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
