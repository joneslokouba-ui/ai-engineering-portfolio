"""Steps 4-8 as small, individually testable functions (one per CNN stage)."""
import numpy as np
import tensorflow as tf


def convolve(image: tf.Tensor, kernel: np.ndarray, padding: str = "SAME") -> tf.Tensor:
    """Step 4: 2-D convolution of a (1,H,W,1) image with a (k,k) kernel."""
    k = tf.reshape(tf.constant(kernel, dtype=tf.float32), [kernel.shape[0], kernel.shape[1], 1, 1])
    return tf.nn.conv2d(image, filters=k, strides=[1, 1, 1, 1], padding=padding)


def relu(x: tf.Tensor) -> tf.Tensor:
    """Step 5: keep positive responses, zero the rest."""
    return tf.nn.relu(x)


def max_pool(x: tf.Tensor, size: int = 2) -> tf.Tensor:
    """Step 6: downsample by taking the max in each size x size window."""
    return tf.nn.max_pool2d(x, ksize=[1, size, size, 1], strides=[1, size, size, 1], padding="SAME")


def flatten(x: tf.Tensor) -> tf.Tensor:
    """Step 7: (1,H,W,C) -> (1, H*W*C)."""
    return tf.keras.layers.Flatten()(x)


def dense(x: tf.Tensor, units: int = 64, seed: int = 42) -> tf.Tensor:
    """Step 8: fully connected layer with ReLU. Weights are random (seeded), NOT trained."""
    layer = tf.keras.layers.Dense(
        units, activation="relu", kernel_initializer=tf.keras.initializers.GlorotUniform(seed=seed)
    )
    return layer(x)