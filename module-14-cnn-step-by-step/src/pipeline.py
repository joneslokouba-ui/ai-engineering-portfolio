"""Runs the full CNN walkthrough and returns every intermediate stage."""
from dataclasses import dataclass

import numpy as np
import tensorflow as tf

from src import layers
from src.kernels import get_kernel


@dataclass
class Stage:
    name: str
    tensor: tf.Tensor

    @property
    def shape(self) -> tuple:
        return tuple(self.tensor.shape)

    def as_image(self) -> np.ndarray:
        """2-D array for display (only meaningful for spatial stages)."""
        return tf.squeeze(self.tensor).numpy()


def run_pipeline(image: tf.Tensor, kernel_name: str, pool_size: int = 2,
                 dense_units: int = 64, seed: int = 42) -> list[Stage]:
    kernel = get_kernel(kernel_name)
    conv = layers.convolve(image, kernel)
    act = layers.relu(conv)
    pooled = layers.max_pool(act, pool_size)
    flat = layers.flatten(pooled)
    fc = layers.dense(flat, dense_units, seed)
    return [
        Stage("Original", image),
        Stage("Convolution", conv),
        Stage("ReLU", act),
        Stage("Max pooling", pooled),
        Stage("Flatten", flat),
        Stage("Dense", fc),
    ]