import tensorflow as tf

from src.image_io import preprocess, synthetic_image


def test_preprocess_scales_to_unit_range():
    arr = tf.constant([[[255]] * 8] * 8, dtype=tf.uint8)
    png = tf.io.encode_png(arr).numpy()
    out = preprocess(png, size=16)
    assert out.shape == (1, 16, 16, 1)
    assert 0.99 <= float(tf.reduce_max(out)) <= 1.0


def test_synthetic_image_in_range():
    img = synthetic_image(64)
    assert img.shape == (1, 64, 64, 1)
    assert 0.0 <= float(tf.reduce_min(img)) and float(tf.reduce_max(img)) <= 1.0