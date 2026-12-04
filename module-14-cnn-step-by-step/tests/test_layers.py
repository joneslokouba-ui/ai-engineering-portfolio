import numpy as np
import tensorflow as tf

from src.image_io import synthetic_image
from src.kernels import KERNELS
from src.layers import convolve, dense, flatten, max_pool, relu
from src.pipeline import run_pipeline


def test_same_padding_keeps_spatial_size():
    img = synthetic_image(64)
    assert convolve(img, KERNELS["Sharpen"]).shape == (1, 64, 64, 1)


def test_identity_kernel_returns_input():
    img = synthetic_image(32)
    out = convolve(img, KERNELS["Identity"])
    np.testing.assert_allclose(out.numpy(), img.numpy(), atol=1e-6)


def test_laplacian_is_zero_on_flat_interior():
    img = tf.ones((1, 16, 16, 1))
    out = convolve(img, KERNELS["Edge detection (Laplacian)"]).numpy()[0, 2:-2, 2:-2, 0]
    np.testing.assert_allclose(out, 0.0, atol=1e-6)


def test_relu_has_no_negatives():
    out = relu(convolve(synthetic_image(64), KERNELS["Edge detection (Laplacian)"]))
    assert float(tf.reduce_min(out)) >= 0.0


def test_max_pool_halves_size_and_takes_max():
    x = tf.reshape(tf.range(16, dtype=tf.float32), (1, 4, 4, 1))
    out = max_pool(x, 2)
    assert out.shape == (1, 2, 2, 1)
    assert out.numpy().flatten().tolist() == [5.0, 7.0, 13.0, 15.0]


def test_flatten_and_dense_shapes():
    x = tf.zeros((1, 150, 150, 1))
    f = flatten(x)
    assert f.shape == (1, 22500)
    assert dense(f, 64).shape == (1, 64)


def test_dense_is_deterministic_for_same_seed():
    f = tf.random.stateless_uniform((1, 100), seed=[1, 2])
    np.testing.assert_allclose(dense(f, 8, 7).numpy(), dense(f, 8, 7).numpy())


def test_full_pipeline_shapes():
    stages = run_pipeline(synthetic_image(300), "Edge detection (Laplacian)")
    assert [s.shape for s in stages] == [
        (1, 300, 300, 1), (1, 300, 300, 1), (1, 300, 300, 1),
        (1, 150, 150, 1), (1, 22500), (1, 64),
    ]