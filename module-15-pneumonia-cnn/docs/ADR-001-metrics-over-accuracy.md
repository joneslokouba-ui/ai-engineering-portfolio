# ADR-001: Report sensitivity, specificity and AUC, not accuracy alone

**Status:** Accepted

## Context
PneumoniaMNIST is imbalanced toward the pneumonia class (train: 1,214 normal vs 3,494 pneumonia). A model that predicts "pneumonia" for every image scores deceptively well on accuracy while clearing no healthy patients.

## Decision
- Positive class = pneumonia. Report sensitivity (missed cases), specificity (false alarms), precision, F1, AUC and the confusion matrix.
- The decision threshold is chosen on the **validation** split to reach a target sensitivity (default 0.95), then fixed and evaluated once on the **test** split.
- Accuracy is shown, but never as the headline.

## Consequences
- A missed pneumonia case (false negative) is treated as costlier than a false alarm, so the operating point favours sensitivity at the price of specificity. The trade-off is reported openly.
- The test set is never used to tune the threshold or the model.