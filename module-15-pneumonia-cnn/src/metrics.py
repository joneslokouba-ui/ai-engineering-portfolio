"""Clinical-style evaluation for a binary classifier (positive class = pneumonia).

Accuracy alone is misleading on imbalanced data, so we report sensitivity,
specificity, precision, F1 and AUC, plus the confusion matrix.
"""
from __future__ import annotations

import numpy as np
from sklearn.metrics import roc_auc_score, roc_curve


def _as_binary(a) -> np.ndarray:
    return np.asarray(a).astype(int).ravel()


def confusion_counts(y_true, y_pred) -> dict[str, int]:
    t, p = _as_binary(y_true), _as_binary(y_pred)
    return {
        "tp": int(((t == 1) & (p == 1)).sum()),
        "tn": int(((t == 0) & (p == 0)).sum()),
        "fp": int(((t == 0) & (p == 1)).sum()),
        "fn": int(((t == 1) & (p == 0)).sum()),
    }


def _safe_div(num: float, den: float) -> float:
    return float(num / den) if den else float("nan")


def evaluate(y_true, y_prob, threshold: float = 0.5) -> dict:
    """Return counts and rates at `threshold`, plus threshold-free AUC."""
    t = _as_binary(y_true)
    prob = np.asarray(y_prob, dtype=float).ravel()
    if len(np.unique(t)) < 2:
        raise ValueError("y_true must contain both classes to compute AUC.")
    pred = (prob >= threshold).astype(int)
    c = confusion_counts(t, pred)
    sens = _safe_div(c["tp"], c["tp"] + c["fn"])
    spec = _safe_div(c["tn"], c["tn"] + c["fp"])
    prec = _safe_div(c["tp"], c["tp"] + c["fp"])
    f1 = _safe_div(2 * prec * sens, prec + sens) if not np.isnan(prec) else float("nan")
    return {
        **c,
        "threshold": float(threshold),
        "sensitivity": sens,
        "specificity": spec,
        "precision": prec,
        "f1": f1,
        "accuracy": _safe_div(c["tp"] + c["tn"], len(t)),
        "auc": float(roc_auc_score(t, prob)),
    }


def threshold_for_sensitivity(y_true, y_prob, target: float = 0.95) -> float:
    """Highest threshold whose sensitivity (recall) is at least `target`.

    Choose this on the VALIDATION set, then report results on the test set,
    so the test data never influences the operating point.
    """
    t = _as_binary(y_true)
    if len(np.unique(t)) < 2:
        raise ValueError("y_true must contain both classes.")
    fpr, tpr, thresholds = roc_curve(t, np.asarray(y_prob, dtype=float).ravel())
    ok = np.where(tpr >= target)[0]
    idx = ok[0]  # first (highest-threshold) point reaching the target
    thr = thresholds[idx]
    return float(min(thr, 1.0)) if np.isfinite(thr) else 1.0


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson confidence interval for a proportion (e.g. sensitivity = tp / (tp + fn))."""
    if n <= 0:
        raise ValueError("n must be positive.")
    p = successes / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return float(centre - half), float(centre + half)