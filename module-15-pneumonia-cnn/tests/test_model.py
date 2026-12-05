import numpy as np

from src.data import synthetic_splits
from src.model import LAST_CONV_NAME, build_model, compile_model


def test_output_is_probability_per_image():
    m = build_model(28)
    out = m.predict(np.zeros((3, 28, 28, 1), dtype="float32"), verbose=0)
    assert out.shape == (3, 1) and ((out >= 0) & (out <= 1)).all()


def test_last_conv_layer_exists_for_gradcam():
    assert build_model(28).get_layer(LAST_CONV_NAME).output.shape[-1] == 64


def test_inference_is_deterministic():
    m = build_model(28)
    x = np.random.default_rng(0).random((4, 28, 28, 1)).astype("float32")
    np.testing.assert_allclose(m.predict(x, verbose=0), m.predict(x, verbose=0))


def test_model_learns_on_synthetic_data():
    d = synthetic_splits(28, 300, 60, 60, seed=1)
    m = compile_model(build_model(28), 1e-3)
    (x, y), (xv, yv) = d["train"], d["val"]
    m.fit(x, y, epochs=6, batch_size=32, verbose=0)
    assert m.evaluate(xv, yv, verbose=0, return_dict=True)["auc"] > 0.7