## DECISION 1:
Paper name: PCB-MC (Villa et al., 2026)
Link: https://arxiv.org/pdf/2609.39427
Decision: Helped decide to not go with trained detector. Anomaly methods also failed there because layouts varied, the opposite of our fixed-board setup.


## DECISION 2:
Paper name: IJACSA 2023: Real-time AVI for PCB missing footprints
Link: https://thesai.org/Downloads/Volume14No5/Paper_37-A_Real_Time_Automated_Visual_Inspection_System.pdf
Decision: Helped identify the pipeline for unsupervised untranied model


## DECISION 3:
Me: Did not try to implement deep learning as a lack of data and simplicity of the task.


## DECISION 4:
Me: resize to the reference size + per-region local search as the primary option based on the simplicity of the task and cost efficiency. Keep a path open a homography or ECC if first one doesnt suffice.


## DECISION 5:
Article: Zero Mean Normalized Cross - Correlation.
Link: https://martin-thoma.com/zero-mean-normalized-cross-correlation/
Decision: This is perfect for our use case and also has an added robustness if brightness in image varies.

