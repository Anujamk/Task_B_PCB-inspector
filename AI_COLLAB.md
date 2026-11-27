## DECISION 1:
AI suggested: ZNCC as the main score, colour histogram as the second score, and SSIM only for drawing the heatmap.
I decided: Not to use heatmaps.
Why: People using the app dont need noisy heatmaps and they dont help to detect missing parts in our use case.
Evidence: Chat excerpt #1


## CHAT EXCERPT 1:
AI: SSIM map - a good visual of where inside the box things changed, but not a decision input. That avoids counting the same evidence twice.
Me: do we need a heatmap? since its only to check missing parts
AI: heatmap in main UI (noisy, confuses users)


## DECISION 2:
AI suggested: downgrade uploaded image to 2000px
I decided: to use a dynamic downscaling depending on the annotating size.
Why: downgrading means smaller annotates cant be properly measured, but 4000px for every copy takes too much space.
Evidence: chat excerpt 2


## CHAT EXCERPT 2:
AI: Downscaling on upload: the long side is capped at about 2000 px, done in the backend.
Me: can we downscale the crops based on if they have enough pixels? so that if we need to mark a tiny part then we still have the original quality which has more pixels and larger parts can be downscaled?


## DECISION 3:
AI suggested: To use colour HSV histogram as + ZNCC to decide for missing parts.
I decided: To use ZNCC for the main comparison and only to fall back on histogram if ZNCC marks part as missing.
why: Since the use case is (the user upload photos of
the same board taken the same way) ZNCC should be enough and use histogram only as a backup check, hence saving time and computation.
Evidence: Chat excerpt 3


## CHAT EXCERPT 3:
AI: ZNCC as the main score, colour histogram as the second score, and SSIM only for drawing the heatmap.
I decided: lets do E since the main agenda is to check for missing part on the same board with a picture taken the same way, if the rule is consistent then only ZNCC is applied if not then we have a backup to rely upon.


## DECISION 4:
AI suggested: install Python 3.12 (the version in my own CLAUDE.md rules) because the existing venv was built with 3.14.
I decided: to keep Python 3.14.
Why: the app only runs on my own laptop, which already has 3.14, and all the pinned dependencies install on it. Installing another Python version adds work for no benefit.
Evidence: Chat excerpt 4


## CHAT EXCERPT 4:
AI: Python: install Python 3.12 (`py install 3.12` or uv), or change the locked rule to 3.14? I'd go with 3.12, the rule as written: by the 30th, 3.14 may not have wheels for everything, and the demo machine is more likely to have 3.12.
Me: i have to run the file on my laptop not a demo machine so current version should be fine.


## DECISION 5:
AI suggested: build `tools/paint_out.py` to make extra "missing" test images by inpainting part boxes with OpenCV (Telea).
I decided: to drop inpainting and make the extra test images myself by pasting each missing part's crop from the Gemini images into the reference (colour-matched, soft edges), then applying the perturbation with a new random seed for each image.
Why: the inpainted boxes came out as an obvious smooth "X" smear and also wiped out the solder pads and silkscreen, which stay on a real board when a part is removed. That makes missing parts far too easy to detect and would make the results look better than they are. Inpainting is also partly circular evidence, because calibration uses inpainted fakes too.
Evidence: Chat excerpt 5


## CHAT EXCERPT 5:
AI: Telea fills each box with an "X" streak pattern. It also wipes the solder pads and silkscreen outline, which stay on a real board after a part is removed. These cases are much easier to catch than a real missing part, so they'll make recall look better than it is.
Me: i got the test pictures generated with AI, paste each missing part's crop from your Gemini images into the reference (colour-matched, with soft edges), then apply the perturbation with a new random seed for each image. so you can remove the inpainting step


## DECISION 6:
AI suggested: in `cv/align.py`, fail a test photo outright when it is portrait and the reference is landscape (or the other way round).
I decided: to remove that check.
Why: the test photos are taken the same way from the same view, so the case does not come up. If it ever did, the aspect-ratio warning already flags it (a 1264x848 reference vs an 848x1264 photo is about 120% off), so the extra check only adds code to maintain and explain.
Evidence: Chat excerpt 6


## CHAT EXCERPT 6:
Me: does the portrait/landscape check based on the reference picture, or did you hardcode either landscape or portrait? since the test photos are taken in the same way from the same view i dont see the necessity for this step right now.
AI: You're right that it isn't needed now. The aspect-ratio warning already catches the same case.
Me: yes remove it


