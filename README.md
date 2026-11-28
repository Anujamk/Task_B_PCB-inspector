# PCB Inspector

*(Full README in Phase 6.)*

## Known limitations

- **Camera rotation of a few degrees.** Alignment is resize-only for now: each part is searched within ±1.5% of the photo's long side, which covers the small drift of "same board, same camera position". A 3° rotation moves parts further than that: most parts come out MISSING, with the caveat "Many parts are missing. If that's unexpected, check it's the same board under similar light and retake." It is not flagged as "camera moved" because only 2 of 11 parts land on the edge of their search area. Global (feature-based) alignment in Phase 5 would fix this.
- **Few annotated parts weaken the camera-moved check.** That check fires when at least max(2, 30% of the parts) are found at the edge of their search area. With 2 or 3 parts, both or 2 of 3 must hit the edge: a flipped board or a 35 px shift is then reported only as "many parts missing" (verdict MISSING, no "camera moved" warning).
- **Lighting and focus outside the calibrated range.** Calibration covers ±15% brightness and blur up to σ 1 px. Much darker or brighter photos (×0.6 / ×1.4) and strong blur (σ 3) can give false MISSING; they get a warning ("Photo is much darker/brighter/blurrier than the reference ... Retake ..."), but the verdicts are not changed.
- **Clipped highlights.** At +60% exposure, bright parts (e.g. a shiny metal can) clip at 255 and lose edge contrast. The sharpness ratio drops to ~0.56 (still far above the blur limit, so only the brightness warning fires).
