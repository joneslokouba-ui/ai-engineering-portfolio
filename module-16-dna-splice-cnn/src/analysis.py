"""Explanation aids: logistic-regression position weights and in-silico mutagenesis (ISM).

These show what influenced predictions on this benchmark. They are not proof of biological mechanism.
"""
from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression

from src.config import CLASS_NAMES


def lr_position_weights(x_train: np.ndarray, y_train: np.ndarray) -> np.ndarray:
    """Fit the logistic-regression baseline; return weights shaped (classes, positions, 4 bases)."""
    lr = LogisticRegression(max_iter=3000).fit(x_train.reshape(len(x_train), -1), y_train)
    return lr.coef_.reshape(len(CLASS_NAMES), x_train.shape[1], 4)


def center_weights(w: np.ndarray) -> np.ndarray:
    """Subtract the mean over the 4 bases at each position. Exactly one base is present per position,
    so this shift is absorbed by the intercept and only makes the plot easier to read."""
    return w - w.mean(axis=-1, keepdims=True)


def ism(model, x1: np.ndarray, class_index: int | None = None):
    """In-silico mutagenesis for one encoded sequence x1 of shape (L, 4).

    Returns (delta, base_prob, class_index) where delta[i, b] is the change in P(class) if position i
    were replaced by base b (0 where b is already the base at i).
    """
    L = len(x1)
    base_probs = model.predict(x1[None], verbose=0)[0]
    k = int(np.argmax(base_probs)) if class_index is None else int(class_index)
    variants = np.repeat(x1[None], L * 4, axis=0)
    for i in range(L):
        for b in range(4):
            variants[i * 4 + b, i, :] = 0.0
            variants[i * 4 + b, i, b] = 1.0
    probs = model.predict(variants, verbose=0)[:, k]
    return (probs - base_probs[k]).reshape(L, 4), float(base_probs[k]), k