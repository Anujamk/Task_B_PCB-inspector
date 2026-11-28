# Spread experiment (parts_experiment.json, 40 photos, 387 present / 53 missing rows)

Scaled-crop calibration, ring exclusion on, seeds 0-7, floor 0.01, k grid 1.0-4.0 step 0.1. Zero-error: every present drop <= k < every missing drop. 'cont' = the continuous range (largest present drop, smallest missing drop).

## 50 copies per part (2.0 s per calibration of 11 parts)

### (a median-min), 50 copies

| seed | zero-error k (grid) | cont | lower end set by (largest present drop) | upper end set by (smallest missing drop) | ratio |
|---|---|---|---|---|---|
| 0 | 1.5-2.7 | 1.49-2.76 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.80 |
| 1 | 1.2-1.8 | 1.12-1.85 | R3_b in cm_flat_same_colour_C7.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.50 |
| 2 | 1.2-1.9 | 1.19-1.99 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.58 |
| 3 | 1.3-2.2 | 1.22-2.27 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.69 |
| 4 | 1.2-2.6 | 1.16-2.62 | UP in tp_04_Y1.webp (present_in_transplant) | U4 in cm_same_colour_with_pads_U4.png (same_colour_with_pads) | 2.17 |
| 5 | 1.2-2.4 | 1.16-2.45 | R4 in cm_flat_same_colour_R1.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 2.00 |
| 6 | 1.5-1.8 | 1.50-1.86 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.20 |
| 7 | 1.1-1.6 | 1.04-1.66 | D3 in cm_flat_same_colour_R1.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.45 |

### (b 1.4826*MAD), 50 copies

| seed | zero-error k (grid) | cont | lower end set by (largest present drop) | upper end set by (smallest missing drop) | ratio |
|---|---|---|---|---|---|
| 0 | 3.5-4.0 | 3.49-4.49 | D3 in cm_flat_same_colour_R1.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.14 |
| 1 | 2.9-4.0 | 2.85-6.03 | UP in tp_04_Y1.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.38 |
| 2 | 2.9-4.0 | 2.82-4.04 | L1 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.38 |
| 3 | 3.4-4.0 | 3.31-4.60 | D3 in cm_flat_same_colour_R1.png (present_in_flat_same_colour) | U4 in cm_same_colour_with_pads_U4.png (same_colour_with_pads) | 1.18 |
| 4 | 2.9-4.0 | 2.82-4.22 | L1 in tp_07_U2_D3.webp (present_in_transplant) | U4 in cm_same_colour_with_pads_U4.png (same_colour_with_pads) | 1.38 |
| 5 | 3.5-4.0 | 3.49-6.27 | U4 in tp_07_U2_D3.webp (present_in_transplant) | R4 in cm_same_colour_with_pads_R4.png (same_colour_with_pads) | 1.14 |
| 6 | 2.4-4.0 | 2.34-4.71 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.67 |
| 7 | 2.9-3.7 | 2.86-3.79 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.28 |

### (c std), 50 copies

| seed | zero-error k (grid) | cont | lower end set by (largest present drop) | upper end set by (smallest missing drop) | ratio |
|---|---|---|---|---|---|
| 0 | 3.6-4.0 | 3.50-5.55 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.11 |
| 1 | 2.9-4.0 | 2.87-5.30 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.38 |
| 2 | 3.0-4.0 | 2.92-4.75 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.33 |
| 3 | 3.0-4.0 | 2.98-4.77 | D3 in cm_flat_same_colour_R1.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.33 |
| 4 | 2.8-4.0 | 2.73-5.11 | D3 in cm_flat_same_colour_R1.png (present_in_flat_same_colour) | U4 in cm_same_colour_with_pads_U4.png (same_colour_with_pads) | 1.43 |
| 5 | 3.3-4.0 | 3.24-6.03 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.21 |
| 6 | 3.0-4.0 | 2.98-5.02 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.33 |
| 7 | 2.7-4.0 | 2.62-4.33 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.48 |

### (d median-p10), 50 copies

