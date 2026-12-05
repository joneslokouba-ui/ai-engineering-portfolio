import numpy as np

from src.gradcam import grad_cam, overlay
from src.model import build_model


def test_heatmap_shape_and_range():
    m = build_model(28)
    x = np.random.default_rng(0).random((28, 28, 1)).astype("float32")
    h = grad_cam(m, x)
    assert h.shape == (28, 28)
    assert h.min() >= 0.0 and h.max() <= 1.0


def test_accepts_batched_input_and_is_deterministic():
    m = build_model(28)
    x = np.random.default_rng(1).random((1, 28, 28, 1)).astype("float32")
    np.testing.assert_allclose(grad_cam(m, x), grad_cam(m, x[0]))


def test_overlay_is_rgb_in_unit_range():
    img = np.random.default_rng(2).random((28, 28, 1)).astype("float32")
    out = overlay(img, np.random.default_rng(3).random((28, 28)))
    assert out.shape == (28, 28, 3) and out.min() >= 0.0 and out.max() <= 1.0