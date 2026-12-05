"""Data loading for PneumoniaMNIST (positive class = pneumonia).

The pure helpers (`to_model_input`, `class_weights`...) need no download, so they are
unit-testable. `load_splits` downloads MedMNIST on first use. `synthetic=True` builds a
stand-in dataset for smoke tests; it is NOT medical data and must never be reported on.
"""
from __future__ import annotations

import os

import numpy as np

from src.config import DATASET_FLAG

SPLITS = ("train", "val", "test")


def to_model_input(imgs: np.ndarray) -> np.ndarray:
    """uint8 (N,H,W) or (N,H,W,1) -> float32 (N,H,W,1) scaled to 0-1."""
    x = np.asarray(imgs, dtype=np.float32) / 255.0
    return x[..., None] if x.ndim == 3 else x


def flatten_labels(labels) -> np.ndarray:
    """MedMNIST labels come as (N,1); return (N,) int32."""
    return np.asarray(labels).astype(np.int32).ravel()


def class_counts(y) -> dict[int, int]:
    y = flatten_labels(y)
    return {0: int((y == 0).sum()), 1: int((y == 1).sum())}


def class_weights(y) -> dict[int, float]:
    """Inverse-frequency weights so the minority class is not drowned out."""
    c = class_counts(y)
    n = c[0] + c[1]
    if c[0] == 0 or c[1] == 0:
        raise ValueError("Both classes are needed to compute class weights.")
    return {0: n / (2 * c[0]), 1: n / (2 * c[1])}


def synthetic_splits(image_size: int = 28, n_train: int = 400, n_val: int = 120,
                     n_test: int = 120, seed: int = 0) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Fake images: positives carry a bright patch. Only for pipeline smoke tests."""
    rng = np.random.default_rng(seed)

    def make(n: int):
        y = (rng.random(n) < 0.7).astype(np.int32)
        x = rng.normal(90, 25, (n, image_size, image_size)).clip(0, 255)
        for i in np.where(y == 1)[0]:
            r, c = rng.integers(2, image_size - 8, 2)
            x[i, r:r + 6, c:c + 6] += 90
        return to_model_input(x.clip(0, 255).astype(np.uint8)), y

    return {"train": make(n_train), "val": make(n_val), "test": make(n_test)}


def load_splits(image_size: int = 28, root: str | None = None,
                synthetic: bool = False, seed: int = 0) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Return {'train'|'val'|'test': (x, y)} with x float32 (N,H,W,1), y int32 (N,)."""
    if synthetic:
        return synthetic_splits(image_size, seed=seed)
    import medmnist  # imported here so tests do not need the package or a download
    from medmnist import INFO

    root = root or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
    os.makedirs(root, exist_ok=True)
    cls = getattr(medmnist, INFO[DATASET_FLAG]["python_class"])
    out = {}
    for split in SPLITS:
        ds = cls(split=split, download=True, root=root, size=image_size)
        out[split] = (to_model_input(ds.imgs), flatten_labels(ds.labels))
    return out