| seed | zero-error k (grid) | cont | lower end set by (largest present drop) | upper end set by (smallest missing drop) | ratio |
|---|---|---|---|---|---|
| 0 | 2.4-3.7 | 2.36-3.71 | D3 in cm_flat_same_colour_R1.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.54 |
| 1 | 2.2-3.1 | 2.14-3.12 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.41 |
| 2 | 2.0-3.4 | 1.92-3.44 | D3 in cm_flat_same_colour_R1.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.70 |
| 3 | 2.2-3.0 | 2.13-3.00 | L1 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.36 |
| 4 | 2.0-3.7 | 1.93-3.74 | R4 in cm_flat_same_colour_R1.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.85 |
| 5 | 2.1-3.5 | 2.04-3.54 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.67 |
| 6 | 2.5-3.7 | 2.42-3.77 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.48 |
| 7 | 1.9-3.0 | 1.85-3.07 | R3_b in cm_flat_same_colour_C7.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.58 |

### Summary, 50 copies

| spread | intersection over 8 seeds (grid) | width ratio | seeds with no zero-error k | largest present drop (min-max over seeds) | smallest missing drop (min-max over seeds) |
|---|---|---|---|---|---|
| a median-min | 1.5-1.6 | 1.07 | 0 | 1.04-1.50 | 1.66-2.76 |
| b 1.4826*MAD | 3.5-3.7 | 1.06 | 0 | 2.34-3.49 | 3.79-6.27 |
| c std | 3.6-4.0 | 1.11 | 0 | 2.62-3.50 | 4.33-6.03 |
| d median-p10 | 2.5-3.0 | 1.20 | 0 | 1.85-2.42 | 3.00-3.77 |

### Std across seeds of each part's spread, 50 copies (CV = std / mean, comparable across methods; 'f' = seeds below the floor)

| part | check | a median-min std (CV) | b 1.4826*MAD std (CV) | c std std (CV) | d median-p10 std (CV) |
|---|---|---|---|---|---|
| UP | zncc | 0.0207 (0.18) | 0.0087 (0.18) | 0.0046 (0.10) | 0.0073 (0.10) |
| UP | core | 0.0049 (0.30) | 0.0012 (0.19) f8 | 0.0007 (0.12) f8 | 0.0022 (0.27) f6 |
| U4 | zncc | 0.0099 (0.15) | 0.0063 (0.20) | 0.0033 (0.12) | 0.0071 (0.17) |
| U4 | core | 0.0037 (0.23) | 0.0013 (0.22) f8 | 0.0013 (0.14) f7 | 0.0015 (0.19) f8 |
| U2 | zncc | 0.0038 (0.14) | 0.0021 (0.16) | 0.0010 (0.08) | 0.0030 (0.17) |
| U2 | core | 0.0018 (0.19) f5 | 0.0005 (0.10) f8 | 0.0006 (0.14) f8 | 0.0009 (0.16) f8 |
| L1 | zncc | 0.0032 (0.10) | 0.0027 (0.19) | 0.0014 (0.11) | 0.0028 (0.14) |
| L1 | core | 0.0032 (0.13) | 0.0016 (0.15) f4 | 0.0008 (0.07) | 0.0028 (0.18) |
| Y1 | zncc | 0.0025 (0.11) | 0.0012 (0.09) | 0.0004 (0.03) | 0.0025 (0.18) |
| Y1 | core | 0.0027 (0.08) | 0.0012 (0.11) f2 | 0.0008 (0.07) f1 | 0.0028 (0.18) |
| D3 | zncc | 0.0014 (0.16) f6 | 0.0012 (0.23) f8 | 0.0004 (0.08) f8 | 0.0008 (0.14) f8 |
| D3 | core | 0.0046 (0.09) | 0.0037 (0.18) | 0.0013 (0.06) | 0.0043 (0.15) |
| C5_top | zncc | 0.0036 (0.12) | 0.0028 (0.15) | 0.0014 (0.09) | 0.0023 (0.11) |
| C5_top | core | 0.0073 (0.17) | 0.0030 (0.11) | 0.0009 (0.04) | 0.0075 (0.29) |
| C7 | zncc | 0.0048 (0.15) | 0.0013 (0.09) | 0.0008 (0.06) | 0.0035 (0.19) |
| C7 | core | 0.0108 (0.16) | 0.0019 (0.07) | 0.0023 (0.09) | 0.0070 (0.18) |
| R1 | zncc | 0.0061 (0.21) | 0.0023 (0.13) | 0.0009 (0.06) | 0.0039 (0.20) |
| R1 | core | 0.0128 (0.17) | 0.0039 (0.14) | 0.0020 (0.07) | 0.0076 (0.16) |
| R3_b | zncc | 0.0031 (0.11) | 0.0025 (0.14) | 0.0015 (0.09) | 0.0028 (0.15) |
| R3_b | core | 0.0143 (0.21) | 0.0013 (0.06) | 0.0035 (0.15) | 0.0071 (0.20) |
| R4 | zncc | 0.0106 (0.17) | 0.0048 (0.13) | 0.0026 (0.08) | 0.0107 (0.26) |
| R4 | core | 0.0296 (0.21) | 0.0085 (0.13) | 0.0046 (0.07) | 0.0179 (0.21) |