## DECISION 7:
AI suggested: shrink every part so its short side is 48 px before ZNCC (the planned default), and leave the final choice of 32 / 48 / 64 to the CP2 numbers.
I decided: to use 96 px.
Why: at 48 px the big chip UP (fine pin pitch) scored only 0.57 when the board was just shifted, with nothing missing, which is close to the ~0.3 expected for a missing part. At 96 px every present part stays at 0.90 or above. 96 keeps the most detail for more accurate ZNCC scores and costs only about 19 ms per 12 MP photo for all 6 parts.
Evidence: Chat excerpt 7, and the two tables below (measured on test_board_1).

Worst ZNCC of a present part after a pure shift (5 shifts up to 18 px):

| Target short side | UP | U4 | U2 | L1 | Y1 | D3 |
|---|---|---|---|---|---|---|
| 32 | .85 | .79 | .86 | .78 | .93 | .98 |
| 48 | .57 | .90 | .89 | .89 | .92 | .99 |
| 64 | .79 | .89 | .96 | .96 | .96 | .99 |
| 96 | .91 | .90 | .94 | .93 | .97 | 1.00 |

ZNCC time per photo, all 6 parts (median of 200 runs, 8 threads):

| Target short side | 1264x848 | 4000x2683 (12 MP) |
|---|---|---|
| 32 | 2.0 ms | 14.2 ms |
| 48 | 2.8 ms | 14.3 ms |
| 64 | 4.2 ms | 14.7 ms |
| 96 | 7.2 ms | 19.1 ms |
| full-res | 21.6 ms | 202 ms |
| 96, grayscale (re-measured in step 2.4, `tools/score_dump.py --timing`) | 3.7 ms | 15.3 ms |


## CHAT EXCERPT 7:
AI: At 48 px, UP, the large chip with many pins, scores 0.57 with nothing missing. Its pin spacing is close to one shrunk pixel, so a fractional-pixel shift changes how the pins blur together.
Me: how much time does it takes for ZNCC to process each target short side
AI: Going from 48 to 64 or 96 costs only a few milliseconds. On the dev images 96 takes about 2.5× as long as 48, but that's still only 7 ms.
Me: 96 works as 19 ms is not much, and it saves the most details for more accurate ZNCC scores.


## DECISION 8:
AI suggested: keep the colour histogram, and fix the big chip UP (present 0.813 vs missing 0.766 on ZNCC) by giving colour-distinct parts a fixed strict ZNCC cut-off of 0.90 and letting the histogram clear the present ones.
I decided: "pins locate, centre decides": keep the whole-box ZNCC search only to find the part, then compare the box's centre with the ring of board around it in the same photo, and flag MISSING if either ZNCC or that centre-vs-ring check drops too far. The colour histogram is dropped.
Why: UP's missing version still had all its pins, and the pins carried 92% of the ZNCC score, so ZNCC alone could not tell it apart. The histogram could only clear false alarms, but the real failure was misses on large ICs. The centre-vs-ring check compares colour within one photo, so lighting cancels out, and it can flag a missing part.
Evidence: Chat excerpt 8, and the numbers below (test_board_1).

UP, centre-vs-ring difference as a fraction of the reference's:

| photo | UP | ratio |
|---|---|---|
| complete_01 / 02 / 03 | present | 1.00 / 1.00 / 1.00 |
| missing_UP_Y1_D3_lighting | missing | 0.33 |
| tp_01_UP / tp_11 | missing | 0.35 / 0.34 |

Normalized-drop rule (ZNCC + centre-vs-ring, 50 jitter copies, other boxes cut out of the ring), 11 parts incl. 5 passives, 387 present and 53 missing checks incl. colour-matched fakes: zero wrong verdicts for k from 2.0 to 2.6.


## CHAT EXCERPT 8:
AI: Fixed 0.90 ZNCC cut-off for colour-distinct parts, with the learned cut-off for the others. This is the only option that gets board #1 fully right, but it relies on the histogram.
Me: why is UP's missing part scoring so high?
AI: The Gemini-generated "missing UP" removed only the chip's body; all its pins are still there. 92% of the template's structure is in the pin rows.
Me: Pins locate, centre decides. Keep the whole-box ZNCC search to find the match position. Then, at that position, compare how much the centre differs from the ring of board around the box, against the same comparison in the reference. Flag MISSING if the whole-box ZNCC fails, or if that centre-vs-ring difference has collapsed.


