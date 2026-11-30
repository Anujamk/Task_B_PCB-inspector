# AI collaboration

I built this project with an AI coding assistant (Claude Code). The rules it worked under are in [CLAUDE.md](CLAUDE.md):
- plan before writing code, and wait for my OK;
- stop at every checkpoint and show the numbers, without choosing for me;
- ask before adding a dependency or changing a locked decision.

Every checkpoint decision was mine. Below are the decisions where I went against the AI's suggestion or chose between its options, each with a chat excerpt or the numbers behind it.

Full session logs, per phase, are in [chat_history/](chat_history/). Internal reasoning and long tool outputs are trimmed, and personal identifiers are redacted.

| Phase | Log | Covers |
|---|---|---|
| 0 | [phase0_claude_code.md](chat_history/phase0_claude_code.md) | setup, run.bat, pinned dependencies (CP0) |
| 1 | [phase1_claude_code.md](chat_history/phase1_claude_code.md) | practice data, label format (CP1) |
| 2 | [phase2_claude_code.md](chat_history/phase2_claude_code.md) | CV core: scale, checks, calibration, k, photo quality, eval (CP2–CP4) |
| 3 | [phase3_claude_code.md](chat_history/phase3_claude_code.md) | API (CP5) |
| 4 | [phase4_claude_code.md](chat_history/phase4_claude_code.md) | UI (CP6–CP8) |
| 5 | [phase5_claude_code.md](chat_history/phase5_claude_code.md) | feature-based alignment, full eval (CP9) |

Decisions 8, 9, 10 and 11 shaped the method most.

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


