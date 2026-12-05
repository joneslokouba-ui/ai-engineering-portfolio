# Model Card: PneumoniaMNIST CNN (learning project)

| Item | Detail |
|---|---|
| Status | Trained once (seed 42, 28x28, 15 epochs, TensorFlow/Keras). Single run, no repeated trials |
| Intended use | Portfolio demonstration of a CNN workflow with clinical-style evaluation |
| Not intended for | Diagnosis, triage, or any clinical decision. Not a medical device |
| Data | PneumoniaMNIST (MedMNIST v3): public, de-identified paediatric chest X-rays, official split. No PHI |
| Task | Binary classification: normal (0) vs pneumonia (1, positive class) |
| Input | Greyscale X-ray, 28x28 |

## Data
| Split | Normal | Pneumonia |
|---|---|---|
| Train | 1,214 | 3,494 |
| Validation | 135 | 389 |
| Test | 234 | 390 |

Pneumonia is about 74% of training images and about 63% of the test set, so prevalence differs between splits. Precision and accuracy depend on prevalence and would change in a population with fewer cases.

## Evaluation protocol
Decision threshold **0.127** was chosen on the validation split as the highest threshold reaching 95% sensitivity, then fixed. The test split was scored once at that threshold.

## Results (test split, 624 images)
| Metric | Value | 95% interval (Wilson) |
|---|---|---|
| Sensitivity (pneumonia caught) | 0.964 (376 of 390) | 0.941 to 0.978 |
| Specificity (normals cleared) | 0.705 (165 of 234) | 0.644 to 0.760 |
| Precision | 0.845 (376 of 445) | 0.808 to 0.876 |
| Accuracy | 0.867 | 0.838 to 0.891 |
| AUC | 0.954 | not computed |

Confusion matrix: TP 376, FN 14, FP 69, TN 165.

**Reading the trade-off:** the operating point favours sensitivity. Of 390 pneumonia cases, 14 were missed; of 234 normal images, 69 (about 30%) were flagged as pneumonia. A lower-sensitivity threshold would clear more normals but miss more cases.

## Limitations
- 28x28 images discard detail a radiologist would use.
- Paediatric data from a single source population; behaviour on other hospitals, scanners or age groups is unknown.
- One training run: no repeated seeds, no confidence interval on AUC, no external validation set.
- Grad-CAM heatmaps are normalised per image, so a diffuse heatmap on a normal image does not indicate disease. Heatmaps show what influenced the score, not that the model located a lesion.
- In the saved example grid (`docs/gradcam_examples.png`), the hottest region sits in the central chest in true positives, false positives, false negatives and true negatives alike, rather than clearly on lung fields. The last convolution layer is only 7x7 at this image size, so the maps are coarse. They do not show that the model is reading the same features a clinician would, and the model may be relying on global cues such as contrast or central-chest appearance. A higher-resolution run would be needed to test this.