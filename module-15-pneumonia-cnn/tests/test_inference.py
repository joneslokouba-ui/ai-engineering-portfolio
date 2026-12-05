import numpy as np
import tensorflow as tf

from src.inference import decide, predict_one, prepare_upload, within_tolerance
from src.model import build_model


def test_prepare_upload_png_to_model_shape():
    png = tf.io.encode_png(tf.constant(np.full((64, 48, 1), 200, dtype=np.uint8))).numpy()
    x = prepare_upload(png, 28)
    assert x.shape == (28, 28, 1) and x.dtype == np.float32
    assert 0.0 <= x.min() and x.max() <= 1.0


def test_prepare_upload_converts_colour_to_grey():
    rgb = tf.io.encode_png(tf.constant(np.random.default_rng(0).integers(0, 255, (40, 40, 3), dtype=np.uint8))).numpy()
    assert prepare_upload(rgb, 28).shape == (28, 28, 1)


def test_predict_one_returns_probability():
    p = predict_one(build_model(28), np.zeros((28, 28, 1), dtype=np.float32))
    assert 0.0 <= p <= 1.0


def test_decide_uses_threshold_inclusively():
    assert decide(0.2, 0.127) == "pneumonia flagged"
    assert decide(0.127, 0.127) == "pneumonia flagged"
    assert decide(0.1, 0.127) == "not flagged"


def test_within_tolerance():
    assert within_tolerance(0.986, 0.9865)
    assert not within_tolerance(0.997, 0.986)