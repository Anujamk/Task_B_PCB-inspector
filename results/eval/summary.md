# Evaluation headline

k = 3.8, spread floor 0.01, alignment homography (sift). MISSING is the positive class. Only `dev` is the headline; `colour-matched` (fakes made by transplanting parts) and `camera-moved` (synthetic moves of the dev photos) are separate groups. One board only: leave-one-board-out was not possible, see the leave-one-part-out section in each board's summary.

| board | parts | group | photos | part checks | precision | recall | photos fully correct | wrong part verdicts | false alarms on complete boards | zero-error k range | k inside |
|---|---|---|---|---|---|---|---|---|---|---|---|
| test_board_1 | parts | dev | 18 | 108 | 1.000 | 1.000 | 18/18 | 0 (0 on HIGH-flagged photos) | 0/18 | 2.982 to 26.691 | yes |
| test_board_1 | parts | colour-matched | 22 | 132 | 1.000 | 1.000 | 22/22 | 0 (0 on HIGH-flagged photos) | - | 2.658 to 5.780 | yes |
| test_board_1 | parts | camera-moved | 90 | 540 | 0.994 | 1.000 | 89/90 | 1 (1 on HIGH-flagged photos) | 0/90 | 3.859 to 23.590 | NO |
| test_board_1 | parts_experiment | dev | 18 | 198 | 1.000 | 1.000 | 18/18 | 0 (0 on HIGH-flagged photos) | 0/33 | 2.982 to 26.691 | yes |
| test_board_1 | parts_experiment | colour-matched | 22 | 242 | 1.000 | 1.000 | 22/22 | 0 (0 on HIGH-flagged photos) | - | 2.658 to 5.780 | yes |
| test_board_1 | parts_experiment | camera-moved | 90 | 990 | 0.994 | 1.000 | 89/90 | 1 (1 on HIGH-flagged photos) | 0/165 | 3.859 to 23.590 | NO |

A HIGH-flagged photo shows an amber banner telling the user to retake it (e.g. part of the board left the frame), so its errors are reported, not hidden.