## DECISION 9:
AI suggested: calibration had used median − min as the spread (from run v2), with 50 copies and k still open. For CP3 the AI ran four spread methods over 8 seeds and reported them without picking one.
I decided: spread = standard deviation, 200 jittered copies, k = 3.8. Before that, calibration was made fast by scaling each part's crop once and jittering the small crop. The jitter is converted to scaled pixels (shift, blur and noise × s); its ranges and the 0.01 floor stay as in v2.
Why: k must not depend on the random draw of the calibration. median − min rests on the single most extreme copy, so each part's spread and the zero-error k range moved from seed to seed. The std uses every copy and was the most repeatable. 200 copies halve the seed-to-seed variation again. 3.8 sits inside the zero-error range of every seed with room on both sides.
Evidence: `results/spread_experiment/summary.md` (board #1, 387 present / 53 missing checks, seeds 0–7).

| spread (200 copies) | zero-error k, all 8 seeds | CV of a part's spread across seeds |
|---|---|---|
| median − min | 1.15–1.59 | 0.03–0.14 |
| 1.4826 × MAD | 2.68–4.70 | 0.04–0.13 |
| **std** | **3.01–4.92** | **0.02–0.08** |
| median − 10th percentile | 2.09–3.01 | 0.05–0.15 |

Speed: 55 s → 4.2 s for 11 parts × 50 copies at 4000 px. Equivalence (UP, D3, R1, 200 copies): medians within 0.01 (UP's ZNCC +0.02), and the per-copy difference from the new jitter equals the difference from just redrawing the noise. At 200 copies calibration takes ~8 s at dev size and ~16 s at 12 MP.


## CHAT EXCERPT 9:
AI: Spread experiment: every spread has a zero-error k for all 8 seeds at both 50 and 200 copies. The upper end is nearly always UP with its pads still there; the lower end is usually present U4 next to a transplanted part.
Me: standard deviation, 200 copies, k = 3.8.
AI: Y1 at 1.4× brightness now gives a histogram distance of 0.33, above the old test limit of 0.25.
Me: The 0.25 limit on a histogram distance isn't what matters any more. The question is whether Y1 still reads as PRESENT.


## DECISION 10:
AI suggested: a photo-quality warning made of three signs (alignment warning, several parts matched at the edge of their search window, low median ZNCC across parts). Then a hard NOT_INSPECTED verdict when the camera had clearly moved.
I decided: no NOT_INSPECTED, and no median-ZNCC check. Every photo gets OK or MISSING with every part's result. Photo-quality rules only add caveats with two severities. HIGH: camera moved (an edge rule needing both at least 2 parts and at least 30% of them), shown as an amber banner with muted boxes. WARNING: much darker or brighter, much blurrier, more than half the parts missing. A green OK only when there is no caveat at all.
Why: a missed part is the expensive error, so no quality rule may throw away a MISSING. Median ZNCC is blind to darkness: a photo at ×0.4 brightness had median ZNCC 1.00 and 10 false MISSING. Sharpness is divided by the board's brightness, so a dark photo doesn't also read as blurry.
Evidence: 40 dev photos plus synthetic bad photos, with 2, 3, 6 and 11 annotated parts.

| case (11 parts) | edge | brightness | sharpness | verdict | caveats |
|---|---|---|---|---|---|
| 40 dev photos | 0–1 | 0.81–1.12 | 0.19–1.13 | all as labelled | none |
| shift 35 px | 4 | 1.01 | 0.97 | MISSING 10/11 | camera moved (HIGH), many missing |
| blur σ 3 | 0 | 1.03 | 0.01 | MISSING 7/11 | blurry, many missing |
| ×0.6 brightness | 0 | 0.60 | 1.00 | MISSING 2/11 | too dark |
| ×1.4 brightness | 0 | 1.40 | 0.72 | MISSING 1/11 | too bright |

Limits: brightness 0.70–1.25, sharpness ≥ 0.05, each about midway (on a ratio scale) between the nearest good photo and the nearest bad one.


## CHAT EXCERPT 10:
AI: A very dark photo gives 10 false alarms and no warning: ZNCC ignores brightness, so it stays at 1.00, while core-vs-ring collapses.
Me: Replace the median-ZNCC quality check. Edge rule as the only hard rule, brightness, sharpness and many-missing as soft caveats.
AI: The 3° rotation is never NOT_INSPECTED under the AND rule; with few parts the edge rule loses power.
Me: No NOT_INSPECTED verdict. Remove it entirely. Every photo gets OK or MISSING with the per-part results.


## DECISION 11:
AI suggested: a full feature-based alignment step: an experiment tool comparing detectors (ORB, SIFT, AKAZE via an extra package), ECC refinement after the homography, and a new caveat code for parts outside the photo.
I decided: implement the homography only, with no ECC and no separate experiment. A rejected fit falls back to resize-only and gets a new warning caveat (`alignment_fallback`). A part outside the photo reuses the existing HIGH "camera moved" caveat, which names the part. Testing uses synthetic camera moves, because I couldn't take real photos. (No extra package was added, so only ORB and SIFT are available. SIFT is the default.)
Why: the per-part search already absorbs the few pixels left after a homography, so ECC would add time and code for little gain. "Camera moved" already tells the user to retake the photo.
Evidence: on 40 photos × 11 parts under 5 synthetic camera moves (shift, up to 8° rotation, 0.8× zoom, tilt), every verdict was right, except one part rotated partly out of the frame, which was flagged. Resize-only got 0 of 40. Corners were recovered within 0.13 px with SIFT and 0.39 px with ORB.
Also found: warping a photo that hadn't moved only blurred it. So when the fit moves the corners by no more than 0.75% of the long side, the photo is resized only.


## CHAT EXCERPT 11:
AI: This OpenCV build (5.1, headless) has only ORB and SIFT. AKAZE moved out of the main package in OpenCV 5, so testing it would mean a new dependency. [...] It then runs, for ORB and for SIFT, each with and without an ECC refinement step.
Me: i just want you to implement homography for now 1. yes 2. a 4. cant get real photos


## DECISION 12:
AI suggested: SIFT or ORB for the keypoint detector, with the numbers side by side; then for the full eval, leave-one-part-out in place of leave-one-board-out, plus a sweep of the spread floor.
I decided: SIFT. Keep k = 3.8 and the spread floor at 0.01. Record "one board only, no leave-one-board-out" as a known limitation.
Why: SIFT recovered the camera move more precisely (0.13 px vs 0.39 px) with the same verdicts, and its ~230 ms per photo is affordable. The eval gave no reason to move k or the floor, and re-tuning them on one board's fakes would only fit that board.
Evidence: dev photos 18/18, colour-matched fakes 22/22, camera-moved photos 89/90 (the one error is a part rotated partly out of frame, and the photo is flagged HIGH); resize-only gets 0/90. Every k from 2.98 to 5.78 gets all still photos right. Choosing k from 10 parts and testing on the 11th gave 0 errors for every part. Floors from none to 0.02 give the identical range.


## CHAT EXCERPT 12:
Me: commit and push, also how safe is it implement sift or orb at this stage?
AI: Fairly safe, because the step was built to fail back to the old behaviour. [...] One line turns it off: set ALIGN_METHOD = "resize" in cv/config.py. [...] Where the real risk is: a wrong fit that still passes the checks; no real photos yet; the checks for a believable fit are my picks, not tuned on data. [...] SIFT or ORB: both work equally well on the test numbers. SIFT is more precise; ORB is about twice as fast.
Me: keep sift, plan 5.2
AI: There is only one board (test_board_1), so leave-one-board-out can't be run as written.
Me: 1. no second board 2. yes 3. separate
