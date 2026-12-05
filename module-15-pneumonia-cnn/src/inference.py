"""Helpers the Streamlit app uses: image preparation, one-image prediction, decision rule."""
from __future__ import annotations

import numpy as np
import tensorflow as tf


def prepare_upload(raw_bytes: bytes, size: int = 28) -> np.ndarray:
    """JPEG/PNG bytes -> float32 (size, size, 1) in 0-1, greyscale, resized."""
    img = tf.io.decode_image(raw_bytes, channels=1, expand_animations=False)
    img = tf.image.resize(tf.image.convert_image_dtype(img, tf.float32), [size, size], antialias=True)
    return np.clip(img.numpy(), 0.0, 1.0).astype(np.float32)


def predict_one(model: tf.keras.Model, image: np.ndarray) -> float:
    """P(pneumonia) for one (H, W, 1) image."""
    x = np.asarray(image, dtype=np.float32)
    x = x[None, ...] if x.ndim == 3 else x
    return float(model.predict(x, verbose=0)[0, 0])


def decide(probability: float, threshold: float) -> str:
    return "pneumonia flagged" if probability >= threshold else "not flagged"


def within_tolerance(live: float, stored: float, tol: float = 0.01) -> bool:
    """True if a live prediction matches the value recorded when the samples were exported."""
    return abs(float(live) - float(stored)) <= tol