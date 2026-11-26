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