## 200 copies per part (8.1 s per calibration of 11 parts)

### (a median-min), 200 copies

| seed | zero-error k (grid) | cont | lower end set by (largest present drop) | upper end set by (smallest missing drop) | ratio |
|---|---|---|---|---|---|
| 0 | 1.2-2.2 | 1.10-2.24 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.83 |
| 1 | 1.1-1.7 | 1.03-1.79 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.55 |
| 2 | 1.2-1.9 | 1.15-1.94 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.58 |
| 3 | 1.0-1.7 | 0.99-1.80 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.70 |
| 4 | 1.0-2.0 | 0.99-2.01 | R3_b in cm_flat_same_colour_C7.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 2.00 |
| 5 | 1.1-1.9 | 1.09-1.99 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.73 |
| 6 | 1.1-1.9 | 1.03-1.92 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.73 |
| 7 | 1.1-1.5 | 1.02-1.59 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.36 |

### (b 1.4826*MAD), 200 copies

| seed | zero-error k (grid) | cont | lower end set by (largest present drop) | upper end set by (smallest missing drop) | ratio |
|---|---|---|---|---|---|
| 0 | 2.7-4.0 | 2.65-4.75 | D3 in cm_flat_same_colour_R1.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.48 |
| 1 | 2.5-4.0 | 2.48-4.75 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.60 |
| 2 | 2.7-4.0 | 2.68-4.96 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.48 |
| 3 | 2.7-4.0 | 2.64-5.13 | R4 in cm_flat_same_colour_R1.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.48 |
| 4 | 2.4-4.0 | 2.36-4.91 | D3 in cm_flat_same_colour_R1.png (present_in_flat_same_colour) | U4 in cm_same_colour_with_pads_U4.png (same_colour_with_pads) | 1.67 |
| 5 | 2.7-4.0 | 2.61-4.81 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.48 |
| 6 | 2.6-4.0 | 2.59-4.91 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.54 |
| 7 | 2.5-4.0 | 2.46-4.70 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.60 |

### (c std), 200 copies

| seed | zero-error k (grid) | cont | lower end set by (largest present drop) | upper end set by (smallest missing drop) | ratio |
|---|---|---|---|---|---|
| 0 | 3.0-4.0 | 2.98-5.78 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.33 |
| 1 | 3.0-4.0 | 2.93-5.19 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.33 |
| 2 | 2.9-4.0 | 2.83-5.34 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.38 |
| 3 | 2.9-4.0 | 2.82-4.92 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.38 |
| 4 | 2.6-4.0 | 2.59-5.23 | D3 in cm_flat_same_colour_R1.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.54 |
| 5 | 2.9-4.0 | 2.84-5.01 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.38 |
| 6 | 3.1-4.0 | 3.01-5.11 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.29 |
| 7 | 2.8-4.0 | 2.70-4.97 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.43 |

### (d median-p10), 200 copies

| seed | zero-error k (grid) | cont | lower end set by (largest present drop) | upper end set by (smallest missing drop) | ratio |
|---|---|---|---|---|---|
| 0 | 2.0-3.8 | 1.97-3.83 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.90 |
| 1 | 1.9-3.5 | 1.87-3.57 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.84 |
| 2 | 1.9-3.6 | 1.84-3.64 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.89 |
| 3 | 1.9-3.0 | 1.90-3.01 | L1 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.58 |
| 4 | 1.7-3.7 | 1.63-3.76 | UP in tp_04_Y1.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 2.18 |
| 5 | 2.1-3.2 | 2.09-3.26 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.52 |
| 6 | 2.0-4.0 | 1.91-4.02 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 2.00 |
| 7 | 1.9-3.5 | 1.81-3.57 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.84 |

