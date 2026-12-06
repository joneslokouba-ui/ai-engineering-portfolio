# ADR-002: Macro-F1, per-class recall and honest baselines

**Status:** Accepted

## Context
The three classes are imbalanced (N is the largest). Accuracy alone would flatter a model that favours N. A CNN result also means little unless it beats simple alternatives.

## Decision
- Headline metric: macro-F1, with per-class precision and recall, 95% Wilson intervals on recall, and the confusion matrix.
- Two baselines are scored on the same test split: a majority-class predictor and logistic regression on the flattened one-hot sequence. The CNN is only described as better if it is.
- Class weights are used in training. Early stopping watches validation loss.

## Known limitation
Random splitting cannot rule out near-duplicate or homologous sequences across train and test. Any reported number applies to this dataset's split, not to unseen genes. A gene-level or homology-aware split would be the next step.

## Consequences
- Results are described as performance on a benchmark dataset, never as clinical or biological validation.