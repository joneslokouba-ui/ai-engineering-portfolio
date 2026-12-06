# ADR-004: Explanations by position weights and in-silico mutagenesis

**Status:** Accepted

## Context
Module 15 showed that a plausible-looking heatmap can mislead. For DNA, the standard explanation tools are position-by-base weights (for linear models) and in-silico mutagenesis, which changes one base at a time and measures the change in prediction.

## Decision
- Logistic-regression weights are plotted by position and base, centred within each position (exactly one base is present per position, so the shift is absorbed by the intercept).
- For any single sequence, in-silico mutagenesis on the CNN shows how P(predicted class) would change for every possible single-base substitution.
- The app places the textbook splice-site consensus beside the weight plots and leaves the comparison to the reader. No claim of agreement is made in the app text; observations are written into the model card only after the plots have been inspected.
- The deployed app never needs the dataset: `export_artifacts.py` saves the LR weights, a few example sequences (including mistakes) and the export library versions.

## Consequences
- Explanations show sensitivity of this model on this benchmark, not biological mechanism.
- As in Module 15, library versions are pinned and a parity check compares live probabilities with those stored at export.