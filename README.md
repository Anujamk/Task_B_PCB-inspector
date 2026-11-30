# PCB Inspector

*(Full README in Phase 6.)*

## Known limitations

- **Evaluated on one board.** Only one dev board was available, so leave-one-board-out could not run. Leave-one-part-out stands in: k chosen from 10 parts got the 11th right for every part (`results/eval/summary.md`). How well k = 3.8 carries over to a different board is untested.

- **Alignment is tested on synthetic camera moves only.** Feature-based alignment (keypoints → homography) undoes shift, rotation, zoom and tilt; on 40 dev photos × 5 synthetic moves (up to 8° rotation, 0.8× zoom, tilt) every verdict was right, except where a part left the frame, which is flagged. No real re-shot photos were available. A real camera move also brings parallax on tall parts (a homography assumes a flat board) and lighting changes, which synthetic warps don't have.
- **Parts outside the photo.** If the photo is framed tighter than the reference, a part partly outside it reads as missing; the photo gets the "camera moved" warning naming that part ("Part of the board is outside this photo (U4) ...").
- **When alignment can't find a believable fit** (very different view, heavy blur, a different board), the photo is checked as taken (resize-only) with the warning "Couldn't line the photo up with the reference ...". Then only drift within ±1.5% of the long side is absorbed; a 3° rotation gives mostly MISSING plus "Many parts are missing".
- **Few annotated parts weaken the edge check** (the camera-moved check used when alignment falls back). It fires when at least max(2, 30% of the parts) are found at the edge of their search area. With 2 or 3 parts, both or 2 of 3 must hit the edge.
- **Lighting and focus outside the calibrated range.** Calibration covers ±15% brightness and blur up to σ 1 px. Much darker or brighter photos (×0.6 / ×1.4) and strong blur (σ 3) can give false MISSING; they get a warning ("Photo is much darker/brighter/blurrier than the reference ... Retake ..."), but the verdicts are not changed.
- **Clipped highlights.** At +60% exposure, bright parts (e.g. a shiny metal can) clip at 255 and lose edge contrast. The sharpness ratio drops to ~0.56 (still far above the blur limit, so only the brightness warning fires).
