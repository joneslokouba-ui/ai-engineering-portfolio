"""Step 2: load and preprocess. Returns a (1, H, W, 1) float32 tensor scaled to 0-1."""
import numpy as np
import tensorflow as tf

IMAGE_SIZE = 300


def preprocess(raw_bytes: bytes, size: int = IMAGE_SIZE) -> tf.Tensor:
    """Decode JPEG/PNG bytes -> grayscale -> scale to 0-1 -> resize -> add batch dim.

    Order matters: convert_image_dtype only rescales *integer* input. Converting
    before resize keeps values in 0-1 (resizing first would leave them in 0-255).
    """
    image = tf.io.decode_image(raw_bytes, channels=1, expand_animations=False)
    image = tf.image.convert_image_dtype(image, tf.float32)
    image = tf.image.resize(image, [size, size])
    return tf.expand_dims(image, axis=0)


def load_image(path: str, size: int = IMAGE_SIZE) -> tf.Tensor:
    return preprocess(tf.io.read_file(path).numpy(), size)


def synthetic_image(size: int = IMAGE_SIZE) -> tf.Tensor:
    """Built-in test image (square, circle, diagonal bar) so the module runs with no file."""
    yy, xx = np.mgrid[0:size, 0:size]
    img = np.full((size, size), 0.15, dtype=np.float32)
    img[size // 8: size // 8 + size // 3, size // 8: size // 8 + size // 3] = 0.9
    c = (yy - int(size * 0.65)) ** 2 + (xx - int(size * 0.65)) ** 2 < (size // 5) ** 2
    img[c] = 0.6
    bar = np.abs((yy - xx) - size // 6) < size // 40
    img[bar] = 1.0
    return tf.constant(img[None, :, :, None])