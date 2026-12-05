"""Grad-CAM for the pneumonia CNN: which image regions pushed P(pneumonia) up.

A heatmap shows what influenced the model. It does not prove the model found disease.
"""
from __future__ import annotations

import numpy as np
import tensorflow as tf

from src.model import LAST_CONV_NAME


def grad_cam(model: tf.keras.Model, image: np.ndarray, layer_name: str = LAST_CONV_NAME) -> np.ndarray:
    """Return a (H, W) heatmap scaled to 0-1 for one image of shape (H, W, 1) or (1, H, W, 1)."""
    x = np.asarray(image, dtype=np.float32)
    if x.ndim == 3:
        x = x[None, ...]
    h, w = x.shape[1:3]

    grad_model = tf.keras.Model(model.inputs, [model.get_layer(layer_name).output, model.output])
    with tf.GradientTape() as tape:
        conv_out, preds = grad_model(tf.constant(x), training=False)
        score = preds[:, 0]                       # P(pneumonia)
    grads = tape.gradient(score, conv_out)        # (1, h', w', C)
    weights = tf.reduce_mean(grads, axis=(0, 1, 2))
    cam = tf.reduce_sum(conv_out[0] * weights, axis=-1)
    cam = tf.nn.relu(cam)[None, ..., None]
    cam = tf.image.resize(cam, (h, w), method="bilinear")[0, ..., 0].numpy()

    peak = float(cam.max())
    return cam / peak if peak > 1e-12 else np.zeros((h, w), dtype=np.float32)


def overlay(image: np.ndarray, heatmap: np.ndarray, alpha: float = 0.45) -> np.ndarray:
    """Blend a jet-coloured heatmap onto a greyscale image; returns RGB float array in 0-1."""
    from matplotlib import colormaps

    grey = np.squeeze(np.asarray(image, dtype=np.float32))
    base = np.stack([grey] * 3, axis=-1)
    colour = colormaps["jet"](np.clip(heatmap, 0, 1))[..., :3].astype(np.float32)
    return np.clip((1 - alpha) * base + alpha * colour, 0, 1)