### Summary, 200 copies

| spread | intersection over 8 seeds (grid) | width ratio | seeds with no zero-error k | largest present drop (min-max over seeds) | smallest missing drop (min-max over seeds) |
|---|---|---|---|---|---|
| a median-min | 1.2-1.5 | 1.25 | 0 | 0.99-1.15 | 1.59-2.24 |
| b 1.4826*MAD | 2.7-4.0 | 1.48 | 0 | 2.36-2.68 | 4.70-5.13 |
| c std | 3.1-4.0 | 1.29 | 0 | 2.59-3.01 | 4.92-5.78 |
| d median-p10 | 2.1-3.0 | 1.43 | 0 | 1.63-2.09 | 3.01-4.02 |

### Std across seeds of each part's spread, 200 copies (CV = std / mean, comparable across methods; 'f' = seeds below the floor)

| part | check | a median-min std (CV) | b 1.4826*MAD std (CV) | c std std (CV) | d median-p10 std (CV) |
|---|---|---|---|---|---|
| UP | zncc | 0.0128 (0.10) | 0.0019 (0.04) | 0.0021 (0.04) | 0.0066 (0.10) |
| UP | core | 0.0026 (0.11) | 0.0007 (0.12) f8 | 0.0005 (0.08) f8 | 0.0012 (0.13) f7 |
| U4 | zncc | 0.0044 (0.06) | 0.0026 (0.08) | 0.0012 (0.04) | 0.0028 (0.07) |
| U4 | core | 0.0023 (0.12) | 0.0008 (0.13) f8 | 0.0007 (0.08) f8 | 0.0008 (0.10) f8 |
| U2 | zncc | 0.0025 (0.08) | 0.0006 (0.05) | 0.0005 (0.04) | 0.0016 (0.09) |
| U2 | core | 0.0016 (0.14) f1 | 0.0003 (0.07) f8 | 0.0002 (0.05) f8 | 0.0005 (0.08) f8 |
| L1 | zncc | 0.0023 (0.06) | 0.0011 (0.08) | 0.0006 (0.05) | 0.0022 (0.11) |
| L1 | core | 0.0028 (0.10) | 0.0007 (0.06) | 0.0005 (0.04) | 0.0009 (0.06) |
| Y1 | zncc | 0.0016 (0.06) | 0.0006 (0.04) | 0.0003 (0.02) | 0.0015 (0.10) |
| Y1 | core | 0.0023 (0.07) | 0.0007 (0.06) | 0.0007 (0.06) | 0.0015 (0.09) |
| D3 | zncc | 0.0010 (0.10) f3 | 0.0003 (0.06) f8 | 0.0002 (0.03) f8 | 0.0007 (0.11) f8 |
| D3 | core | 0.0029 (0.05) | 0.0015 (0.07) | 0.0008 (0.04) | 0.0019 (0.06) |
| C5_top | zncc | 0.0021 (0.06) | 0.0009 (0.05) | 0.0005 (0.03) | 0.0015 (0.07) |
| C5_top | core | 0.0069 (0.13) | 0.0022 (0.08) | 0.0010 (0.04) | 0.0031 (0.11) |
| C7 | zncc | 0.0017 (0.05) | 0.0016 (0.10) | 0.0004 (0.03) | 0.0018 (0.09) |
| C7 | core | 0.0072 (0.09) | 0.0026 (0.10) | 0.0011 (0.04) | 0.0039 (0.10) |
| R1 | zncc | 0.0042 (0.13) | 0.0020 (0.11) | 0.0005 (0.03) | 0.0022 (0.11) |
| R1 | core | 0.0086 (0.10) | 0.0017 (0.06) | 0.0007 (0.02) | 0.0021 (0.05) |
| R3_b | zncc | 0.0024 (0.07) | 0.0014 (0.07) | 0.0005 (0.03) | 0.0019 (0.09) |
| R3_b | core | 0.0091 (0.11) | 0.0015 (0.07) | 0.0017 (0.08) | 0.0055 (0.15) |
| R4 | zncc | 0.0024 (0.03) | 0.0029 (0.08) | 0.0013 (0.04) | 0.0032 (0.08) |
| R4 | core | 0.0129 (0.08) | 0.0065 (0.10) | 0.0031 (0.05) | 0.0129 (0.13) |

