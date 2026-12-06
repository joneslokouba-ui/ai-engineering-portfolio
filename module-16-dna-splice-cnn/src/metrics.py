"""Multi-class evaluation: macro-F1, per-class precision/recall with Wilson intervals, confusion matrix."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson confidence interval for a proportion."""
    if n <= 0:
        raise ValueError("n must be positive.")
    p = successes / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return float(centre - half), float(centre + half)


def evaluate_multiclass(y_true, y_pred, class_names) -> dict:
    y_true, y_pred = np.asarray(y_true).astype(int), np.asarray(y_pred).astype(int)
    labels = list(range(len(class_names)))
    prec, rec, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    per_class = {}
    for i, name in enumerate(class_names):
        lo, hi = wilson_interval(int(cm[i, i]), int(support[i])) if support[i] else (float("nan"),) * 2
        per_class[name] = {"precision": float(prec[i]), "recall": float(rec[i]), "f1": float(f1[i]),
                           "support": int(support[i]), "recall_ci95": [lo, hi]}
    return {"accuracy": float((y_true == y_pred).mean()), "macro_f1": float(np.mean(f1)),
            "per_class": per_class, "confusion_matrix": cm.tolist()}